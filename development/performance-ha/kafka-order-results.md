# Kafka 거래 결과 전달 — 확정된 소식을 안전하게 이어 보내기

## 먼저 주문 한 건으로 이해하기

고객이 코인 1개를 100원에 샀습니다. 잔고와 체결 기록을 DB에 저장하면 거래는 확정됩니다. 그다음 화면·알림·통계에도 그 소식을 알려야 합니다.

전달 서버가 잠시 꺼졌다고 이미 끝난 거래를 취소하면 안 됩니다. 그래서 거래를 기록할 때 '이 결과를 Kafka에도 보내야 한다'는 할 일을 같은 DB 트랜잭션에 적습니다. 이것이 이번 기능의 시작입니다.

이번에는 **확정 결과 → Kafka → 중복을 걸러 DB에 결과 보관 → Redis 사용 시 시세 갱신 → offset 확정**까지 연결했습니다. 수신기가 돈을 다시 정산하지 않습니다. 검색·통계, 기존 HTTP 알림의 Kafka 이전은 아직 후속입니다.

## 이름을 쉽게 풀면

| 이름 | 쉬운 뜻 | 이번 구현 |
|---|---|---|
| Outbox | 아직 보낼 소식의 보관함 | 기존 HTTP 알림과 Kafka 완료 상태를 별도 관리 |
| Broker | 소식을 보관하고 전달하는 서버 | 로컬 Kafka 한 대 |
| Topic | 소식 종류별 기록장 | `titan.order-results.v1` |
| Partition | 기록장 안의 한 줄 | 한 개. 순서를 먼저 명확하게 유지 |
| Producer | 보내는 담당자 | DB 순번이 가장 작은 미완료 결과부터 발행 |
| Consumer | 읽는 담당자 | 확정된 메시지만 읽어 주문 결과 보관 |
| Offset | 어디까지 읽었는지 적는 책갈피 | 한 건의 DB 저장이 끝난 뒤 그 다음 위치를 확정 |
| Inbox | 받은 소식의 중복 확인장 | 같은 eventId는 두 번 반영하지 않음 |

금융 명령 순번, Kafka offset, Kibana 로그 sequence는 서로 다릅니다. 서로 대신 사용할 수 없습니다. 주문 결과에 포함되지 않는 명령도 있어서 금융 순번 사이에는 빈 숫자가 있을 수 있습니다.

## 실제 순서

```text
거래 DB 트랜잭션
  1. 주문·잔고·원장·결과 저장
  2. 기존 HTTP Outbox 저장
  3. Kafka가 활성화됐으면 Kafka 발송 대기 저장
  4. 모두 함께 커밋 → 고객 결과

별도 발행 스레드
  5. 가장 낮은 미완료 순번 읽기
  6. Kafka 트랜잭션으로 보내고 Kafka 커밋 확인
  7. DB의 Kafka 발송 완료 기록

별도 수신 스레드
  8. Kafka에서 확정 메시지 읽기
  9. eventId 중복 확인 + 결과 보관 + 마지막 금융 순번을 같은 DB 트랜잭션으로 저장
  10. DB 커밋이 끝난 뒤 Kafka offset 확정
```

5번부터는 고객 주문 처리와 별도입니다. Kafka가 꺼져도 DB 저장 공간이 남아 있는 동안 거래와 발송 대기 기록을 저장할 수 있습니다. 무한히 저장할 수 있다는 뜻은 아닙니다.

HTTP 알림이 성공해도 Kafka 대기는 남을 수 있습니다. 반대로 Kafka가 성공해도 HTTP 알림은 재시도 중일 수 있습니다. 어느 한쪽의 성공을 다른 쪽 성공으로 바꾸지 않습니다.

## 가장 중요한 실패 예시 두 가지

**Kafka에는 보냈지만 7번 DB 완료 기록이 실패했습니다.**

