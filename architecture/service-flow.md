# 서비스 흐름과 데이터베이스

고객이 버튼을 누르면 서버가 내용을 확인하고, 계산하고, 돈 기록을 저장합니다. 아래 표는 그때 어떤 기록장을 읽고 쓰는지 보여 줍니다. 테이블 이름을 외우기 전에 [쉬운 전체 흐름](../learning/start-here.txt)을 먼저 읽으세요.


## 단계별 테이블

| 단계 | 조회 | 저장 |
|---|---|---|
| 인증·계정 | principals, accounts | 해당 없음 |
| 중복 확인 | commands, command_results | 새 명령은 확정 시 저장 |
| 규칙·잔고 | markets, market_rules, assets, balances | 해당 없음 |
| 계산 | 메모리 주문장 | 변경 계획 객체만 생성 |
| 확정 | engine_state 소유권·세대 확인 | commands, orders, trades, account_trades |
| 정산 | 관련 balances | balances, ledger_transactions, ledger_entries |
| 결과·후속 | 해당 없음 | command_results, transaction_events, outbox, outbox_payloads |
| 메모리 반영 | 커밋된 변경 계획 | 주문장 변경 |
| 외부 발송 | outbox, outbox_payloads | outbox_attempts 및 작업 상태 |

확정·정산·결과·엔진 순번과 관리자 성공 감사 기록은 같은 DB 트랜잭션입니다. 전체 HTTP 요청이나 외부 발송까지 하나의 트랜잭션으로 묶지 않습니다.

## 0.4 BTC 부분 체결 예시

수수료 0, A는 1,000 USDT 보유, 1 BTC @100 매수, 기존 B는 0.4 BTC @90 매도라고 가정합니다. A는 100을 예약하고 36을 지급합니다. 남은 주문 0.6 BTC에 60을 예약하고 초과 4는 해제합니다. 결과는 사용 가능 USDT 904, 예약 60, BTC 0.4입니다.

orders에는 A PARTIALLY_FILLED와 B FILLED가 저장됩니다. trades는 한 건, account_trades는 양쪽 검색 연결 두 건입니다. 원장은 예약, 체결 정산, 초과 예약 해제를 항목별 기록합니다. A가 남은 주문을 취소하면 기존 체결은 유지하고 60만 해제하여 사용 가능 USDT가 964가 됩니다.

## 거절과 재요청

잔고 부족 등 업무 거절은 commands와 command_results에 결과를 보존합니다. 인증/형식 실패·대기열 초과는 확정 거래로 기록하지 않습니다. 동일 키·다른 내용은 거절하며 동일 내용이면 기존 결과를 반환합니다. 응답 유실 시 신규 키로 다시 주문하지 않습니다.

## 복구

커밋 여부가 불명확하면 후속 거래를 중지합니다. 커밋 후 메모리 반영 전 장애는 DB의 활성 주문으로 복구합니다. 커밋 후 응답 전 장애는 확정 결과를 재반환합니다. 알림 실패는 거래를 되돌리지 않으며 Outbox로 추적합니다.

## 조회와 운영

주문 목록은 orders, 사용자 체결은 account_trades에서 페이지를 자른 뒤 trades 조인, 원장은 ledger_entries, 대시보드는 market_daily_stats를 사용합니다. 관리자 변경은 같은 명령 처리 경로를 사용하고 성공 감사로그를 함께 저장합니다.

## 계산 단계 구현 상태

MatchingEngine.plan이 지정가 체결 계획을 반환합니다. 계산기 자체는 기존 주문을 바꾸지 않습니다. 내부 OrderTransactionService가 잔고 확인과 명령·주문·체결·원장·결과·Outbox의 DB 확정을 연결합니다. [계산 코드와 예제](../development/matching-guide.md)를 참고합니다.

## 구현 연결

현재 내부 흐름은 TradingEngine.submit → 큐 → OrderTransactionService.placeOnEngine → DB 커밋 → IndexedOrderBook.apply → OrderTicket 결과입니다. JWT 인증 API가 이 큐에 PlaceOrder 또는 CancelOrder를 전달합니다. 취소는 cancelOnEngine → DB 커밋 → IndexedOrderBook.cancel 순서입니다. 자세한 실행과 복구는 [엔진 안내](../development/engine-guide.md)를 참고합니다.
