# 파트너 T+0 정산

## 어떤 일을 하나요? 작은 예시부터

회사 잔고 1,000에서 외부로 100을 보내고 수수료 1을 낸다고 합시다. 먼저 101을 예약합니다. 40만 지급되면 61을 계속 묶어 두고, 나머지를 거절하면 61을 돌려줍니다.

## 용어를 쉽게 풀면

T+0은 계약 업무일 당일 완료라는 날짜 조건입니다. 대사는 외부 지급 기록·내부 정산 상태·원장이 맞는지 비교하는 일입니다. 누적 지급액은 이번에 더할 금액이 아닙니다.

## 실제 처리 순서

```text
계약 설정 → 회사 신청 → 엔진에서 예약 → 관리자 승인
→ 작업자 담당권 → 같은 번호 조회/필요 시 제출 → 엔진에서 차액 반영 → 대사
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [SettlementController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementController.java) | 회사 신청·취소·자기 정산 조회 API. |
| [SettlementService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementService.java) | 계약 입력 검사·관리자 권한·엔진 결과 대기·커서 조회. |
| [SettlementMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementMapper.java) | 고정 계약·시도·담당권·대사·감사 SQL. |
| [SettlementWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementWorker.java) | 외부 확인을 맡고 HTTP 결과를 엔진에 보고합니다. |
| [SettlementGateway](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementGateway.java) | 외부 금융기관 조회/제출 계약. |
| [SettlementHttpGateway](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementHttpGateway.java) | RestClient·요청/응답 서명·응답 크기/계약 입구. |
| [SettlementAdminPage](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementAdminPage.java) | 계약·승인·재개·대사 관리자 화면. |
| [SettlementConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementConfiguration.java) | HTTPS 클라이언트와 1~4개 작업자 구성. |

## 공통 처리와 업무별 처리

금액 변경은 trading.SettlementProcessor, 명령은 trading.SettlementTask에 있습니다. 기존 엔진·원장·추적을 공유하고 정산의 마감·수수료·부분 지급 규칙은 따로 유지합니다. 범용 송금 유틸의 성공/실패 두 값으로 줄이지 않습니다.

## 고장 나거나 중복 요청이 오면?

응답이 끊기면 새 번호로 지급하지 않고 같은 번호를 조회합니다. 불명확/불일치는 예약금을 유지하고 REVIEW에서 사람이 확인합니다. 한 번이라도 시도한 지급은 단순 취소로 풀지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

계약 변경은 새 신청부터 적용됩니다. 지급·대사 코드 수정 시 원금/수수료/예약금과 재생 기록을 함께 봅니다. 현재 Python HTTPS 모의 금융기관 범위이며 실제 은행 연결은 아닙니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [stage9-settlement](../../development/performance-ha/stage9-settlement.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [SettlementAdminController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementAdminController.java)
- [SettlementAdminPage.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementAdminPage.java)
- [SettlementConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementConfiguration.java)
- [SettlementController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementController.java)
- [SettlementGateway.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementGateway.java)
- [SettlementHttpGateway.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementHttpGateway.java)
- [SettlementMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementMapper.java)
- [SettlementReply.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementReply.java)
- [SettlementRow.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementRow.java)
- [SettlementService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementService.java)
- [SettlementWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementWorker.java)

## 이번 공통 모듈 적용 (2026-11-11)

- SettlementConfiguration: RestClients를 사용합니다.
- SettlementHttpGateway: JsonSupport, TraceHeaders를 사용합니다.
- SettlementService: JsonSupport를 사용합니다.
- SettlementWorker: PollingWorkers를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
