# 공통 모듈 정리 — 필요한 도구만 꺼내 쓰기

## 먼저 작은 예시

쇼핑몰에서 상품 조회 결과를 JSON으로 만들고 싶다고 생각해 봅시다. 코인 주문·지갑·잔고 코드까지 가져올 이유는 없습니다. 이제 `foundation-json` 하나를 의존하면 JSON 도구를 쓸 수 있습니다. 거래소도 같은 라이브러리를 사용합니다. 복사해 따로 고치는 코드가 아닙니다.

모듈은 도구 상자입니다. 의존성은 그 상자를 사용하기 위해 필요한 다른 상자입니다. 공통 모듈은 “통신을 어떻게 할까”를 맡고, 업무 모듈은 “누구에게 얼마를 보낼까”를 맡습니다.

## 요청한 10가지 기준은 어떻게 반영했나요?

| 기준 | 실제 반영 | 확인 위치 |
|---|---|---|
| 모듈 경계 | 기술 공통을 8개 Gradle 라이브러리로 분리. 주문·잔고·거래소 분석 변환기 의존 금지 | modules/foundation-*, dev/check_module_boundaries.py |
| 독립 사용 | 자체 settings.gradle을 가진 소비자 9개. 저장소 밖에서 발행된 JAR/POM만 사용 | examples/reuse, dev/verify_reuse.py |
| 읽는 흐름 | 얇은 도구를 조합하고 업무 흐름은 기존 서비스에 유지. 수집기는 전체 입력 검증 후 발행 | EventIngestion.accept, SettlementWorker.runOnce |
| 이름·구조 | foundation-* 이름, 공통 build-library.gradle, 생성자/정적 팩토리 명시적 설정 | 모듈별 build.gradle |
| 중복 | 기존 JSON·HTTP·Redis·Kafka·재시도·페이징·로그의 실제 사용처를 같은 JAR로 연결 | 공통 모듈 설명서의 적용표 |
| 트랜잭션 | 도구에서 자동 DB 트랜잭션/재송금하지 않음. 아래 업무별 경계 명시 | AnalyticsRelay, SettlementWorker, OutboxWorker |
| 비동기 | PollingWorkers의 전체 종료 제한·재시작 차단 보강. TracedTask의 자식 UUID와 예외 전달 유지 | workers/logging 예제와 단위 검사 |
| 설정 | HTTP 제한 시간, 작업자 수/이름/유휴/종료 시간, 수집기 Clock·이벤트 종류 검증 | 생성자와 설정 표 |
| 테스트 편의 | HttpClient/RedisTemplate/Kafka Producer/Clock/Publisher/runOnce를 전달해 대체 가능 | 독립 예제와 기존 실제 연결 검사 |
| 설명·예제 | 아래 책임 표, 모듈별 안내, 실행 가능한 예제, 별도 교육 텍스트 | learning/modules, learning/reusable-modules.txt |

전체 업무 클래스를 일괄 재작성하거나 예외를 하나로 감춘 작업은 아닙니다. 금융 처리 순서·저널 형식·DB 스키마는 유지합니다.

## 상자별 책임과 읽는 순서