보낸 것을 모르므로 같은 결과를 다시 보냅니다. 두 메시지의 eventId는 같고 발송 실행 UUID는 다릅니다. 받는 쪽은 eventId와 업무 내용이 같은지 확인합니다. 같은 결과이면 새 업무 반영 없이 책갈피만 이어 갑니다. 같은 ID인데 내용이나 순번이 다르면 오류로 멈춥니다.

**9번 DB 저장은 됐지만 10번 책갈피 저장이 실패했습니다.**

다음 실행에서 같은 메시지를 다시 읽을 수 있습니다. 이미 저장한 eventId이므로 중복을 걸러 냅니다. DB보다 책갈피부터 저장하지 않는 이유입니다. 반대로 책갈피부터 넘겼다가 DB 저장에 실패하면 필요한 소식을 놓칠 수 있습니다.

Kafka의 producer idempotence만으로 앱 재전송과 DB 저장까지 모두 중복 제거되는 것은 아닙니다. 이번 방식은 전달 중복을 허용하고 수신 DB에서 중복 효과를 막습니다. DB와 Kafka를 하나의 분산 트랜잭션으로 묶은 구현이 아닙니다.

## 순서는 어떻게 지키나요?

- 발행 DB 세션 잠금으로 한 DB에 발행 담당자를 한 명만 둡니다. 네트워크 발송을 기다리는 동안 DB 트랜잭션이나 거래 행 잠금을 열어 두지 않습니다. 전용 DB 연결 한 개는 유지합니다.
- 한 번에 맨 앞 한 건만 보냅니다. 실패하면 다음 순번을 건너뛰지 않고 같은 머리 항목을 다시 처리합니다.
- Kafka transactional ID는 같은 DB·같은 순서 스트림의 재시작에서 동일하게 유지합니다. 새 producer가 초기화될 때 이전 producer를 차단하는 Kafka 장치를 사용합니다. 다른 환경에는 다른 ID·topic·group을 사용합니다.
- 파티션은 0번 한 개입니다. 시작할 때 파티션이 한 개인지 확인합니다. 실행 중 임의로 파티션을 늘리지 않습니다. 증설에는 상태 소유권과 분할 설계를 먼저 적용해야 합니다.
- 수신 측은 `read_committed`로 Kafka에서 커밋된 메시지만 읽습니다. 아직 본 적 없는 과거 금융 순번은 오류로 처리합니다. 이미 받은 eventId의 재전달은 허용합니다.

잘못된 JSON이나 알 수 없는 이벤트 버전도 건너뛰지 않습니다. 해당 메시지를 처리하지 못하면 소비 위치가 진행되지 않습니다. 실패 보관함으로 옮기고 다음 항목을 처리하는 정책은 이번에 넣지 않았습니다. 원인 확인 없이 책갈피를 강제로 넘기지 마세요.

## UUID와 Kibana

```text
원래 요청 root_uuid
  → 거래 실행 uuid
    → Kafka 발행 시도 uuid (재시도마다 새 값)
      → Kafka 수신 실행 uuid (재수신마다 새 값)
```

`event_id`는 같은 소식의 이름이고 UUID 실행값은 '이번에 일한 과정'의 이름입니다. `root_uuid`로 관련 실행을 모으고, 개별 `uuid`에서 로그 `sequence` 오름차순으로 읽습니다. `parent_uuid`로 이전 실행을 찾습니다.

로그는 `KAFKA_PUBLISH_STARTED`, `KAFKA_PUBLISH_COMMITTED`, `KAFKA_PUBLISH_RESULT_UNKNOWN`, `KAFKA_RECEIVE_STARTED`, `KAFKA_RECEIVE_COMMITTED`, `KAFKA_RECEIVE_RETRY_REQUIRED`로 구분합니다. 연결·설정 단계 실패는 아직 이벤트를 읽기 전이므로 특정 거래 UUID가 없는 작업자 로그일 수 있습니다. 실제 Kibana 화면에서 새 로그를 확인한 결과는 이번 검증에 포함하지 않습니다.

## DB와 코드를 같이 보기

