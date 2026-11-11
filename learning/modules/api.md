# 고객 API와 페이징

## 어떤 일을 하나요? 작은 예시부터

고객이 “100에 2개 사 주세요”라고 요청합니다. 이 모듈은 요청을 읽고 고객을 확인한 뒤 거래 담당자에게 전달합니다. 여기서 매칭하거나 잔고 SQL을 직접 실행하지 않습니다.

## 용어를 쉽게 풀면

Gateway는 업무에 들어가는 공통 입구입니다. 커서는 책갈피입니다. 전체 목록에서 100번째 페이지를 건너뛰는 대신 마지막으로 읽은 위치 다음부터 읽습니다.

## 실제 처리 순서

```text
OrderController → OrderGateway → TradingEngine → 결과 또는 처리 대기 응답
조회: Controller → QueryService/HistoryService → Mapper → 한 행 더 조회 → 다음 커서
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [OrderController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/OrderController.java) | 고객 주문·취소·결과 조회의 HTTP 입구. 인증된 고객을 사용합니다. |
| [OrderGateway](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/OrderGateway.java) | 고객과 파트너가 함께 쓰는 주문 검사·엔진 접수·결과 대기 처리. |
| [CustomerHistoryService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/CustomerHistoryService.java) | 주문·체결 검색 조건과 커서를 검사하고 다음 페이지를 만듭니다. |
| [BalanceQueryService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/BalanceQueryService.java) | 자산 코드 순으로 본인 잔고를 읽습니다. |
| [HistoryCursor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/HistoryCursor.java) | 이력 목록의 이어 읽기 위치를 표현합니다. |
| [ApiExceptionHandler](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/ApiExceptionHandler.java) | 예외를 API 응답으로 바꾸는 공통 경계. |

## 공통 처리와 업무별 처리

주문 접수는 OrderGateway를 공유합니다. 주문·체결·입출금 조회는 조건과 반환값이 달라 각 서비스/Mapper에 남깁니다. Spring Page가 자동으로 COUNT를 실행하는 구조가 아닙니다. SQL은 XML과 Mapper 애너테이션에 있습니다.

## 고장 나거나 중복 요청이 오면?

응답 대기 시간이 끝나도 주문이 취소된 것은 아닙니다. 같은 requestId로 결과를 확인합니다. 조회 범위·크기·소유자를 검사하며 다른 고객의 책갈피를 권한 우회로 사용하지 못하게 합니다.

## 어디를 고치고 무엇을 확인하나요?

새 조회 조건은 Search/Cursor와 Mapper 조건을 함께 읽습니다. 신규 금융 변경은 Controller에서 balances를 갱신하지 말고 거래 명령으로 연결합니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [order-api-guide](../../development/order-api-guide.md)
- [history-guide](../../development/history-guide.md)
- [balance-guide](../../development/balance-guide.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [ApiExceptionHandler.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/ApiExceptionHandler.java)
- [BalanceController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/BalanceController.java)
- [BalanceMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/BalanceMapper.java)
- [BalancePage.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/BalancePage.java)
- [BalanceQueryService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/BalanceQueryService.java)
- [BalanceSummary.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/BalanceSummary.java)
- [CustomerHistoryMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/CustomerHistoryMapper.java)
- [CustomerHistoryService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/CustomerHistoryService.java)
- [CustomerOrderMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/CustomerOrderMapper.java)
- [DepositController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/DepositController.java)
- [DepositQueryMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/DepositQueryMapper.java)
- [DepositQueryService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/DepositQueryService.java)
- [DepositSearch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/DepositSearch.java)
- [DepositView.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/DepositView.java)
- [HistoryCursor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/HistoryCursor.java)
- [HistoryPage.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/HistoryPage.java)
- [HistorySearch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/HistorySearch.java)
- [OrderApiException.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/OrderApiException.java)
- [OrderController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/OrderController.java)
- [OrderDetail.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/OrderDetail.java)
- [OrderGateway.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/OrderGateway.java)
- [TradeDetail.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/TradeDetail.java)
- [WithdrawalController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/WithdrawalController.java)
- [WithdrawalQueryMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/WithdrawalQueryMapper.java)
- [WithdrawalQueryService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/WithdrawalQueryService.java)
- [WithdrawalSearch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/WithdrawalSearch.java)
- [WithdrawalView.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/WithdrawalView.java)


## 출금 주소 보안 연결
[주소 보안 모듈](withdrawalsecurity.md)은 OTP로 등록하고 대기 시간이 지난 목적지만 신규 출금에 허용합니다. 고객 화면과 공개 API 모두 WithdrawalProcessor의 금융 관문을 거칩니다. 기존 요청 결과 재조회·취소는 유지합니다. 고객 보안 화면은 `/trade/security`이며 최초 OTP 등록에 최근 OIDC 인증을 요구합니다.

## 이번 공통 모듈 적용 (2026-11-11)

- ApiExceptionHandler: ApiProblems를 사용합니다.
- DepositQueryService: PageSlice를 사용합니다.
- HistorySearch: Checks를 사용합니다.
- OrderController: JsonSupport를 사용합니다.
- WithdrawalController: JsonSupport를 사용합니다.
- WithdrawalQueryService: PageSlice를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
