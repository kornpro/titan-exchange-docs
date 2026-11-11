# Kafka 주문 결과 전달

## 어떤 일을 하나요? 작은 예시부터

주문을 DB에 확정했는데 알림 서버가 잠시 꺼져 있습니다. 거래 결과를 발송 대기 기록에 남겨 두고 Kafka로 나중에 전달하면 후속 작업을 이어갈 수 있습니다.

## 용어를 쉽게 풀면

Producer는 보내는 쪽, Consumer는 읽는 쪽입니다. 토픽은 기록 묶음, 파티션은 그 안의 순서가 있는 줄입니다. offset은 읽은 위치입니다. Inbox는 이미 받은 이벤트 번호를 보관하는 기록입니다.

## 실제 처리 순서

```text
DB 거래 확정 + 발송 대기 저장 → KafkaOrderPublisher → Kafka
→ KafkaOrderReceiver → Inbox 중복 확인 → Redis 갱신 → offset 확정
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [KafkaOrderClients](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderClients.java) | Producer·Consumer 생성과 연결/타임아웃/트랜잭션/수동 커밋 설정. |
| [KafkaOrderPublisher](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderPublisher.java) | DB 맨 앞 발송 대기를 읽고 Kafka 트랜잭션 확정 뒤 DB 완료를 기록합니다. |
| [KafkaOrderReceiver](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderReceiver.java) | 수신 검증 → Inbox → 시세 갱신 → 처리한 위치까지만 커밋. |
| [KafkaOrderWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderWorker.java) | 발행·수신 실행과 시작·종료를 관리합니다. |
| [KafkaPublisherLease](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaPublisherLease.java) | 같은 결과 스트림을 발행할 DB 담당권. |
| [KafkaOrderInbox](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderInbox.java) | 수신 이벤트의 중복과 순번 처리. |
| [KafkaMarketRefresh](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaMarketRefresh.java) | 주문 결과로 공개 시세를 갱신하는 업무 연결. |
| [KafkaBacklog](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaBacklog.java) | 미발행 적체에 따른 신규 주문 제한. |
| [KafkaConsumerProgress](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaConsumerProgress.java) | 브로커의 소비 위치/진행 상태를 조회합니다. |
| [KafkaHealthMonitor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaHealthMonitor.java) | 전달 상태를 점검하고 장애/복구 감지로 연결합니다. |
| [KafkaIncidentService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaIncidentService.java) | 감지한 사건과 운영 경보를 기록합니다. |
| [KafkaRetentionService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaRetentionService.java) | 보존 조건을 만족한 완료 발송 기록을 정리합니다. |

## 공통 처리와 업무별 처리

현재 범용 KafkaUtils는 없습니다. KafkaOrderClients는 공통 설정 역할이지만 주문 스트림 전용입니다. 파티션 0과 키 orders를 사용합니다. JSON·추적도 현재 발행/수신 클래스에 있습니다. 다른 업무로 확장할 때 연결·직렬화·추적은 공유할 수 있지만 순서·중복·실패 정책은 업무별로 남겨야 합니다.

## 고장 나거나 중복 요청이 오면?

Kafka 성공 뒤 DB 완료 기록 전에 끊기면 같은 이벤트가 재전달될 수 있어 Inbox가 필요합니다. DB 중복 수신이어도 Redis 갱신은 재시도합니다. Kafka 장애 시 대기를 보관하되 적체 한도를 넘으면 신규 주문을 제한합니다. Kafka만으로 DB까지 정확히 한 번 처리가 자동 보장되는 것은 아닙니다.

## 어디를 고치고 무엇을 확인하나요?

새 토픽은 기존 orders 스트림에 억지로 섞지 않습니다. 파티션 키, 순서의 범위, 중복 번호, 재처리 위치를 먼저 정합니다. 현재 Kafka는 주문 접수 앞이 아니라 확정 결과 뒤에 있습니다. KAFKA_ENABLED가 실행 스위치입니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [kafka-order-results](../../development/performance-ha/kafka-order-results.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [KafkaBacklog.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaBacklog.java)
- [KafkaConsumerProgress.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaConsumerProgress.java)
- [KafkaHealthMonitor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaHealthMonitor.java)
- [KafkaIncidentMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaIncidentMapper.java)
- [KafkaIncidentService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaIncidentService.java)
- [KafkaMarketRefresh.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaMarketRefresh.java)
- [KafkaOrderClients.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderClients.java)
- [KafkaOrderEvent.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderEvent.java)
- [KafkaOrderInbox.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderInbox.java)
- [KafkaOrderMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderMapper.java)
- [KafkaOrderPublisher.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderPublisher.java)
- [KafkaOrderReceiver.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderReceiver.java)
- [KafkaOrderWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaOrderWorker.java)
- [KafkaPublisherLease.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaPublisherLease.java)
- [KafkaRetentionMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaRetentionMapper.java)
- [KafkaRetentionSchedule.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaRetentionSchedule.java)
- [KafkaRetentionService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/kafka/KafkaRetentionService.java)

## 이번 공통 모듈 적용 (2026-11-11)

- KafkaOrderClients: KafkaTransport를 사용합니다.
- KafkaOrderInbox: JsonSupport를 사용합니다.
- KafkaOrderPublisher: JsonSupport, KafkaTransport를 사용합니다.
- KafkaOrderReceiver: JsonSupport, KafkaTransport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
