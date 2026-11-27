# 거래 엔진·잔고·원장

## 어떤 일을 하나요? 작은 예시부터

매수자가 100짜리 자산 2개를 주문하면 먼저 필요한 돈을 예약합니다. 실제 체결이 생기면 매수·매도 잔고와 수수료, 거래 결과를 함께 기록합니다. 한쪽만 저장되면 안 됩니다.

## 용어를 쉽게 풀면

예약은 다른 주문에서 쓰지 못하게 잡아 둔 돈입니다. 원장은 왜 돈이 바뀌었는지 적은 기록입니다. 명령은 “주문·취소·입금 반영”처럼 엔진에 맡기는 한 가지 일입니다.

## 실제 처리 순서

```text
TradingRequest → TradingEngine의 제한된 큐 → 단일 처리 스레드
→ OrderTransactionService의 DB 거래 → 계산·원장·결과 저장 → 커밋 → 메모리 반영
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [TradingEngine](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingEngine.java) | 요청을 순서대로 실행하고 확정된 변경을 메모리 주문장에 반영합니다. |
| [OrderTransactionService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/OrderTransactionService.java) | 엔진 소유권·순번·DB 트랜잭션을 확인하고 주문·취소 등의 업무를 실행합니다. |
| [LedgerWriter](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/LedgerWriter.java) | 원장 항목과 잔고 변경을 처리하는 공통 금액 기록 담당자. |
| [TradingRequest](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingRequest.java) | 엔진이 받는 명령들의 공통 타입. |
| [OrderTicket](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/OrderTicket.java) | 접수 후 호출자가 결과를 기다리는 손잡이. |
| [DepositProcessor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/DepositProcessor.java) | 관찰한 입금을 검사하고 잔고에 반영합니다. |
| [WithdrawalProcessor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/WithdrawalProcessor.java) | 출금 신청·승인·취소 등의 예약금 규칙. |
| [WithdrawalTransferProcessor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/WithdrawalTransferProcessor.java) | 외부 출금 확인 결과를 금융 상태에 반영합니다. |
| [SettlementProcessor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/SettlementProcessor.java) | 파트너 정산의 신청·승인·담당권·지급 보고 처리. |

## 공통 처리와 업무별 처리

큐·소유권·순번·금액 기록은 공통입니다. 주문 매칭, 입금 조건, 출금 상태, 파트너 정산 정책은 업무별 Processor에 둡니다. 이 패키지의 클래스가 많다고 모든 업무를 한 유틸로 합치지 않습니다.

## 고장 나거나 중복 요청이 오면?

같은 요청 번호의 재전송은 기존 결과로 처리하며 다른 내용이면 충돌입니다. 금융 저장 실패와 확정 여부가 불명확한 상황에서는 메모리만 계속 진행하지 않습니다. 재시작 때 DB 상태와 예약금 일치를 확인합니다.

## 어디를 고치고 무엇을 확인하나요?

돈을 바꾸는 기능은 명령 → Processor → 원장 → 결과/재생 기록까지 함께 확인합니다. 큐·HA는 별도 trading-runtime 안내, 순수 계산은 matching 안내를 이어 읽습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [engine-guide](../../development/engine-guide.md)
- [settlement-guide](../../development/settlement-guide.md)
- [stage9-settlement](../../development/performance-ha/stage9-settlement.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [AdminCancelOrder.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/AdminCancelOrder.java)
- [AdminMarketChange.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/AdminMarketChange.java)
- [AdminWithdrawalDecision.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/AdminWithdrawalDecision.java)
- [ArrayCommandQueue.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/ArrayCommandQueue.java)
- [BitcoinMiningFeeWriter.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/BitcoinMiningFeeWriter.java)
- [CancelOrder.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CancelOrder.java)
- [CancelWithdrawal.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CancelWithdrawal.java)
- [ClaimWithdrawal.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/ClaimWithdrawal.java)
- [CollectBitcoinDeposit.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CollectBitcoinDeposit.java)
- [CollectSimulatedDeposit.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CollectSimulatedDeposit.java)
- [CommandQueue.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CommandQueue.java)
- [CommittedOrder.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CommittedOrder.java)
- [CreditDeposit.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CreditDeposit.java)
- [DepositMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/DepositMapper.java)
- [DepositProcessor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/DepositProcessor.java)
- [DisruptorCommandQueue.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/DisruptorCommandQueue.java)
- [EngineFailoverCoordinator.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/EngineFailoverCoordinator.java)
- [EngineLease.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/EngineLease.java)
- [EngineToken.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/EngineToken.java)
- [LedgerWriter.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/LedgerWriter.java)
- [ObserveDeposit.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/ObserveDeposit.java)
- [OrderOutcome.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/OrderOutcome.java)
- [OrderRequestException.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/OrderRequestException.java)
- [OrderTicket.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/OrderTicket.java)
- [OrderTransactionService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/OrderTransactionService.java)
- [PlaceOrder.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/PlaceOrder.java)
- [ReportWithdrawal.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/ReportWithdrawal.java)
- [RequestWithdrawal.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/RequestWithdrawal.java)
- [SettlementProcessor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/SettlementProcessor.java)
- [SettlementTask.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/SettlementTask.java)
- [TradingEngine.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingEngine.java)
- [TradingEngineHealthIndicator.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingEngineHealthIndicator.java)
- [TradingMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingMapper.java)
- [TradingMetrics.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingMetrics.java)
- [TradingRequest.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingRequest.java)
- [TradingRows.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingRows.java)
- [TradingUnavailableException.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingUnavailableException.java)
- [WithdrawalMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/WithdrawalMapper.java)
- [WithdrawalProcessor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/WithdrawalProcessor.java)
- [WithdrawalTransferProcessor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/WithdrawalTransferProcessor.java)

## 10단계 Ramp 연결

고정 견적 → 공급자 예약 → 외부 입금 확인 → 교환 → 지급/환불을 추가했습니다. 금융 변경은 엔진에서, 외부 연락은 작업자에서 처리합니다. [쉬운 설명](ramp.md).

- [RampProcessor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/RampProcessor.java)
- [RampTask.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/RampTask.java)


## 신규 접수의 심사 연결

[compliance 모듈](compliance.md)이 신원/거래 승인을 확인합니다. 주문·Ramp 견적·쓰기 키 발급은 신원 확인, 출금·정산 생성·Ramp 수락은 거래별 승인까지 확인합니다. 기존 완료 요청 재조회와 취소는 유지합니다. 이미 접수된 거래를 자동 중단하지 않습니다. 금융 판단 전에 승인 자료를 다시 검사하고 권한은 화면뿐 아니라 서비스에서도 확인합니다.


## 출금 주소 보안 연결
[주소 보안 모듈](withdrawalsecurity.md)은 OTP로 등록하고 대기 시간이 지난 목적지만 신규 출금에 허용합니다. 고객 화면과 공개 API 모두 WithdrawalProcessor의 금융 관문을 거칩니다. 기존 요청 결과 재조회·취소는 유지합니다. 고객 보안 화면은 `/trade/security`이며 최초 OTP 등록에 최근 OIDC 인증을 요구합니다.

## 이번 공통 모듈 적용 (2026-11-11)

- DepositProcessor: JsonSupport를 사용합니다.
- OrderTransactionService: JsonSupport를 사용합니다.
- RampProcessor: JsonSupport를 사용합니다.
- SettlementProcessor: JsonSupport를 사용합니다.
- WithdrawalProcessor: JsonSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.


## V46 이후 참조 정합성

LedgerWriter는 계정·자산과 명령·주체·기준 시각을 같은 트랜잭션에서 확인하고 SHARE 잠금으로 보호합니다. 없는 자산의 잔고는 ensureBalance에서 생성하지 않습니다. 외래 키를 제거해도 PK/UNIQUE/CHECK와 금융 합계 검증은 유지합니다.
