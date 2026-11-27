# 기술 공통 모듈 — 여러 업무가 함께 쓰는 작은 도구

## 어떤 일을 하나요? 작은 예시부터

정산 결과를 외부 기관에 알려주는 일을 생각해 봅시다. 업무 코드는 “누구에게 얼마를 지급했는지”를 정합니다. 공통 코드는 “JSON으로 바꾸고, 연결 시간을 제한하고, 요청 결과를 기록하는 방법”을 담당합니다. 두 곳에서 똑같이 하던 일을 한 곳에서 관리하는 것이 공통화입니다.

이번 범위는 합의한 기술 공통1~12번입니다. 고객/관리자 권한 확인과 금액 검증(13·14번)을 새 구조로 통합한 작업은 아닙니다. 공통 클래스를 만들기만 한 것이 아니라 아래 실제 사용처에 연결했습니다. 현재는 8개 foundation-* Gradle 라이브러리로 분리되어 필요한 것만 의존할 수 있습니다. 로컬 Maven 발행과 저장소 밖 소비자 예제로 확인합니다. [분리 구조·최소 예제·설정·트랜잭션 경계](../../development/performance-ha/reusable-modules.md)를 함께 읽으세요.

## 용어를 쉽게 풀면

TTL은 캐시를 얼마 동안 보관할지입니다. offset은 Kafka에서 어디까지 처리했는지 표시하는 위치입니다. UNKNOWN은 실패 확정이 아니라 “상대가 처리했을 수도 있는데 아직 모른다”는 뜻입니다. Mapper는 객체와 JSON을 바꾸는 도구입니다. 공통화는 이런 도구의 사용 규칙을 모으는 것이며, 모든 업무를 하나의 서비스로 합치는 것은 아닙니다.

## 실제 처리 순서

정산/Ramp: 작업자 시작 → PollingWorkers가 runOnce 호출 → 업무가 처리 대상을 선택 → 금융 엔진이 소유권 예약 → 외부 Gateway 호출 → RestClients가 HTTP 통신 → 업무가 응답 서명/상태 확인 → 금융 엔진에 결과 보고.

주문 결과 Kafka: 업무가 대기 이벤트 조회 → 자식 UUID 생성 → Kafka 트랜잭션 시작 → KafkaTransport.send → Kafka 트랜잭션 확정 → DB 완료 표시. 수신은 DB 중복 방지 → Redis 갱신 → 그 레코드까지 offset 확정입니다. 이 순서는 공통 클래스 안에 숨기지 않았습니다.

## 주요 클래스는

| 번호 | 항목·클래스 | 맡은 일 | 실제 적용 |
|---|---|---|---|
| 1 | JSON / JsonSupport | 기본 Mapper 한 개를 공유합니다. 별도 보관·서명 형식은 변경하지 않습니다. | 주문·입출금·재생·시세 등 기본 JSON 변환 |
| 2 | Redis / RedisStore | 문자열/객체 읽기·TTL 저장·삭제·다건 읽기·Lua 실행입니다. | RedisMarketSnapshotStore의 조회와 순번 비교 스크립트 실행 |
| 3 | 로그·비동기 추적 / TraceHeaders | logging의 UUID/MDC/TracedTask를 유지하고 HTTP 추적 헤더를 공유합니다. | 정산·Ramp·Outbox·파트너 콜백 |
| 4 | Kafka / KafkaTransport | 클라이언트 생성·send·처리한 한 건의 offset 확정을 제공합니다. | KafkaOrderClients/Publisher/Receiver |
| 5 | RestClient / RestClients | 연결/응답 제한 시간과 요청 계측을 공유합니다. 라이브러리의 GET/POST API를 그대로 사용합니다. | Outbox·파트너 콜백·정산·Ramp 설정 |
| 6 | 작업자 실행 / PollingWorkers | 시작·반복·유휴 대기·중단·종료 대기를 담당합니다. | SettlementWorker·RampWorker·AnalyticsRelay |
| 7 | 재시도 간격 / RetryDelay | 초기 간격부터 두 배씩 늘려 최대 간격에서 멈춥니다. | OutboxStore와 PartnerCallbackStore |
| 8 | 외부 요청 결과 / DeliveryStatus | SUCCESS/TEMPORARY_FAILURE/PERMANENT_FAILURE/UNKNOWN을 구분합니다. | Outbox DeliveryResult와 PartnerCallbackStore |
| 9 | 오류 응답 / ApiProblems | ProblemDetail에 실행 UUID와 루트 UUID를 붙입니다. | ApiExceptionHandler |
| 10 | 페이징 / PageSlice | size+1개의 조회 결과에서 size개와 hasNext를 나눕니다. | 입금·출금 QueryService |
| 11 | 암호·서명 / CryptoSupport | SHA-256과 HMAC-SHA256 계산만 공유합니다. | PartnerSignature와 PartnerApiFilter |
| 12 | 시간·DB 결과 검증 / Checks | 업무가 정한 최대 조회 기간과 한 건 변경 조건을 검사합니다. | HistorySearch와 OutboxStore |