| 라이브러리 | 읽는 순서/대표 클래스 | 실패와 변경 위치 |
|---|---|---|
| foundation-core | PageSlice, RetryDelay, Checks, DeliveryStatus, CryptoSupport | 페이지 크기·기간 등 잘못된 값은 거절. SQL/권한/서명 원문은 호출 업무에 남음 |
| foundation-json | JsonSupport.mapper → write/read | 변환 오류를 그대로 전달. 기본 형식만 공유; 서명·저널 전용 형식을 강제 교체하지 않음 |
| foundation-http | RestClients.transport → create → RestClient 요청; TraceHeaders, ApiProblems | 연결/응답 제한을 호출자가 전달. 자동 재시도/리다이렉트 없음. transport 생성자가 종료 소유 |
| foundation-redis | 연결 객체 주입 → RedisStore.get/put/execute | 키 없음은 null, 통신 오류는 예외. TTL·순번 Lua·DB 대체 조회 정책은 시세 업무 |
| foundation-kafka | 설정 전달 → producer/consumer → send → 업무 확정 → commitProcessed | send Future 확인 필요. 토픽/분할/트랜잭션/중복 방지는 업무 책임 |
| foundation-logging | TraceContext → MdcScope → TracedTask.child | 자식마다 새 UUID. 예외를 다시 던지고 MDC 복원. 재시도는 새 래퍼 생성 |
| foundation-servlet | Slf4jMDCFilterConfiguration → Slf4jMDCFilter → logging | 웹 요청의 추적 시작/정리. HTTP 클라이언트만 쓰면 이 모듈 불필요 |
| foundation-workers | runOnce 전달 → start → 반복 → stop | 기본 유휴500ms, 전체 종료10초. 종료 안 되면 오류·재시작 거절. 업무 실패는 기록 후 다음 반복 |

의존 방향은 앱 → 기술 라이브러리 → 외부 라이브러리입니다. foundation-http → foundation-logging, foundation-servlet → foundation-logging, foundation-redis → foundation-json만 내부 기술 의존입니다. core는 Spring·Kafka·Jackson 실행 라이브러리가 필요 없습니다. 기존 분석 라이브러리는 그대로 독립적이고, analytics-example에서 불필요했던 titan-analytics 의존만 제거했습니다.

## 업무 흐름과 트랜잭션을 같이 읽기

### 외부 정산

SettlementWorker: 대상 조회 → 금융 엔진에 소유권 확보 요청 → 외부 상태 조회/필요 시 전송 → 금융 엔진에 결과 보고입니다. 외부 HTTP 호출을 금융 엔진의 처리 함수에 집어넣지 않습니다. HTTP 시간 초과는 “송금 실패”가 아니라 “결과를 아직 모름”입니다. 다음 실행은 상태를 조회하고 같은 돈을 함부로 다시 보내지 않습니다.

### 알림 발송

OutboxWorker: Store에서 작업 확보 → HTTP 발송 → Store에서 결과 저장입니다. 발송 성공 직후 DB 저장 전에 죽을 수 있으므로 수신자는 같은 알림 ID를 중복 처리하지 않아야 합니다. 중단 시 진행 중 발송을 최대20초 기다리는 정책이 있어 PollingWorkers의 즉시 interrupt 정책과 합치지 않았습니다.

### 분석 이벤트 발행

AnalyticsRelay는 예외입니다. 분석 Outbox 행을 DB 트랜잭션에서 잠근 채 Kafka 발행 확인을 기다리고, 성공한 행을 완료 처리합니다. 금융 잔고 행은 바꾸지 않지만 Kafka가 느리면 해당 DB 연결/행 잠금이 길어질 수 있습니다. Kafka 발행 후 DB 롤백이 발생하면 같은 eventId가 재발행될 수 있으므로 뒤에서 중복을 제거합니다. 공통 유틸이 이 경계를 숨기거나 DB와 Kafka의 원자적 커밋을 보장하지 않습니다.

### 입력 수집

EventIngestion: 목록 크기 → 허용 종류·발생 시각 → 초당 한도 예약 → 순서대로 발행입니다. Clock과 EventPublisher를 주입하므로 시간을 기다리거나 실제 Kafka 없이도 검증할 수 있습니다. 여러 건 중 일부 발행 후 실패할 수 있으며 같은 eventId로 재시도합니다. 초당 한도는 인스턴스 내부 제한이며 분산 전체 한도가 아닙니다.

## 설정과 반환값을 읽는 규칙

