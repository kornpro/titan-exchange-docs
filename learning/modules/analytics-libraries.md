# 고객 분석: 수집에서 화면까지

## 어떤 일을 하나요?
고객이 거래 화면을 보고 100원어치를 사고 수수료 0.2원을 냈다고 생각하세요.
거래 앱은 돈을 정확하게 기록합니다. 분석 앱은 복사받은 기록으로 “누가 무엇을 얼마나 사용했지?”를 계산합니다.
잔고의 기준은 계속 PostgreSQL입니다. 분석 결과로 출금 가능 여부를 판단하지 않습니다.

이번 구현은 독립 Gradle JAR 7개와 Titan 연결 패키지입니다.
수집 → Kafka → Streams → ClickHouse → 관리자 조회까지 연결합니다.
기본은 꺼짐입니다. 운영 연결·대규모 처리량·독립 서버 고가용성이 검증됐다는 뜻이 아닙니다.

## 용어를 쉽게 풀면
- 이벤트: 이미 발생한 사건입니다. “매수 버튼 클릭”과 “매수 체결 완료”는 다릅니다.
- 인제스천: 들어온 사건을 검사해서 받아 주는 입구입니다.
- Outbox: 금융 기록과 같은 DB 트랜잭션에 넣는 발송할 편지입니다.
- Kafka: 편지를 여러 처리자가 읽도록 일정 기간 보관하는 전달 장치입니다.
- Streams: Kafka 편지를 읽으며 계산하는 Java 프로그램입니다. 별도 서버 제품을 설치하는 방식이 아닙니다.
- Window: 시간을 나눈 계산 상자입니다. 여기서는 1분 상자를 씁니다.
- Snapshot: “현재까지 3건, 합계 300원”이라는 전체 결과입니다. 100원씩 더하라는 명령이 아닙니다.
- ClickHouse: 쌓인 분석 결과를 기간·시장별로 찾아 집계하는 DB입니다.
- 가명 식별자: 고객 ID를 비밀 키로 변환한 값입니다. 완전한 익명화를 보장하지는 않습니다.

## 실제 처리 순서
1. 고객 웹은 TRADE, SECURITY, TRANSFERS 중 화면 이름만 보냅니다. 입력값·OTP·주소·URL은 수집하지 않습니다.
2. 서버가 로그인 고객을 확인합니다. 요청에서 고객 ID를 받지 않습니다. CSRF 보호도 유지합니다.
3. commands/trades/deposits/withdrawals 트리거가 금융 기록과 같은 트랜잭션에 Outbox를 씁니다.
   이 단계에서는 PostgreSQL 내부 INSERT만 실행하며 Kafka나 ClickHouse를 호출하지 않습니다.
4. Relay가 Outbox 한 행을 잠그고 Kafka 확인을 기다립니다. 성공 후 행을 삭제하고 실패하면 편지를 남깁니다.
   일련번호 커서를 건너뛰며 읽지 않으므로 먼저 시작하고 늦게 커밋한 편지도 빠뜨리지 않습니다.
5. Streams가 형식·시간·동일 ID 중복을 검사하고 고객별/전체 지표를 나눠 계산합니다.
6. Sink가 ClickHouse 저장에 성공한 뒤 Kafka 위치를 확정합니다.
7. ORDER_READ 권한이 있는 관리자가 /admin/analytics에서 최근 1~168시간을 조회합니다.

## 무엇을 계산하나요?
| 사건 | 의미 | 금액/시간 단위 |
|---|---|---|
| PAGE_VIEW | 허용된 화면 조회 | 건수, 금액 0 |
| PLACE_ORDER.SUCCEEDED / REJECTED | 주문 업무 결과 | 건수 |
| CANCEL_ORDER.SUCCEEDED / REJECTED | 취소 업무 결과 | 건수 |
| TRADE | 시장 체결 한 건을 한 번 계산 | 시장 quote 자산 |
| BUY_TRADE / SELL_TRADE | 매수/매도 고객의 거래 활동 | 시장 quote 자산 |
| FEE | 실제 체결 수수료 | 현재 Titan은 양쪽 모두 quote 자산 |
| DEPOSIT_CREDITED | 내부 잔고에 반영된 입금 | 입금 자산 |
| WITHDRAWAL_CONFIRMED | 최종 확인된 출금 | 출금 자산 |
| DEPOSIT_DURATION | 입금 최초 관찰→잔고 반영 | 밀리초 |
| WITHDRAWAL_DURATION | 출금 신청→최종 확인 | 밀리초 |