## 공통 처리와 업무별 처리

- JSON: 생성 후 설정을 바꾸지 않는 기본 Mapper를 공유합니다. 이름 변환·제외 필드 같은 특수 설정은 전용 Mapper로 남깁니다. 직렬화 형식을 한꺼번에 바꾸면 서명·저널 재생이 달라질 수 있기 때문입니다.
- Redis: 공통 접근 실패를 null로 숨기지 않습니다. 시세 캐시의1초 유효 기간과 순번 역전 방지 Lua는 시세 업무가 정합니다. getMany의 각 null은 해당 키 없음이라는 Redis 의미를 유지합니다.
- Kafka: 토픽·partition·key·transactional.id·소유권은 업무가 정합니다. send가 반환됐다는 사실을 발송 확정으로 보지 않습니다. 기존 주문 발행자는 commitTransaction 성공 후 DB를 갱신합니다. 이벤트 본문의 루트/발행 UUID도 유지합니다.
- 로그: 기존 TraceContext/MdcScope/TracedTask가 이미 공통이므로 복제하지 않았습니다. HTTP의 TraceHeaders만 추가했습니다. 새 비동기 작업과 재시도는 기존 규칙대로 새 실행 UUID를 만듭니다.
- HTTP:4개 업무의 연결3초·응답5초와 리다이렉트 금지를 유지합니다. RestClients는 재시도 루프를 추가하지 않습니다. 인증/서명/멱등 키는 업무 요청에서 설정합니다. 로그는 메서드·응답 상태·헤더 수신까지 걸린 시간 또는 오류 종류만 기록하며 URL·본문·인증 헤더는 기록하지 않습니다. 이 시간은 전체 응답 본문 처리 시간이 아닙니다.
- 작업자: 생성자가 runOnce를 전달합니다. 상속하지 않습니다. 처리 소유권과 상태 전이는 각 업무에서 확인합니다. 종료 후 이전 스레드가 살아 있으면 다시 시작하지 않습니다.
- 결과/재시도: 503은 재시도 검토 대상이라는 기술 분류일 뿐입니다. 송금이 실제 실패했다거나 재송금해도 된다는 의미는 아닙니다. 외부 결과 조회·최대 횟수는 업무가 판단합니다.
- 페이징: 응답 필드와 기존 커서 문자열은 유지합니다. PageSlice는 마지막 한 행과 다음 페이지 존재 여부만 나눕니다. 정렬·고객 권한·검색 조건 SQL은 공통화하지 않습니다.
- 암호: 서명 원문 구성, 시각 허용 범위, 비교 방식과 키 관리는 기존 파트너 코드에 남겼습니다. OTP와 AES 암호문 형식은 변경하지 않았습니다.
- 검증: Checks는 업무가 전달한 제한과 메시지만 사용합니다. 트랜잭션을 시작하거나 자동 재시도하지 않습니다.

## 고장 나거나 중복 요청이 들어오면

Redis 장애는 기존 시세 서비스가 DB 조회 제한과 함께 처리합니다. Kafka 발송 결과가 불명확하면 기존 주문 발행자가 같은 이벤트를 재처리하고 수신자가 중복을 제거합니다. HTTP 시간 초과는 정산 성공/실패로 단정하지 않습니다. 작업자 종료 신호는 interrupt로 전달하고 전체 작업자의 종료 확인을 합쳐 기본10초로 제한합니다. 대기 시간이 지나도 살아 있으면 종료 미확인 오류로 남기고 재시작하지 않습니다. JSON 오류는 그대로 상위 업무로 전달됩니다. 공통화 때문에 실패를 정상 응답으로 바꾸는 처리는 없습니다.

## 어디를 고치고 어떻게 확인하나요?

연결 시간은 각 Configuration에서 Duration을 전달합니다. 발송 간격은 업무 Store에서 RetryDelay의 초기/최대 값을 전달합니다. 업무를 추가할 때 해당 클래스만 조합하고 필요하지 않은 Redis/Kafka 서버를 새로 시작할 필요는 없습니다. 기술 공통 패키지는 거래 업무 클래스를 참조하지 않습니다. logging은 기존 공통 추적 모듈로 재사용합니다.

