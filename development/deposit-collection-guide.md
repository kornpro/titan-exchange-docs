# 모의 입금 수집과 조회

모의 관찰값 수집 → 확인 횟수 검증 → 잔고 반영을 기존 거래 큐에 연결했습니다. 고객은 본인 입금을 조회하고, 관리자는 계정 미연결 보류 입금도 조회할 수 있습니다. 입금 생성·강제 반영·보류 해제 HTTP API는 제공하지 않습니다.

이번 수집 원천은 같은 PostgreSQL의 `simulated_wallet.deposits`입니다. 실제 블록체인 노드·HTTP 지갑·외부 공급자 저장소가 아닙니다. 확인 횟수는 자동 시간 경과로 늘리지 않으며, 실습자가 원천 값을 수정합니다.

## 처리 순서

1. 실습 원천에 거래 해시·이벤트 위치·자산·주소·금액·확인 횟수·유효 여부를 저장합니다.
2. 수집기가 1초 간격으로 미처리 관찰값 한 건을 조회합니다. source ID를 CollectSimulatedDeposit 명령으로 전달합니다.
3. 거래 큐는 SYSTEM 주체와 엔진 소유권을 검증한 뒤 원천 행을 잠그고 최신 값을 읽습니다. 큐 대기 전에 읽은 오래된 확인 횟수를 그대로 전달하지 않습니다.
4. 기존 ObserveDeposit으로 관찰값을 반영합니다. 상태가 DETECTED라면 CreditDeposit으로 확인 횟수와 계정·자산·네트워크 상태를 다시 검사합니다.
5. 관찰 명령·반영 명령·원장·수집 위치를 한 DB 트랜잭션에서 커밋합니다. 명령 순번은 관찰/반영 각각 증가합니다. 실패하면 모두 롤백합니다.
6. 출처 행의 processed_revision이 revision과 같으면 다음 변경을 기다립니다. 확인 횟수·유효 여부 등 관찰 필드를 수정하면 DB 트리거가 revision을 증가시키고 즉시 재수집 대상으로 만듭니다.

확인 횟수 부족은 새로운 관찰값을 기다립니다. 이미 DETECTED인 입금이 계정·네트워크 중지 때문에 반영되지 못한 경우에는 미처리로 유지하고 5초 후 새 요청 키로 재검증합니다. 처음 관찰할 때 이미 비활성인 주소·계정·네트워크 등으로 HELD가 된 건은 자동 재시도로 해제하지 않습니다.

수집기의 응답 대기 초과는 롤백을 의미하지 않습니다. 이후 남은 미처리 행을 다시 확인합니다. 중복 수집이 발생해도 기존 자연 키(SIM, 거래 해시, 이벤트 위치)와 CREDITED 상태 검사로 잔고를 다시 반영하지 않습니다. 원천이 바뀌는 동안 같은 수집 요청 키를 임의로 재사용하면 본문 충돌로 거절될 수 있으므로 작업자는 실행마다 새 키를 만듭니다.

## 상태와 잔고

| 상태 | 의미 |
|---|---|
| DETECTED | 알려진 주소의 입금을 관찰했지만 아직 잔고 반영 전 |
| HELD | 주소·규칙 미연결, 무효 이벤트, 비활성 상태 등으로 보류 |
| CREDITED | 확정 조건을 충족하여 고객 잔고와 원장 반영 완료 |
| REVIEW_REQUIRED | 이미 반영한 입금에 충돌·무효화·필요 횟수 미달 등이 발견됨 |

수령액 20을 반영하면 고객 AVAILABLE +20, EXTERNAL_CLEARING AVAILABLE -20입니다. 이후 무효화되어도 자동으로 고객 잔고를 차감하지 않습니다. REVIEW_REQUIRED에서 별도 조사를 해야 합니다. 처음 생성할 때 고정한 규칙 버전의 필요 확인 횟수를 사용합니다.

알 수 없는 자산·지원 정밀도 초과는 관찰 명령이 거절되고 원천 revision은 처리 완료로 표시됩니다. 입금 행이 생기지 않을 수 있으므로 DEPOSIT_COLLECTION_FINISHED의 처리 코드를 확인해야 합니다. 잘못된 원천을 수정하면 새 revision으로 다시 수집합니다. 전용 수집 오류 운영 화면·경보는 후속입니다.

## 조회 API와 관리자

| 경로 | 권한 / 내용 |
|---|---|
| GET /v1/deposits?from=…&to=… | deposits:read, 본인 입금 목록 |
| GET /v1/deposits/{id} | deposits:read, 본인 상세, 다른 고객 건은 404 |
| GET /admin/deposits | DEPOSIT_READ, 목록·상태 필터 |
| GET /admin/deposits/{id} | DEPOSIT_READ, 상세·보류 사유·확인 횟수·root UUID |

고객 계정은 JWT issuer/subject로 찾습니다. 고객이 accountId를 지정할 수 없습니다. 계정이 연결되지 않은 HELD 입금은 고객 조회에 나타나지 않으며 관리자가 확인합니다. 관리자 권한은 VIEWER/OPERATOR/SUPERADMIN에 부여했습니다. 문자열은 Thymeleaf th:text로 출력합니다.

기간은 [from,to), 최대 31일입니다. 상태 필터와 cursor는 선택입니다. (created_at, 실제 UUID) 내림차순, 50+1건 조회로 다음 페이지를 판단합니다. COUNT/OFFSET/Spring Pageable은 쓰지 않습니다. cursor는 조회 주체·관리자 여부·기간·상태에 묶입니다. 변경된 상태가 페이지 사이에 반영될 수 있으므로 전체 검색 결과의 시점 스냅샷은 아닙니다.