| 저장 위치 | 의미 |
|---|---|
| 기존 `outbox`, `outbox_payloads` | 기존 확정 결과와 본문. Kafka가 미완료이면 본문을 정리하면 안 됨 |
| `kafka_order_deliveries` | 순번·Outbox ID·발송 시도 수·최근 실행 UUID·완료 시각 |
| `kafka_order_receipts` | 이미 받은 eventId·순번·업무 결과. 수신의 첫 업무 기능 |
| `kafka_order_checkpoint` | 수신 DB가 반영한 가장 큰 금융 순번 |

새 스키마는 Flyway `V28__kafka_order_delivery.sql`입니다. source의 `src/main/java/com/titanexchange/` 아래에서 읽습니다.

1. `trading/OrderTransactionService.saveResult`: 기존 거래 결과와 함께 Kafka 할 일을 넣는 시작점.
2. `kafka/KafkaOrderPublisher`: 맨 앞 읽기 → 발행 → Kafka 커밋 → DB 완료.
3. `kafka/KafkaPublisherLease`: 발행 담당자 한 명을 정하는 전용 DB 연결.
4. `kafka/KafkaOrderReceiver`: 메시지 읽기 → 수신 DB → 한 건의 offset 확정.
5. `kafka/KafkaOrderInbox`: 중복과 과거 순번 확인, DB 저장을 한 트랜잭션으로 묶음.
6. `kafka/KafkaOrderWorker`: 발행·수신 스레드 시작과 종료, 실패한 세션 재시작.
7. `kafka/KafkaOrderClients`: Kafka 설정을 한 곳에서 확인.

`db/operations/kafka_status.sql`은 읽기 전용 점검입니다. `pending=2`이면 아직 Kafka 완료 기록이 없는 결과가 두 건이라는 뜻입니다. `last_attempt_at`이 비어 있으면 아직 발송 시도도 안 한 항목입니다. 관리자 메뉴의 Kafka 전달 현황(`/admin/kafka`)에서도 앞의 발송 대기와 수신 보관 순번을 조회합니다. 자동 경보는 후속입니다.

## 설치·시작·종료

[환경 안내](../environment/03-services.md)의 Kafka 항목을 먼저 읽습니다. 핵심 명령은 다음과 같습니다.

```sh
./dev/kafka/start.sh
export KAFKA_ENABLED=true
./dev/start.sh
```

이미 앱이 실행 중이면 원래 실행 터미널에서 정상 종료하고 새 버전으로 시작합니다. `KAFKA_ENABLED`의 기본은 false입니다. false일 때 새 Kafka 대기를 만들지 않으며 과거 거래를 자동으로 옮기지 않습니다. true로 켠 뒤 저장한 해당 주문 결과부터 대상입니다. 기존 대기 행은 옵션을 꺼도 삭제하지 않습니다. 같은 DB를 쓰는 거래 인스턴스들의 캡처 옵션을 일관되게 유지해야 합니다.

`KAFKA_WORKER_ENABLED=false`이면 Kafka 할 일은 계속 기록하지만 자동 발행·수신은 시작하지 않습니다. 테스트·점검용입니다. 기본은 true입니다.

브로커 주소는 `127.0.0.1:19092`, topic은 `titan.order-results.v1`, transactional ID는 `titan-order-results-v1`, group은 `titan-order-receipts-v1`입니다. 각각 `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_ORDER_TOPIC`, `KAFKA_TRANSACTIONAL_ID`, `KAFKA_GROUP_ID`로 바꿀 수 있습니다. 시작 스크립트는 기본 topic만 만듭니다. 바꾸려면 해당 topic을 별도로 준비해야 합니다.

처리기를 멈출 때 앱을 정상 종료합니다. Kafka만 잠시 멈추려면 `./dev/services.sh stop kafka`를 사용합니다. named volume은 남습니다. volume을 지우면 아직 소비하지 않은 메시지와 소비 위치가 사라질 수 있습니다. DB의 전달 완료만 보고 모든 수신 업무가 끝났다고 단정하면 안 됩니다.