```java
var json = JsonSupport.mapper();
String body = json.writeValueAsString(request);

// transport를 소유한 Bean은 종료 시 close합니다.
var client = RestClients.create(transport, Duration.ofSeconds(5));
var response = client.post().uri(endpoint).body(body)
    .retrieve().body(Reply.class);

var slice = PageSlice.of(rows, 50);
int seconds = RetryDelay.seconds(attempt, 5, 300);
```

## 검증 범위

단위/HTTP: JSON 금액·시각과 병렬 변환, 재시도 상한, 결과 분류, 페이지 복사, 시간/DB 검사, HMAC 표준 벡터, 추적 헤더, Kafka 한 건 offset 확정, Redis 오류 전파, 작업자 종료/재시작, HTTP 리다이렉트 미추적과503 POST 단일 호출을 검사합니다.

실제 PostgreSQL·Redis·Kafka 검증 결과는 development/performance-ha/progress.md의 이번 기록을 따릅니다. 운영 트래픽 성능 향상이나 서로 다른 호스트의 장애 복구를 새로 달성했다는 뜻은 아닙니다. 실행 중 앱에 새 JAR를 적용할 때는 앱을 정상 종료하고 빌드/재시작합니다.

## 소스 위치

- `modules/foundation-json/src/main/java/com/titanexchange/common/JsonSupport.java`

- `modules/foundation-redis/src/main/java/com/titanexchange/common/RedisStore.java`

- `modules/foundation-http/src/main/java/com/titanexchange/common/TraceHeaders.java`

- `modules/foundation-kafka/src/main/java/com/titanexchange/common/KafkaTransport.java`

- `modules/foundation-http/src/main/java/com/titanexchange/common/RestClients.java`

- `modules/foundation-workers/src/main/java/com/titanexchange/common/PollingWorkers.java`

- `modules/foundation-core/src/main/java/com/titanexchange/common/RetryDelay.java`

- `modules/foundation-core/src/main/java/com/titanexchange/common/DeliveryStatus.java`

- `modules/foundation-http/src/main/java/com/titanexchange/common/ApiProblems.java`

- `modules/foundation-core/src/main/java/com/titanexchange/common/PageSlice.java`

- `modules/foundation-core/src/main/java/com/titanexchange/common/CryptoSupport.java`

- `modules/foundation-core/src/main/java/com/titanexchange/common/Checks.java`

## 기술 공통1~12번 구현·검증 결과 (2026-11-11)

common 패키지의12개 클래스를 만들고 기존 업무 사용처까지 연결했습니다. 기존 logging의 UUID·MDC·비동기 처리도 재사용합니다. 클래스만 만든 미사용 뼈대가 아니라 JSON, Redis 시세, Kafka 발행/수신,4개 RestClient 설정, 정산/Ramp 작업자, 알림 재시도, API 오류, 입출금 페이징, 파트너 서명, 조회 기간·DB 변경 건수 검사에 적용했습니다. 업무 예시·적용표는 위 설명을 따릅니다.

- 단위·로컬 HTTP127개 통과, 실행 JAR 빌드 통과.
- 일반 DB402개 실행:396개 통과, 조건부5개 미실행, 고가용성 초기 상태 전환1개 시간 제한 실패. 실패한 EngineFailoverDatabaseTest를 새 전용 DB에서 별도 실행하여3개 모두 통과했습니다. 최초 실패 원인은 확정하지 않았고 전체402개가 한 번에 모두 통과했다고 표시하지 않습니다.
- 격리된 Redis: 기본 캐시 공유/순번/만료, 공통 JSON 저장/다건 조회/삭제, DB 연계, Redis 중단 시 대체 조회 통과.
- 격리된 Kafka: DB 연계·실제 발송/수신·브로커 중단 검증 통과.
- 운영 자산 연결·운영 부하 측정·서로 다른 호스트 장애 검증을 추가 수행한 작업은 아닙니다.

재현: 소스의 `./gradlew test`, `PARTNER_TEST_FILTER='*' python3 dev/partner/verify.py`, `PARTNER_TEST_FILTER='*EngineFailoverDatabaseTest' python3 dev/partner/verify.py`, `python3 dev/redis/verify.py`, `python3 dev/kafka/verify.py`. JDK25와 Docker가 필요합니다. 검증은 임시 컨테이너를 만들고 자신이 만든 것만 정리합니다. JSON/API/저널 형식과 금융 순서를 유지하며 DB 스키마 변경은 없습니다.
