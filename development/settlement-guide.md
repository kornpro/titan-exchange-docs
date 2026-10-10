# 주문 계산을 잔고와 DB에 연결하기

## 이번 단계의 범위

내부 서비스 OrderTransactionService.place를 추가했습니다. 지정가 주문을 검증하고, 체결을 계산하고, 잔고와 원장을 같은 PostgreSQL 트랜잭션으로 확정합니다. 현재 JWT 고객 API는 인증 주체를 확인하여 거래 큐로 전달합니다. 고객이 본문으로 실행 주체를 임의 지정할 수 없습니다. [인증과 취소 흐름](order-api-guide.md).

코드는 `src/main/java/com/titanexchange/trading`과 `src/main/resources/mappers/TradingMapper.xml`에 있습니다. 조회·저장 SQL과 컬럼 매핑은 XML에 명시합니다. ORM의 자동 저장 동작은 없습니다.

## 읽는 순서

| 파일 | 역할 |
|---|---|
| PlaceOrder | 인증 주체, 중복 방지 키, 시장, 매수/매도, 가격·수량 |
| OrderTransactionService | 검증부터 저장까지 순서대로 실행 |
| LedgerWriter | 자산별 원장 증감 합계가 0인지 확인하고 잔고와 원장 기록 |
| TradingMapper / TradingMapper.xml | 실제 SELECT, INSERT, UPDATE |
| TradingRows | SQL에서 읽은 행과 명령 정보 |
| OrderOutcome | 재요청에 그대로 돌려줄 처리 당시 결과 |

먼저 OrderTransactionService.execute의 번호 주석 1~7을 읽으면 됩니다. LedgerWriter는 금액 이동을 감추는 이벤트 처리기가 아니라 서비스가 그 자리에서 호출하는 작은 기록 도우미입니다.

## 하나의 DB 트랜잭션

1. engine_state의 한 행을 잠가 명령 처리 순서를 정합니다.
2. 활성 고객 인증 주체를 확인하고 actor_id + request_id로 기존 결과를 찾습니다.
3. 계정 상태, 시장 상태, 가격·수량 단위, 주문 한도, 사용 가능 잔고를 검사합니다.
4. 엔진 모드에서는 메모리 주문장으로 계산하고 체결 대상 DB 주문만 500개씩 나누어 조회·잠금·대조합니다. DB 단독 참고 경로는 전체 활성 주문을 읽어 계산합니다.
5. 명령과 신규 주문을 저장하고 대금 또는 판매 자산을 예약합니다.
6. 체결별로 자산과 수수료를 이동하고 초과 예약금을 돌려줍니다.
7. 주문 상태, 응답 스냅샷, 업무 이벤트, Outbox와 엔진 순번을 저장합니다.

TransactionTemplate을 사용하며 REQUIRES_NEW로 독립된 트랜잭션을 만듭니다. 서비스가 정상 반환하기 전에 실제 커밋이 끝납니다. 트랜잭션 제한은 15초이며 SQL 기본 제한은 5초입니다. 외부 HTTP 호출을 이 안에서 실행하지 않습니다.

## 예약은 돈을 쓰는 것이 아닙니다

매수는 지정가 × 수량과 수수료 상한을 결제 자산에서 예약합니다. 매도는 판매할 기준 자산 수량을 예약합니다. 예약 시 같은 계정에서 AVAILABLE을 줄이고 RESERVED를 늘리므로 자산 총량은 같습니다.

매수의 수수료 상한은 지정가 대금 전체에 대해 내린 수수료입니다. 실제 수수료는 각 체결에서 내리므로 여러 체결로 나뉘면 상한보다 작아질 수 있습니다. 체결 후 남은 주문에 필요한 예약을 다시 계산하고 초과분을 해제합니다.

## 예제: 1 BTC를 100에 매수, 0.4 BTC를 90에 체결

매수자 시작 잔고는 1,000 USDT, 수수료는 0입니다.

| 순서 | 사용 가능 USDT | 예약 USDT | 설명 |
|---|---:|---:|---|
| 시작 | 1,000 | 0 | 주문 전 |
| 1 BTC @100 예약 | 900 | 100 | 100을 예약 |
| 0.4 BTC @90 체결 | 900 | 64 | 실제 대금 36 지급 |
| 남은 0.6 BTC 예약 조정 | 904 | 60 | 초과 4 반환 |

매수자 BTC는 0.4 증가하고 매도자의 예약 BTC는 0.4 감소합니다. 매도자의 사용 가능 USDT는 36 증가합니다. 신규 주문은 PARTIALLY_FILLED, 기존 매도는 FILLED입니다.

## 체결 원장

체결 1건의 기준 자산과 결제 자산을 각각 합치면 0이어야 합니다.

- 기준 자산: 매도자 RESERVED에서 수량 차감, 매수자 AVAILABLE에 같은 수량 추가.
- 결제 자산: 매수자 RESERVED에서 대금 + 매수 수수료 차감.
- 결제 자산: 매도자 AVAILABLE에 대금 − 매도 수수료 추가.
- 결제 자산: FEE 계정 AVAILABLE에 양쪽 수수료 추가.

LedgerWriter가 자산별 합계 0과 저장 가능한 소수 자릿수를 검사합니다. 잔고 변경 SQL은 사용 가능·예약 잔고가 음수가 되면 갱신하지 않습니다. 갱신 실패는 예외로 전파되어 전체 거래가 롤백됩니다. 금액이 0인 원장 항목은 기록하지 않습니다.