## 용량과 아직 남은 범위

로컬은 Apache Kafka 4.1.1 한 대, 파티션 1개, 복제 수 1입니다. `acks=all`이어도 한 대뿐이므로 고가용성 구성이 아닙니다. 클라이언트는 Boot 기준 Kafka clients 4.2.1이며 이 조합으로 실제 검증했습니다. KRaft를 사용하며 ZooKeeper는 새로 설치하지 않습니다.

시작 스크립트는 topic 보관 한도를 7일·256MiB로 설정합니다. 제한은 삭제 검사와 segment 단위로 적용되므로 정확한 디스크 상한이 아닙니다. 보관 기간이나 용량 때문에 읽기 전 메시지가 지워지는 상황을 이번 코드가 자동 복구하지는 않습니다. 초기 offset이 없거나 범위를 벗어나면 현재 남아 있는 가장 이른 기록부터 읽도록 설정했습니다. 이 경우 누락을 자동으로 증명하는 기능은 후속입니다. 재해 복구에서는 DB 보관 결과와 소비 진행을 대조하고 명시적으로 재발행해야 합니다.

DB 발송 대기·수신 기록에는 자동 보존 기간이나 적체에 따른 주문 접수 차단을 아직 넣지 않았습니다. 전달이 장기간 중단되면 데이터가 계속 증가합니다. 금융 정확성을 지키는 전제 아래 저장 용량·대기 수·가장 오래된 항목·consumer lag 경보와 처리 정책을 후속으로 정해야 합니다.

다중 브로커 복제·인증/TLS·다른 장비에서의 네트워크 분리·부하 성능은 후속입니다. 거래 원장을 재정산하지 않는 기본 결과 전달 기능이며 운영 준비 완료가 아닙니다.

## 실행 검증과 실제 결과

```sh
./gradlew test bootJar
python3 dev/kafka/verify.py
```

도구는 임의 이름과 포트의 Kafka·전용 `titan_test` PostgreSQL을 만들고 이번 실행이 만든 컨테이너만 지웁니다. 기존 개발 앱·DB·브로커는 변경하지 않습니다. 결과는 `dev/runtime/kafka-verification/`의 `database.log`, `delivery.log`, `outage.log`에 남습니다.

2026-11-01 실제 확인: 단위 83개, DB 20개, 실제 전달 1개·중단 1개 시나리오와 실행 JAR 빌드 통과.

- Kafka 대기 삽입이 실패하면 주문·잔고·기존 Outbox도 함께 롤백됩니다. 같은 주문 재요청은 Kafka 대기를 추가 생성하지 않습니다.
- 같은 DB의 두 번째 발행자는 잠금을 얻지 못하며 정상 해제 후에는 새 담당자가 얻습니다.
- 같은 eventId의 중복, 내용이 다른 ID 재사용, 알 수 없는 과거 순번을 구분합니다.
- Kafka 커밋 직후 DB 완료 저장 실패를 주입했습니다. 소식 2개가 메시지 3개로 전달됐지만 수신 DB에는 2개만 반영됐습니다. 재시도의 root UUID는 같고 발행 실행 UUID는 달랐습니다.
- 실제 발행·수신 작업자를 시작해 다음 주문도 자동 전달하고 정상 종료했습니다. 최종 잔고·원장 정합성을 확인했습니다.
- 브로커 컨테이너를 실제 종료한 뒤에도 새 주문은 확정되고 Kafka 대기는 미완료로 남았습니다. 브로커 재시작 후 같은 실행 앱이 회복하는 장애 실습은 별도입니다.
- offset은 수신 DB 메서드가 반환한 뒤에만 확정합니다. DB 오류·잘못된 JSON에서는 확정 호출을 하지 않는 단위 검증을 추가했습니다.

이 결과는 한 장비의 기능·실패 흐름 검증입니다. 처리량 향상이나 네트워크 분할 중 무손실을 측정한 결과가 아닙니다. 이전 producer fencing의 복합 장애 상황, 소비 DB 커밋 직후 프로세스 강제 종료는 후속 장애 범위입니다.

