# 운영 장애·복구 경보

## 어떤 일을 하나요? 작은 예시부터

인증 공개키 서버나 Kafka가 고장 나면 운영자가 알아야 합니다. 주문 요청 스레드가 직접 경보 서버의 응답을 기다리면 장애가 번지므로 감지와 전송을 분리합니다.

## 용어를 쉽게 풀면

경보는 운영자에게 알려야 할 사건입니다. 사건 번호는 재전송에도 같고, 실행 UUID는 전송 시도마다 새로 생깁니다.

## 실제 처리 순서

```text
업무/인증 장애 감지 → 메모리 관찰 또는 DB 사건 기록
→ Schedule로 경보 보관/확보 → OperationalAlertDelivery HTTPS → 결과/재시도
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [JwksFailureMonitor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/JwksFailureMonitor.java) | 인증 공개키 요청 실패를 메모리에서 관찰합니다. |
| [JwksAlertSchedule](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/JwksAlertSchedule.java) | 관찰된 공개키 장애를 경보 저장으로 연결합니다. |
| [OperationalAlertMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertMapper.java) | 경보 대기·소유권·시도/결과 SQL. |
| [OperationalAlertSchedule](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertSchedule.java) | 경보 전송 작업을 실행합니다. |
| [OperationalAlertDelivery](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertDelivery.java) | DB 트랜잭션 밖에서 경보 HTTP를 보냅니다. |
| [OperationalAlertConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertConfiguration.java) | 경보 수신처와 클라이언트 구성. |

## 공통 처리와 업무별 처리

경보 전달 형식/전송은 공통입니다. Kafka 상태 변화, JWKS 실패, 지갑 점검 결과를 무엇으로 판단할지는 각 감지 모듈에 있습니다. 고객 주문 결과 알림과는 목적이 다릅니다.

## 고장 나거나 중복 요청이 오면?

경보 수신처도 고장 날 수 있어 보관/재시도가 필요합니다. 알림 실패 때문에 이미 확정된 거래를 되돌리지 않습니다. 인증 요청 스레드에서 경보 DB 저장과 외부 HTTP를 직접 하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

새 경보는 사건 식별, 중복 억제, 복구 사건의 관계부터 정합니다. 비밀값을 예외 원문에 섞어 전송하지 않습니다. 실제 운영 수신처 연결 여부는 설정으로 구분합니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [jwks-alert-guide](../../development/jwks-alert-guide.md)
- [kafka-order-results](../../development/performance-ha/kafka-order-results.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [JwksAlertSchedule.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/JwksAlertSchedule.java)
- [JwksFailureMonitor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/JwksFailureMonitor.java)
- [OperationalAlert.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlert.java)
- [OperationalAlertConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertConfiguration.java)
- [OperationalAlertDelivery.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertDelivery.java)
- [OperationalAlertMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertMapper.java)
- [OperationalAlertSchedule.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/alert/OperationalAlertSchedule.java)
