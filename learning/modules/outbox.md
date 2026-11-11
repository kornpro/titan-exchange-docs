# 일반 HTTP 결과 알림

## 어떤 일을 하나요? 작은 예시부터

주문은 성공했는데 외부 수신기가 응답하지 않습니다. 주문을 되돌리는 대신 “보낼 알림”을 DB에 남기고 다시 보냅니다.

## 용어를 쉽게 풀면

Outbox는 보내지 못한 편지를 보관하는 우편함입니다. 담당권은 어느 작업자가 이번 편지를 보내는지 나타내며, UNKNOWN은 외부 성공 여부를 모른다는 뜻입니다.

## 실제 처리 순서

```text
금융 거래에서 발송 대기 저장 → OutboxWorker → OutboxStore.claim
→ DB 거래 종료 → OutboxSender HTTP → OutboxStore.finish
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [OutboxConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxConfiguration.java) | HTTP 시간 제한과 작업자 수, 대상 주소를 구성합니다. |
| [OutboxWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxWorker.java) | 작업자 수만큼만 발송하며 별도 무제한 메모리 대기열을 만들지 않습니다. |
| [OutboxStore](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxStore.java) | 확보·완료·만료 복구의 DB 경계를 관리합니다. |
| [OutboxSender](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxSender.java) | 외부 HTTP 요청과 응답 판정. |
| [OutboxMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxMapper.java) | 대기·담당권·시도 기록 SQL. |
| [DeliveryResult](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/DeliveryResult.java) | 발송 결과를 표현하는 타입. |

## 공통 처리와 업무별 처리

외부 통신과 DB 상태 관리를 나눕니다. Kafka 결과 전달, 회사별 서명 콜백, 운영 경보와 목적/계약이 다릅니다. 이름이 비슷해도 모든 채널이 이 OutboxSender를 공유하는 것은 아닙니다.

## 고장 나거나 중복 요청이 오면?

수신 성공 뒤 내부 완료 저장 전에 중단되면 다시 발송할 수 있습니다. 수신기도 같은 이벤트의 중복을 처리해야 합니다. 만료 복구는 실패로 단정하지 않고 UNKNOWN으로 기록합니다.

## 어디를 고치고 무엇을 확인하나요?

새 결과 필드는 수신 계약과 재전송 시 동일성부터 확인합니다. HTTP를 DB 트랜잭션 안으로 옮기지 않습니다. OUTBOX_ENABLED와 대상 설정이 없으면 기본 발송을 켜지 않습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [outbox-guide](../../development/outbox-guide.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [DeliveryResult.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/DeliveryResult.java)
- [OutboxConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxConfiguration.java)
- [OutboxJob.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxJob.java)
- [OutboxMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxMapper.java)
- [OutboxSender.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxSender.java)
- [OutboxStore.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxStore.java)
- [OutboxWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/outbox/OutboxWorker.java)

## 이번 공통 모듈 적용 (2026-11-11)

- DeliveryResult: DeliveryStatus를 사용합니다.
- OutboxConfiguration: RestClients를 사용합니다.
- OutboxSender: TraceHeaders를 사용합니다.
- OutboxStore: Checks, RetryDelay를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
