# 주문·잔고·입출금 대사

## 어떤 일을 하나요? 작은 예시부터

화면 잔고가 900인데 원장을 처음부터 더하면 899라면 누군가 확인해야 합니다. 이 모듈은 차이를 찾고 기록합니다. 발견 즉시 임의로 1을 넣어 맞추지 않습니다.

## 용어를 쉽게 풀면

대사는 두 근거를 비교하는 일입니다. 배치는 여러 대상을 조금씩 순회하는 작업입니다. 조치 메모는 발견한 문제에 대해 사람이 확인한 내용을 남기는 기록입니다.

## 실제 처리 순서

```text
관리자 또는 Schedule → CheckService → 같은 DB 시점의 자료 조회 → 비교 결과
BatchService → 대상 조금씩 진행 → 불일치/실행 이력 → 관리자 조치 메모
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [OrderCheckService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/OrderCheckService.java) | 주문 당시 규칙으로 체결·수수료·예약 근거를 비교합니다. |
| [BalanceCheckService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceCheckService.java) | 계정/자산의 잔고와 원장 근거를 확인합니다. |
| [TransferCheckService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferCheckService.java) | 입금/출금의 금액·예약·원장 상태를 비교합니다. |
| [BalanceBatchService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceBatchService.java) | 계정·자산을 하나씩 점검하며 진행을 저장합니다. |
| [TransferBatchService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferBatchService.java) | 입출금 점검의 순회 작업. |
| [BalanceRunService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceRunService.java) | 잔고 점검 실행 이력 조회. |
| [BalanceIssueNoteService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceIssueNoteService.java) | 잔고 불일치의 확인·조치 메모. |
| [TransferResultNoteService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferResultNoteService.java) | 입출금 점검 결과에 대한 조치 메모. |

## 공통 처리와 업무별 처리

같은 시점을 읽는 패턴과 페이지 순회는 공유 개념입니다. 주문 수수료 계산, 잔고 합계, 입출금 상태는 서로 달라 업무별 검사기를 둡니다. 파트너 T+0 대사는 settlement에도 있습니다.

## 고장 나거나 중복 요청이 오면?

잔고 행이 없는 것과 금액이 0인 정상 잔고를 구분합니다. 점검 자체의 실패를 일치로 표시하지 않습니다. 오래 걸리는 전체 대상을 한 번에 메모리에 쌓지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

새 금융 업무를 추가하면 예약금 합계와 원장 비교에 그 업무가 포함되는지 봅니다. 차이 발견과 복구 실행은 별개입니다. 실제 수정은 근거와 권한이 있는 replay/업무 절차를 따릅니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [reconciliation-guide](../../development/reconciliation-guide.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [BalanceBatch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceBatch.java)
- [BalanceBatchMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceBatchMapper.java)
- [BalanceBatchSchedule.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceBatchSchedule.java)
- [BalanceBatchService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceBatchService.java)
- [BalanceCheck.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceCheck.java)
- [BalanceCheckMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceCheckMapper.java)
- [BalanceCheckService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceCheckService.java)
- [BalanceIssue.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceIssue.java)
- [BalanceIssueNote.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceIssueNote.java)
- [BalanceIssueNoteMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceIssueNoteMapper.java)
- [BalanceIssueNoteService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceIssueNoteService.java)
- [BalanceOverview.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceOverview.java)
- [BalanceOverviewMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceOverviewMapper.java)
- [BalanceOverviewService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceOverviewService.java)
- [BalanceRun.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceRun.java)
- [BalanceRunMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceRunMapper.java)
- [BalanceRunSearch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceRunSearch.java)
- [BalanceRunService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/BalanceRunService.java)
- [OrderCheck.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/OrderCheck.java)
- [OrderCheckMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/OrderCheckMapper.java)
- [OrderCheckService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/OrderCheckService.java)
- [TransferBatch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferBatch.java)
- [TransferBatchMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferBatchMapper.java)
- [TransferBatchResult.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferBatchResult.java)
- [TransferBatchSchedule.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferBatchSchedule.java)
- [TransferBatchSearch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferBatchSearch.java)
- [TransferBatchService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferBatchService.java)
- [TransferCheck.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferCheck.java)
- [TransferCheckMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferCheckMapper.java)
- [TransferCheckService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferCheckService.java)
- [TransferResultNote.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferResultNote.java)
- [TransferResultNoteMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferResultNoteMapper.java)
- [TransferResultNoteService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/reconciliation/TransferResultNoteService.java)

## 이번 공통 모듈 적용 (2026-11-11)

- TransferBatchResult: JsonSupport를 사용합니다.
- TransferBatchService: JsonSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