ledger_transactions는 예약, 체결 정산, 초과 예약 해제, 자기 체결 방지에 따른 해제를 구분합니다. ledger_entries는 각 계정·자산·잔고 구분의 실제 증감을 저장합니다. DB 제약만으로 자산별 원장 합계를 보장하는 구조는 아니므로 이 서비스 경로와 별도 대사가 필요합니다.

## 중복 요청과 거절

같은 인증 주체와 requestId에 같은 내용이면 command_results의 원래 결과를 반환합니다. 체결 후 주문 상태가 바뀌어도 원래 접수 응답을 다시 돌려줍니다. 숫자 100과 100.00은 같은 요청 내용으로 정규화합니다. 같은 키에 다른 가격·수량·시장·방향이면 IDEMPOTENCY_KEY_CONFLICT를 발생시킵니다.

잔고 부족, 시장 정지, 계정 거래 차단, 유효하지 않은 주문은 REJECTED 명령과 결과로 저장합니다. 잔고를 나중에 늘려도 같은 키의 거절 결과를 성공으로 바꾸지 않습니다. 새 의도라면 새 requestId를 사용해야 합니다. 잘못된 인증 주체와 요청 형식은 확정 명령을 만들기 전에 거절합니다.

현재 내부 결과 코드는 ORDER_ACCEPTED, INSUFFICIENT_BALANCE, INVALID_ORDER, MARKET_NOT_FOUND, MARKET_PAUSED, ACCOUNT_TRADING_BLOCKED입니다. 현재 HTTP 매핑과 취소 결과 코드는 [고객 API](../api/customer-api.md)를 참고합니다.

## 실패와 로그

원장 기록 이후 마지막 Outbox 저장에서 실패해도 명령·주문·체결·잔고·원장·엔진 순번까지 롤백됩니다. 테스트에서 실제 PostgreSQL 오류를 발생시켜 확인합니다.

연결 장애로 커밋 결과가 불명확한 경우에는 성공이나 롤백을 임의로 단정하지 않습니다. 같은 요청 키와 내용으로 DB의 확정 결과를 다시 확인해야 합니다. 엔진 모드는 커밋이 확인된 뒤에만 메모리를 변경합니다. 커밋 여부가 불명확하거나 메모리 적용에 실패하면 엔진을 중지하고 DB에서 복구합니다.

각 place 실행은 별도 UUID를 가지며 부모 root_uuid를 유지합니다. transaction.id와 command.sequence를 로그에 추가합니다. TRADE_STAGED는 트랜잭션 안의 임시 저장 단계입니다. 이 로그만 보고 확정 체결로 판단하면 안 됩니다. ORDER_RESULT_AVAILABLE은 커밋 후 또는 이미 확정된 결과를 읽은 뒤 기록합니다.

## 실행 전 준비

FEE 계정을 미리 만들고 `titan.trading.fee-account-id`를 설정해야 합니다. 환경 변수로는 `TITAN_TRADING_FEE_ACCOUNT_ID`를 사용할 수 있습니다. 임의 기본 계정을 자동 생성하지 않습니다. 실제 인증 공급자가 없다면 통합 테스트로 실행·확인합니다.

이력 테이블의 해당 월 파티션도 사전에 필요합니다. 기존 db/operations/create_partitions.sql을 사용합니다. 누락된 파티션을 거래 트랜잭션에서 자동 생성하지 않습니다. 테스트는 전용 titan_test DB에만 기본 파티션을 만듭니다.

테스트 초기 잔고는 테스트 fixture가 직접 준비합니다. 운영용 자산 발행이나 TEST_FUNDING 업무 구현이 아닙니다. 실제 운영에서는 초기 잔고도 승인된 원장 경로로 만들어야 합니다.

## 현재 구조의 한계와 다음 단계

현재 TradingEngine.submit이 내부 접수 경로입니다. 제한된 큐와 단일 스레드에서 메모리 인덱스를 읽고 DB 커밋 후 변경분만 적용합니다. 전용 연결의 advisory lock, owner UUID와 epoch, DB 순번 대조로 엔진 소유권을 확인합니다. [구현과 복구 순서](engine-guide.md).

OrderTransactionService.place는 DB 단독 참고·검증 경로로 남겼습니다. 엔진 소유자가 있으면 거절하므로 활성 엔진을 우회하지 않습니다. 직접 SQL 변경까지 막는 권한 정책은 배포 전에 별도로 적용해야 합니다. 모든 자산 변경 경로는 같은 직렬화·원장 규칙을 따라야 합니다.

Outbox의 ORDER_RESULT는 내부 논리 목적지 이름이며 실제 URL이 아닙니다. 현재 별도 Outbox 작업자가 저장된 작업과 본문으로 외부 발송·재시도를 수행합니다. 기본값은 비활성이며 [수신 계약과 설정](outbox-guide.md)이 필요합니다. 수집기·Kibana도 아직 연결 전입니다. 관리자 변경, 정기 대사, 백업·복구와 성능 검증 역시 후속 작업입니다.

실행: TEST_DB_URL/USER/PASSWORD를 전용 DB로 지정하고 `./gradlew databaseTest --tests '*OrderTransactionDatabaseTest'`.

검증 결과: 신규 정산 DB 테스트 12개를 포함해 전체 47개가 PostgreSQL 18.1 CI에서 통과했습니다. [검증 기록](https://github.com/kornpro/titan-exchange/actions/runs/37769996200).