TRADE=100, BUY_TRADE=100, SELL_TRADE=100이어도 시장 거래대금은 100입니다. 셋을 더하지 마세요.
수수료 0.1+0.1이면 FEE 건수는 2, 합계는 0.2입니다. 서로 다른 자산의 금액은 합치지 않습니다.
시간 지표는 합계/건수를 저장하고 화면에서 평균을 표시합니다. 체인 자체 블록 생성 시간과는 다릅니다.
재조직에 따른 과거 통계 정정, 환불·수수료 취소 이벤트는 별도 정책입니다.

## 주요 클래스는 어디에 있나요?
| 파일 | 책임 |
|---|---|
| modules/analytics-clickhouse/src/main/java/com/titan/analytics/clickhouse/ClickHouseAnalytics.java | 저장·조회 SQL과 HTTP |
| modules/analytics-clickhouse/src/main/java/com/titan/analytics/clickhouse/ClickHouseSink.java | 저장 후 Kafka 위치 확정 |
| modules/analytics-example/src/main/java/com/titan/analytics/example/AnalyticsExample.java | 독립 실행과 종료 관리 |
| modules/event-core/src/main/java/com/titan/analytics/core/AnalyticsEvent.java | 사건 규격과 검증 |
| modules/event-core/src/main/java/com/titan/analytics/core/EventPublisher.java | 발송 확인 계약 |
| modules/event-core/src/main/java/com/titan/analytics/core/MetricSnapshot.java | 전체 결과와 버전 |
| modules/event-ingestion/src/main/java/com/titan/analytics/ingestion/EventIngestion.java | 형식·시간·배치·속도 검사 |
| modules/event-kafka/src/main/java/com/titan/analytics/kafka/EventTrace.java | 실행 UUID와 MDC 순번 |
| modules/event-kafka/src/main/java/com/titan/analytics/kafka/JsonSerde.java | JSON 변환 |
| modules/event-kafka/src/main/java/com/titan/analytics/kafka/KafkaEventPublisher.java | 확인을 기다리는 Kafka 발행 |
| modules/event-streams/src/main/java/com/titan/analytics/streams/AnalyticsTopology.java | 고객별/전체 1분 집계 |
| modules/event-streams/src/main/java/com/titan/analytics/streams/EventGate.java | 중복·지연·형식 검사 |
| modules/event-streams/src/main/java/com/titan/analytics/streams/MetricTotal.java | 건수·금액 누적 |
| modules/titan-analytics/src/main/java/com/titan/analytics/titan/TitanEvents.java | 거래소 사건 변환과 고객 가명 |

## 공통 처리와 업무별 처리
공통 JAR는 com.titan.analytics 아래에 있고 Titan DB를 모릅니다.
TitanEvents만 거래소 화면과 고객 가명 규칙을 압니다.
쇼핑몰에서는 PURCHASE 사건을 만들어 같은 수집/Kafka/계산/저장 모듈에 넘길 수 있습니다.
Root 거래 앱에서는 Streams를 실행하지 않습니다. event-streams와 RocksDB는 별도 분석 프로세스가 사용합니다.
인증·동의·고객 권한은 각 프로젝트의 입구 책임입니다. event-ingestion 자체가 로그인을 제공하지는 않습니다.
공통 모듈은 자동 설정 starter가 아닙니다. 생성자에서 의존성과 설정을 명시적으로 연결합니다.

