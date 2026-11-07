# 순수 Java 매칭 계산

## 어떤 일을 하나요? 작은 예시부터

먼저 들어온 매도 주문이 100에 2개 있고, 새 매수 주문이 100에 1개 들어오면 1개를 체결할 수 있습니다. 이 모듈은 그 계산 결과를 만듭니다.

## 용어를 쉽게 풀면

오더북은 아직 체결되지 않은 주문 목록입니다. 가격·접수 우선은 좋은 가격부터, 같은 가격이면 먼저 접수된 주문부터 처리한다는 뜻입니다. 체결 계획은 저장 전 계산 결과입니다.

## 실제 처리 순서

```text
LimitOrder + OrderBookView → MatchingEngine.plan → MatchPlan
거래 모듈이 계획을 저장하고 확정된 주문장 변경을 적용
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [MatchingEngine](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/MatchingEngine.java) | 지정가 GTC 주문의 체결 계획을 계산합니다. Spring·DB·Kafka 호출은 없습니다. |
| [IndexedOrderBook](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/IndexedOrderBook.java) | 가격/주문을 찾아 남은 주문을 관리하는 메모리 주문장. |
| [OrderBookView](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/OrderBookView.java) | 계산기가 주문장을 읽는 경계. |
| [LimitOrder](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/LimitOrder.java) | 가격·수량·방향·접수 순번 등 계산 입력. |
| [MatchPlan](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/MatchPlan.java) | 체결과 잔여 처리 계획. |
| [MarketRules](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/MarketRules.java) | 호가·수량 단위와 수수료 등 시장 규칙. |
| [DecimalValues](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/DecimalValues.java) | 금액·수량의 단위를 확인하는 계산 보조. |

## 공통 처리와 업무별 처리

금액 단위 검사는 보조 코드로 모으고 체결 규칙은 MatchingEngine에 남깁니다. Kafka는 주문장 계산기가 아니며 이 계산 코드에 의존하지 않습니다.

## 고장 나거나 중복 요청이 오면?

자기 체결 방지 시 앞서 다른 상대와 체결한 부분은 유지하고 신규 주문의 남은 부분을 취소합니다. 계산 예외를 성공 거래로 저장하지 않습니다. 계산 결과만 보고 고객에게 지급 완료라고 하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

체결 방식 변경은 가격·접수 우선, 부분 체결, 자기 체결, 수수료의 작은 숫자 예시를 먼저 정하고 단위 검증으로 확인합니다. 저장·외부 통신은 이 패키지에 넣지 않습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [matching-guide](../../development/matching-guide.md)
- [02-matching](../../learning/handbook/02-matching.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [DecimalValues.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/DecimalValues.java)
- [IndexedOrderBook.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/IndexedOrderBook.java)
- [LimitOrder.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/LimitOrder.java)
- [MarketRules.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/MarketRules.java)
- [MatchPlan.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/MatchPlan.java)
- [MatchingEngine.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/MatchingEngine.java)
- [OrderBookSnapshot.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/OrderBookSnapshot.java)
- [OrderBookView.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/OrderBookView.java)
- [OrderReservation.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/OrderReservation.java)
- [OrderStatus.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/OrderStatus.java)
- [Side.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/matching/Side.java)