자동 연결·자동 활성화는 하지 않습니다. 필요한 Configuration이 Bean을 만들고 활성화 여부는 앱이 결정합니다. HTTP 연결/응답 시간은 양수 필수이고 재시도 기본값은 없음입니다. PollingWorkers는 1~4개, 이름·처리 함수·로거 필수, 유휴·종료 시간 양수입니다. 수집기는 발행기·Clock·비어 있지 않은 종류 목록·양수 초당 한도가 필요합니다. Redis put의 TTL도 양수입니다.

입력/설정 오류는 IllegalArgumentException, 필수 객체 누락은 명확한 메시지의 NullPointerException, 실행 상태 위반은 IllegalStateException을 사용합니다. 외부 통신 예외는 원래 원인을 보존합니다. HTTP 상태로 바꾸는 작업은 API 계층에 남깁니다. 모든 오류를 “실패=false”로 바꾸지 않습니다. PageSlice는 items와 hasNext를 반환하고 커서 생성·정렬 SQL은 업무가 소유합니다.

## UUID는 어떻게 이어지나요?

요청 A에서 비동기 B/C를 만들면 A/B/C는 각자 uuid와 sequence를 가집니다. root_uuid는 공통이고 parent_uuid로 출발점을 찾습니다. Kibana에서는 uuid 하나를 선택해 sequence 오름차순으로 읽습니다. 병렬 B/C를 합쳐 정렬한 숫자는 전체 업무의 확정 순서가 아닙니다. 금융 순서는 엔진의 순번으로 판단합니다.

TracedTask는 제출 시 부모를 캡처하고, 한 번 실행한 래퍼의 재사용을 막습니다. 실행기는 호출자가 생성·종료하고 Future의 실패/시간 초과를 확인해야 합니다. PollingWorkers는 시작한 스레드의 MDC를 복사하지 않습니다. 지속 업무는 저장된 root/parent로 매번 MdcScope를 만듭니다. 분석 EventTrace는 분석 이벤트 봉투의 추적을 담당하는 별도 어댑터로 유지하며 거래소 실행기를 의존하지 않습니다.

## 다른 프로젝트에서 실행하기

소스 루트에서 `python3 dev/verify_reuse.py`를 실행합니다. 순서는 경계 검사 → 단위 검사 → 로컬 Maven 발행 → 외부 임시 폴더의 소비자9개 실행입니다. 자세한 명령과 각 예제는 소스 `examples/reuse/README.md`를 보세요. 출력은 `dev/runtime/full-audit/reuse`에 남습니다. GitHub verify 작업에도 같은 검사를 연결했고, 통합 실행 작업은 modules/settings 변경에도 시작되도록 보완했습니다. 원격 CI 실행 결과는 로컬 검증과 별도입니다.

이전 클래스 이름을 보존했으므로 여러 JAR가 common/logging 패키지를 공유합니다. 일반 classpath 사용 기준이며 JPMS module-path 지원을 검증한 것은 아닙니다. foundation-logging은 Logback을 포함하므로 다른 SLF4J 구현체와 함께 넣지 않습니다. 사내 Maven 서버 공개·버전 호환성 정책은 별도 운영 설정입니다. release21 컴파일, 이번 실제 실행 JDK25입니다.

## 직접 확인한 범위

독립 예제는 최소 사용법·의존성·실패 계약을 검사합니다. Kafka 예제는 MockProducer, Redis 예제는 설정 검증이며 실제 서버 성공으로 표시하지 않습니다. 실제 Redis/Kafka/ClickHouse 및 금융 DB 검사는 별도 기능별 전체 점검 문서에서 결과를 구분합니다. 테스트 통과가 운영 금융 연결이나 모든 호스트 장애 대응을 뜻하지 않습니다.

최종 로컬 검증: 단위141개, 외부 임시 소비자9개, 전체 DB402개 통과(조건부6개 별도), 실제 Redis/Kafka/분석 연결과 장애 복구 통과. [세부 실행 범위](../full-feature-audit.md)를 확인하세요.