## 고장 나거나 중복 요청이 오면?
- 웹 API는 한 사건 최대 4KB입니다. 공통 배치 수집은 1~50건을 전부 검증한 다음 발행합니다.
- 인스턴스당 초당 1,000건 제한은 보호 설정입니다. 보장 처리량이 아닙니다. 여러 서버의 전체 한도는 별도 관리합니다.
- 웹 전송 실패는 거래 화면을 막지 않습니다. 503이면 같은 ID로 한 번 재시도합니다. 금융 Outbox와 같은 영구 전달 보장은 없습니다.
- 금융 기록이 rollback되면 Outbox도 없어집니다. Kafka 결과가 불명확하면 같은 ID로 재발송할 수 있습니다.
- Streams exactly_once_v2는 Kafka 입력 위치·상태·출력을 함께 확정합니다. ClickHouse까지 자동 적용되지는 않습니다.
- 동일 고객 키의 eventId를 25시간 상태 저장소에서 중복 확인합니다. 사건 ID·발생시각·내용은 불변이어야 합니다.
- 고객 키나 기존 토픽 파티션 수를 바꾸면 중복 기억의 위치도 달라집니다. 기존 토픽을 임의로 증설하지 않습니다.
- 수집 API는 24시간 이전/60초 이후 사건을 거절합니다. Streams는 스트림 시각보다 24시간 넘게 늦은 사건과 미래 사건을 rejected 토픽으로 보냅니다.
- rejected에는 원문 대신 원본 토픽:파티션:offset과 사유를 남깁니다. 원본은 Kafka 보관 범위 안에서 확인합니다.
- ClickHouse에는 ReplacingMergeTree(version)로 누적 결과를 저장하고 FINAL로 최신 버전을 읽습니다. 재전송된 스냅샷 금액을 또 더하지 않습니다.
- Sink가 저장에 실패하면 Kafka 위치를 확정하지 않고 중단합니다. 해당 인스턴스로 다음 배치를 건너뛰지 못하게 막습니다.
- 다시 계산하려면 새 pipeline/토픽/상태 폴더를 만듭니다. 같은 pipeline의 상태만 지우고 기존 결과에 덮어쓰지 않습니다.
- 무제한 과거 보정은 없습니다. 24시간보다 늦은 사건은 원본 위치와 사유를 확인해 별도 재처리를 결정합니다.
- 분석 DB 조회 실패는 화면에서 503으로 표시합니다. 통계 0으로 숨기지 않습니다.

Outbox도 같은 PostgreSQL 디스크를 사용합니다. 외부 장애가 길어져 공간이 부족하면 거래 DB에 영향을 줄 수 있습니다.
대기 수는 최대 10,001까지 표시합니다. 수집을 끄면 그 이후 사건은 수집하지 않으므로 누락 구간을 기록해야 합니다.
자동 수집 중단·자동 Outbox 폐기·운영 경보 서비스는 이 모듈에서 실행하지 않습니다.

## UUID 로그는 어떻게 이어지나요?
root_uuid는 전체 흐름, uuid는 이번 실행, parent_uuid는 바로 앞 실행, sequence는 실행 안의 순서입니다.
Relay·Streams·Sink는 별도 실행 UUID를 씁니다. 집계 스냅샷은 마지막으로 집계를 바꾼 사건을 부모로 가집니다.
여러 사건의 모든 원인을 한 UUID가 나타내지는 않습니다. 사건 ID와 고객/집계 키도 함께 봐야 합니다.
Filebeat → Logstash → Elasticsearch → Kibana 경로를 유지합니다.

## 어디를 고치고 어떻게 확인하나요?
- 화면 추가: TitanEvents의 허용 목록, 템플릿 meta, AnalyticsController를 함께 확인합니다.
- 업무 사건 추가: V45가 배포된 후에는 그 파일을 수정하지 말고 다음 Flyway migration으로 확장합니다.
- 계산/시간 구간 변경: AnalyticsTopology를 바꾸고 새 pipeline 버전을 사용합니다.
- 조회 변경: ClickHouseAnalytics.report와 관리자 템플릿을 수정합니다. 자유로운 입력을 SQL에 붙이지 않습니다.
- 연결 설정: 공통 Kafka 생성자는 Map으로 TLS/SASL을 받을 수 있습니다. 기본 예제와 Titan 설정은 localhost 개발용입니다.
- 이벤트 형식: event-core JAR의 analytics-event-v1.schema.json과 AnalyticsEvent를 함께 수정합니다. 런타임 검증은 Java 생성자가 수행합니다.

## 검증 범위
실제 실행 결과는 development/performance-ha/progress.md를 따릅니다.
dev/analytics/verify.py는 전용 DB/Kafka/ClickHouse를 만들고 이 도구가 만든 컨테이너만 제거합니다.
단일 Mac·단일 Kafka 브로커 통합 확인입니다. 운영 자산·다중 호스트·처리량 한계·성능 향상은 검증 범위가 아닙니다.
Schema Registry, Debezium, Iceberg, Flink, AI/FDS 모델은 이번 실행 경로에 포함하지 않습니다.