공식 참고: [KafkaProducer 트랜잭션과 재전송](https://kafka.apache.org/41/javadoc/org/apache/kafka/clients/producer/KafkaProducer.html), [KafkaConsumer 수동 offset](https://kafka.apache.org/41/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html), [Apache 단일 노드 구성 예](https://github.com/apache/kafka/blob/4.1.1/docker/examples/docker-compose-files/single-node/plaintext/docker-compose.yml). 2026-11-01 확인.


## 주문 결과로 전광판도 갱신하기

고객이 매수 주문 1개를 취소하면 전광판에서도 그 주문이 사라져야 합니다. 이제 Kafka 수신기가 DB의 현재 호가를 읽어 Redis에 게시합니다. 이벤트의 수량을 더하고 빼는 방식이 아니므로 같은 취소 이벤트를 다시 받아도 수량을 두 번 빼지 않습니다.

`offset`은 “이 메시지까지 처리를 마쳤다”는 책갈피입니다. 처리 순서는 수신 DB 커밋 → 시세 갱신 → 책갈피 확정입니다. Redis 호출은 DB 트랜잭션 밖에서 수행합니다. Redis 실패 시 책갈피를 옮기지 않습니다. 재수신 때 DB에는 중복 기록을 넣지 않지만 Redis 갱신은 다시 시도합니다. Redis 성공 후 책갈피 저장만 실패한 경우도 같은 방식입니다.

`KafkaMarketRefresh.refresh`가 주문 ID로 시장을 찾고 `MarketSnapshotService.read`로 현재 확정 상태를 읽습니다. 이 상태가 이벤트 순번보다 뒤처져 있으면 재시도합니다. 기존 Redis Lua 순번 비교가 과거 값의 덮어쓰기를 막습니다. 다른 요청이 더 최신 값을 이미 게시했다면 신선한 값을 확인하고 성공으로 처리합니다. 주문 자체가 만들어지지 않은 거절 결과는 갱신할 호가가 없습니다. 주문 ID가 있는데 DB에서 시장을 못 찾으면 조용히 건너뛰지 않고 중단·재시도합니다.

### 실행과 중단

기존 Kafka·Redis 시작 안내대로 두 서비스를 켜고 앱에 `KAFKA_ENABLED=true`, `MARKET_REDIS_ENABLED=true`를 함께 설정해 재시작합니다. IntelliJ 실행 환경 변수도 같습니다. 주문·취소 후 같은 수신 UUID에서 `KAFKA_MARKET_REFRESHED` 다음 `KAFKA_RECEIVE_COMMITTED`를 확인합니다. 시세 값의 만료 시간은 계속 1초이며, 아무 이벤트가 없는 시장은 기존 조회 경로에서 다시 채웁니다.

Redis를 끈 앱 구성은 수신 보관까지만 수행합니다. 같은 consumer group에 속한 앱은 반드시 같은 Redis 사용 설정·주소를 사용해야 합니다. Redis를 비활성화해 소비한 과거 이벤트를 나중에 자동 재생하지 않습니다. 이때도 조회 시 DB로 캐시를 재구축합니다. 기능을 끄려면 앱의 두 사용 옵션을 false로 바꾸고 재시작한 뒤 선택 서비스를 종료합니다. 데이터를 지울 필요는 없습니다.

### 한도와 아직 남은 일

현재 단일 파티션 수신기가 한 건씩 DB 시세를 읽습니다. Redis 장애 때 이 소비 흐름은 멈추지만 거래 엔진은 이 응답을 기다리지 않습니다. 계속되는 주문의 적체 한도·경보는 후속입니다. 이벤트마다 DB 조회가 생기므로 고처리량 최적화 완료가 아닙니다. 여러 이벤트를 묶어 최신 시세 한 번만 읽는 최적화는 측정 후 검토합니다. 수신 DB checkpoint는 보관 순번이며 Redis 갱신 완료 순번과 같다고 단정하면 안 됩니다. 시장 중지·재개 등 주문 결과 외 변경은 기존 만료·재조회로 반영합니다.

검증: 수신 순서와 Redis 실패 후 중복 재시도는 단위 테스트로 확인합니다. 실제 Redis·PostgreSQL에서는 주문 취소 결과를 수신기에 직접 넣고 캐시 만료를 기다리지 않고 빈 호가가 게시되는지, 중복 수신 기록이 한 건인지 확인합니다. 이 추가 검증은 실제 Kafka 브로커까지 포함한 통합 실행은 아닙니다.


## 관리자 화면에서 어디가 밀렸는지 보기

주문은 끝났는데 시세가 바뀌지 않는다면 먼저 “소식이 아직 나가지 않았는지”를 확인합니다. 관리자 메뉴 → **Kafka 전달 현황**으로 이동하세요. 주소는 `/admin/kafka`이며 `ORDER_READ` 권한이 필요합니다.

- 마지막 발송 대상 등록 순번: DB에 전달할 일로 등록된 가장 큰 번호입니다.
- 마지막 수신 DB 보관 순번·시각: 수신자가 DB에 결과를 남긴 위치입니다. 그 뒤 Redis 갱신이나 Kafka offset 저장에서 실패할 수 있습니다.
- 발송 대기: Kafka 발송 완료를 DB에 표시하지 못한 항목입니다. 아직 시도하지 않았으면 그대로 표시합니다. 시도했다면 UUID를 복사해 Kibana에서 검색합니다.

예를 들어 등록 순번 100, 수신 순번 80이어도 “20건 밀렸다”고 계산하면 안 됩니다. 전체 명령 순번에는 Kafka 주문 결과로 보내지 않는 명령도 들어갑니다. 이 화면은 브로커의 실제 consumer lag를 조회하지 않습니다.

첫 대기 항목의 시도 횟수만 늘어난다면 그 UUID로 발송 로그를 확인합니다. 대기가 없는데 시세가 그대로라면 수신 실패 로그와 Redis 연결을 확인합니다. 빈 대기 목록만으로 전체가 정상이라고 판단하지 않습니다.

### 실제 조회 방법과 부하

`AdminKafkaController` → `AdminKafkaService` → `AdminKafkaMapper` 순서입니다. 읽기 전용 트랜잭션에서 같은 DB 스냅샷을 조회합니다. 발송 대기는 순번 인덱스로 최대 21건만 읽고 20건을 보여줍니다. 21번째가 있으면 “21건 이상”이라고 표시합니다. 전체 COUNT와 깊은 OFFSET 페이지는 사용하지 않습니다. 수신 위치는 checkpoint와 순번 인덱스를 사용합니다. 조회 제한 시간은 3초입니다.

새로고침할 때만 다시 조회하며 자동 반복 조회는 하지 않습니다. 이 앱의 Kafka·작업자·Redis 설정도 표시하지만 다른 서버의 설정이나 작업자 생존 상태를 뜻하지 않습니다. DB 조회 실패는 HTTP 503과 오류 안내로 표시하며 0건으로 바꾸지 않습니다. 재전송·원장 수정 버튼은 없습니다.

### 실행과 검증 범위

새 버전 앱을 실행하고 관리자 로그인 후 Kafka 전달 현황을 엽니다. Kafka 옵션이 꺼져 있어도 기존 DB 기록을 읽을 수 있습니다. 종료는 기존 앱 종료 절차와 같습니다. 새 오픈소스나 환경 변수는 필요하지 않습니다.

단위 테스트는 21건 중 앞의 20건 표시와 checkpoint 누락의 오류 처리를 확인합니다. DB 테스트는 실제 PostgreSQL에서 발송 대기·시도 UUID·수신 보관·발송 완료 제외를 확인하고, 관리자 로그인·권한·빈 화면 렌더링을 검사합니다. 실제 브라우저 클릭, 브로커 lag, 부하 성능과 자동 경보는 별도 범위입니다.
