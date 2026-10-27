# DB 수신 기록과 업무 변경의 원자성

## 무엇을 해결하는가

같은 요청을 두 연결이 동시에 처리할 때, JVM의 synchronized만으로는 서로 다른 앱 인스턴스를 보호할 수 없습니다. 이번에는 PostgreSQL의 유일 제약으로 최초 요청을 결정하고, 수신 기록과 업무 변경을 하나의 트랜잭션으로 묶는 시험 수신처를 만들었습니다.

운영 거래 테이블이나 마이그레이션을 변경하지 않았습니다. `src/test`의 검증용 코드이며, 실제 외부 경보 수신 서비스에 배포한 구현은 아닙니다.

## 테이블과 처리 순서

전용 `titan_test` DB에 실행마다 무작위 이름의 `receiver_test_*` 스키마를 생성하고 종료 시 제거합니다.

| 테이블 | 역할 | 제약 |
| --- | --- | --- |
| inbox | 요청 키와 최초 본문 | request_id 기본 키 |
| effects | 모의 업무 처리 기록 | 독립 ID 기본 키, inbox 참조 |

effects에는 요청 키의 유일 제약을 두지 않았습니다. 업무를 두 번 실행했는데 이 테이블의 유일 제약이 우연히 막아 주는 상황을 피하고, 수신 처리 자체가 중복 실행을 막는지 확인합니다.

처리는 다음 순서로 읽으면 됩니다.

1. 트랜잭션을 시작합니다. 격리 수준은 READ COMMITTED입니다.
2. inbox에 `INSERT ... ON CONFLICT (request_id) DO NOTHING`을 실행합니다.
3. 새로 한 행을 넣었다면 최초 요청입니다. effects에 모의 업무 기록을 넣고 함께 커밋합니다.
4. 행을 넣지 못했다면 기존 본문을 별도 SELECT로 읽습니다. 같으면 DUPLICATE, 다르면 CONFLICT를 반환하고 업무를 다시 실행하지 않습니다.
5. 중간에 예외가 발생하면 두 테이블의 변경을 모두 롤백합니다.

같은 키를 다른 트랜잭션이 아직 처리 중이면 INSERT가 DB에서 기다립니다. 앞선 트랜잭션이 커밋되면 중복 또는 충돌로 판단하고, 롤백되면 대기 요청이 최초 저장을 이어갈 수 있습니다. READ COMMITTED에서는 뒤따르는 SELECT가 새 문장 시점의 커밋된 결과를 읽습니다. 다른 격리 수준에서 동일하게 동작한다고 가정하지 않습니다.

## 검증한 다섯 가지

| 경우 | 기대 결과 |
| --- | --- |
| 같은 본문 네 연결 | CREATED 1개·DUPLICATE 3개, 업무 1건. 새 수신처 객체의 재요청도 DUPLICATE |
| 다른 본문 두 개씩 네 연결 | 먼저 저장된 본문은 CREATED 1개·DUPLICATE 1개, 나머지는 CONFLICT 2개 |
| inbox 저장 직후 예외 | 두 테이블 모두 0건, 재요청은 최초 처리 성공 |
| effects 저장 직후 예외 | 두 테이블 모두 0건, 재요청은 최초 처리 성공 |
| 첫 요청의 롤백을 기다리는 연결 | 실제 DB 잠금 대기를 확인한 뒤 첫 요청을 롤백하면 대기 요청의 다른 본문이 최초 처리 성공 |

네 요청은 각각 `pg_backend_pid()`가 다른 연결을 확보하고 장벽을 통과한 뒤 실행합니다. 단순한 순차 호출이 아닙니다. 대기 검증은 시간만 기다리지 않고 `pg_blocking_pids()`로 잠금 대기를 확인합니다. 첫 요청이 아직 커밋되지 않았을 때 제3의 연결에서는 두 테이블 모두 0건으로 보이는 것도 확인합니다.

## 코드 읽는 순서

- `DatabaseAlertInbox.receive`: 유일 키로 최초 요청 결정 → 본문 비교 또는 업무 저장 → 커밋/롤백. 실제 저장 흐름은 이 메서드에 모았습니다.
- `AlertInboxDatabaseTest.concurrently`: 서로 다른 네 연결을 준비하고 동시에 실행합니다.
- `verifyRollback`: 두 실패 지점에서 전체 롤백과 재요청을 확인합니다.
- `waitingConnectionTakesOverAfterFirstTransactionRollsBack`: 잠금 대기·미커밋 데이터 비노출·롤백 후 인계를 확인합니다.

실패 재현 콜백은 시험 지점입니다. 운영 HTTP 요청으로 임의 실행할 수 있는 기능이 아닙니다. 이번 결과의 CREATED·DUPLICATE·CONFLICT는 Java 반환값이며 HTTP 상태를 검증한 것은 아닙니다.

## 실행

기존 개발 문서대로 전용 테스트 DB의 TEST_DB_URL·TEST_DB_USER·TEST_DB_PASSWORD를 설정한 뒤 실행합니다. 운영 DB를 지정하지 않습니다.

```sh
./gradlew databaseTest --tests '*AlertInboxDatabaseTest' --offline --rerun-tasks
./gradlew test --offline
```

검증은 `/titan_test` DB 경로만 허용합니다. 임시 스키마의 생성·삭제 권한이 필요합니다. 이번 실제 실행에서는 PostgreSQL 18.1 컨테이너를 새로 띄워 검증하고 제거했습니다.

## 2026-10-27 결과와 범위

- `dev/runtime/titan-inbox-07eb7b912b72/result.json`: PASS, 컨테이너 REMOVED. 소스 SHA-256과 DB 테스트 XML을 함께 보관했습니다.
- 새 DB 테스트 5개, Java 단위 테스트 56개 통과. 실패·오류·건너뛰기 0개입니다.
- 전체 databaseTest, 기존 HTTPS 수신처 재시작 시나리오, Kibana 수집은 이번에 재실행하지 않았습니다.
- 실제 PostgreSQL의 여러 연결과 별도 수신처 객체를 사용했습니다. 여러 OS 프로세스나 프로세스 강제 종료를 검증한 것은 아닙니다.
- 수신 기록과 같은 DB 안의 업무 변경까지만 함께 커밋합니다. 이메일 전송·다른 서버 호출·블록체인 전송까지 같은 트랜잭션으로 묶이지 않습니다. 이런 외부 효과에는 별도의 Outbox 및 수신처 계약이 필요합니다.
- 다음은 이 DB 수신 구조를 별도 HTTPS 수신 프로세스에 연결해 커밋 직후 응답 유실·재시작·재전송을 검증하는 단계입니다.

후속으로 [DB 커밋 뒤 HTTPS 응답 유실·수신 프로세스 재시작](alert-db-receiver-restart-guide.md) 검증을 추가했습니다.