## 로컬 실습

기존 앱을 정상 종료하고 JDK 25 환경에서 실행합니다. 기존 데이터 볼륨을 지우지 않습니다.

```bash
DEPOSIT_SIMULATOR_ENABLED=true ./dev/start.sh
```

첫 앱에서는 수집기를 끈 채 Flyway를 적용합니다. 기존 모의 규칙·SYSTEM 주체·청산 계정을 준비하고 `dev/deposit-rules.sql`에서 구매자 TQUOTE/SIM 주소 sim-demo-buyer를 배정합니다. 자동으로 잔고를 추가하지 않습니다. 이후 앱에서만 수집기를 켭니다. 출금 작업자와 함께 켜려면 WITHDRAWAL_SIMULATOR_ENABLED=true도 지정합니다.

아래 SQL은 개발 DB에서만 실행하는 예시입니다. 먼저 DB 접속을 엽니다.

```bash
./dev/services.sh exec postgres psql -U titan_demo -d titan_demo
```

```sql
INSERT INTO simulated_wallet.deposits
  (transaction_hash,event_index,asset,address,memo,amount,confirmations)
VALUES ('demo-deposit-001',0,'TQUOTE','sim-demo-buyer','',20,1);
```

관리자 입금 화면에서 DETECTED를 확인합니다. 새 실습에는 다른 거래 해시를 사용합니다. 같은 자연 키의 중복 INSERT는 DB가 거절합니다. 이후 다음과 같이 확인 횟수를 갱신합니다.

```sql
UPDATE simulated_wallet.deposits SET confirmations=3
WHERE transaction_hash='demo-deposit-001' AND event_index=0;
```

CREDITED와 고객 잔고 +20을 확인합니다. 확인 횟수를 그대로 다시 갱신해도 추가 지급되지 않습니다. 이후 유효하지 않은 이벤트로 바꾸는 실습은 다음과 같습니다.

```sql
UPDATE simulated_wallet.deposits SET valid=false
WHERE transaction_hash='demo-deposit-001' AND event_index=0;
```

REVIEW_REQUIRED가 되며 이미 반영한 잔고는 유지됩니다. 이는 실습 상태이므로 실제 자산이나 개인키를 입력하지 않습니다.

기존 Keycloak realm에는 deposits:read scope를 직접 추가하고 기존 고객 client에 연결한 뒤 새 토큰을 받아야 합니다. prepare.py는 새 realm 생성에만 반영됩니다. 기존 realm을 초기화하지 않습니다. 관리자 화면은 새 앱의 V17 권한 적용 후 사용합니다. 이 작업에서 기존 로컬 앱·인증 서버 설정을 변경하거나 재시작하지 않았습니다.

## 설정·로그·구현 범위

- DEPOSIT_SIMULATOR_ENABLED: 기본 false
- DEPOSIT_SYSTEM_ACTOR_ID: 개발 스크립트가 기존 모의 SYSTEM 주체를 설정
- TRANSFER_CLEARING_ACCOUNT_ID: 기존 외부 청산 계정
- TRADING_ENGINE_ENABLED: true 필요

원천 root_uuid를 수집 실행의 부모로 사용하며, 거래 큐 실행은 별도 자식 UUID입니다. DEPOSIT_COLLECTION_STARTED/FINISHED/UNCONFIRMED와 기존 입금 명령 로그로 추적합니다. 원천 행을 지우고 같은 거래를 새 행으로 다시 만들면 원천 root와 기존 입금 root가 달라질 수 있으므로 행을 지우지 않고 관찰값을 갱신합니다.

V17은 모의 스키마에 테이블 1개(13컬럼), revision 트리거, 관리자 조회 권한과 입금 기간 조회 인덱스를 추가합니다. exchange의 테이블·컬럼 수는 그대로입니다.

수집 원천 잠금과 잔고 커밋을 같은 DB 트랜잭션으로 처리하는 구조는 이 모의 구현의 한계입니다. 실제 외부 노드 HTTP를 거래 트랜잭션 안에 넣으면 안 됩니다. 실제 공급자 연결 단계에서는 외부 수집 결과를 보존하는 수신함·순서/버전 검증·복구 경계를 별도로 구현해야 합니다.

검증 범위는 관찰값 변경·재시작·중복 반영 방지, 원장 실패 시 원천 처리 위치까지 롤백, 비인가 수집 거절, 비활성 상태 복구, 고객 소유권·scope, 50+3건 페이징, 관리자 미연결 보류 입금과 HTML 이스케이프입니다. 실제 프로세스 강제 종료·HTTP 장애·브라우저 시각 검증·대량 입금 실행 계획 측정은 이번 검증 범위가 아닙니다.

검증 기록(2026-10-19): 격리 PostgreSQL 18.1에서 `build databaseTest` 성공. 단위 45개 + DB 통합 195개 = 총 240개, 실패·오류·건너뜀 0개. 이번 기능 테스트 6개를 추가했으며 관련 테스트를 먼저 확인한 뒤 전체 회귀 검증을 완료했습니다. 개발 시작 스크립트와 prepare.py 구문도 확인했습니다. 기존 로컬 데모를 실제 재시작하거나 Keycloak realm을 수정한 것은 아닙니다.
