# 기록 재생·스냅샷·복구

## 어떤 일을 하나요? 작은 예시부터

어제 잔고 사진이 1,000이고 이후 기록이 -100, +50이면 현재 기대 잔고는 950입니다. 재생은 이렇게 사진 뒤의 기록을 순서대로 적용하여 현재 상태를 다시 확인하는 일입니다.

## 용어를 쉽게 풀면

Snapshot은 출발 사진, Journal은 그 뒤의 변경 기록, checksum은 내용 변조/손상을 확인하는 값입니다. 재생 비교와 실제 복구는 다른 작업입니다.

## 실제 처리 순서

```text
기준점 + 순서 있는 기록 → 별도 상태 재구성 → 현재 DB와 비교
명시적 복구: 권한/엔진 정지/순번 재확인 → 검증된 범위만 갱신 → 이력
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [MatchingReplayService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/MatchingReplayService.java) | 주문 한 건의 계산 입력과 결과를 다시 비교하는 선택형 진단. |
| [BalanceDecisionService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/BalanceDecisionService.java) | 잔고 판단 당시 근거를 기록/비교하는 진단. |
| [OrderReplayService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/OrderReplayService.java) | 미체결 주문 사진과 변경 기록을 재생하고 기준점 관리. |
| [FinancialStateReader](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialStateReader.java) | 잔고·주문·출금·정산·결과의 현재 상태를 읽습니다. |
| [FinancialReplayService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialReplayService.java) | 확정 원장으로 금융 조회 상태를 재구성/비교하고 제한된 복구를 수행합니다. |
| [FinancialArchiveFiles](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialArchiveFiles.java) | 파일 보관 형식과 파일 읽기/쓰기 경계. |
| [FinancialArchiveService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialArchiveService.java) | 검증된 파일 보관·기준점 교체·보관 구간 정리. |
| [ReplayHash](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/ReplayHash.java) | 재생 자료의 해시 계산 보조. |

## 공통 처리와 업무별 처리

해시·파일 형식 같은 보조와 주문/금융별 재생 규칙을 나눕니다. 원장 자체를 임의로 수정해 검사에 통과시키지 않습니다. 모든 상태를 되감는 만능 rollback 기능이 아닙니다.

## 고장 나거나 중복 요청이 오면?

순번 누락·해시 불일치·원장 합계 오류면 중단합니다. 금융 복구는 엔진이 실행 중이면 거절합니다. 파트너 정산 상태가 다르면 잔고만 맞춰 복구하지 않습니다. 파일 확정 전 DB 보관 완료로 표시하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

새 금융 상태를 추가하면 현재 상태 읽기·Journal·Snapshot 읽기·예약 검증·비교에 함께 반영합니다. 이전 파일에 새 필드가 없는 경우의 호환성도 확인합니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [stage5-completion](../../development/performance-ha/stage5-completion.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [BalanceDecisionMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/BalanceDecisionMapper.java)
- [BalanceDecisionService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/BalanceDecisionService.java)
- [FinancialArchiveFiles.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialArchiveFiles.java)
- [FinancialArchiveMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialArchiveMapper.java)
- [FinancialArchiveService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialArchiveService.java)
- [FinancialReplayMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialReplayMapper.java)
- [FinancialReplayService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialReplayService.java)
- [FinancialStateReader.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialStateReader.java)
- [MatchingReplayMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/MatchingReplayMapper.java)
- [MatchingReplayService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/MatchingReplayService.java)
- [OrderReplayMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/OrderReplayMapper.java)
- [OrderReplayService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/OrderReplayService.java)
- [ReplayHash.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/ReplayHash.java)

## Ramp 연결

금융 재생 상태에 ramps를 추가했습니다. 기존 기록에 없는 배열은 빈 목록으로 읽고 Ramp 예약금도 검증합니다. [업무와 코드 설명](ramp.md).

## 이번 공통 모듈 적용 (2026-11-11)

- BalanceDecisionService: JsonSupport를 사용합니다.
- FinancialReplayService: JsonSupport를 사용합니다.
- FinancialStateReader: JsonSupport를 사용합니다.
- MatchingReplayService: JsonSupport를 사용합니다.
- OrderReplayService: JsonSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
