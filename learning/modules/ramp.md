# 돈과 코인을 바꾸는 Ramp

## 어떤 일을 하나요? 작은 예시부터

돈 1,001을 받고 코인 10을 지급합니다. 가격 100, 수수료 1인 고정 견적입니다. 반대로 코인 10을 받으면 돈 999를 지급합니다. 공급자는 먼저 지급할 자산을 준비합니다.

## 용어를 쉽게 풀면

견적은 금액과 유효시간이 적힌 약속입니다. FUNDING은 입금 확인, PAYOUT은 교환 후 지급, REFUND는 교환 전 받은 자산 반환입니다. 대사는 외부 기록·내부 상태·원장을 맞춰 보는 일입니다.

## 실제 처리 순서

```text
RampController → RampService → RampTask → TradingEngine → RampProcessor
견적 → 수락/공급자 예약 → 입금 확인 → 교환/수수료 → 외부 지급 → 대사
외부 연락: RampWorker → RampHttpGateway → 결과를 엔진에 보고
```

## 주요 클래스는 무엇을 맡나요?

| 클래스 | 역할 |
|---|---|
| [RampAdminController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampAdminController.java) | 관리자 계약·재개·환불·대사 요청과 결과 조회 JSON 창구입니다. |
| [RampAdminPage](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampAdminPage.java) | 사람이 읽는 관리자 폼·목록·결과 화면을 만듭니다. |
| [RampConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampConfiguration.java) | 조건부 실행·HTTP 제한·가상 스레드 수를 구성합니다. |
| [RampController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampController.java) | 회사 견적·수락·취소·조회 요청을 받고 서비스에 넘깁니다. |
| [RampGateway](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampGateway.java) | 외부 조회와 제출의 업무 계약입니다. |
| [RampHttpGateway](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampHttpGateway.java) | HTTPS·HMAC·RestClient·응답 제한을 처리하며 잔고는 바꾸지 않습니다. |
| [RampMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampMapper.java) | 계약·상태·담당권·시도·대사·감사 SQL을 명시합니다. |
| [RampReply](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampReply.java) | 외부 기관의 단계·누적 금액·확정 증빙을 담습니다. |
| [RampRow](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampRow.java) | DB에서 읽은 고정 계약과 현재 금액·상태를 전달합니다. |
| [RampService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampService.java) | 권한·계약 입력·기간·커서를 검사하고 엔진 결과를 기다립니다. |
| [RampState](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampState.java) | 한 금융 트랜잭션에서 변경할 상태만 모읍니다. |
| [RampWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampWorker.java) | 담당권을 얻어 먼저 조회하고, 필요할 때 제출한 결과를 엔진에 보고합니다. |

## 공통 처리와 업무별 처리

공통 엔진 순서·멱등 명령·LedgerWriter·MDC를 사용합니다. RampProcessor가 견적 만료·교환·환불 규칙을 결정합니다. 기존 주문 매칭이나 Bitcoin RPC를 몰래 호출하지 않습니다. 외부 HTTP 대기와 금융 DB 트랜잭션은 분리합니다.

## 고장 나거나 중복 요청이 오면?

같은 Ramp UUID와 단계로 먼저 조회합니다. 누적 지급 4를 두 번 받아도 4만 반영합니다. 부분 입금은 교환 전 환불합니다. 교환 후 지급이 거절되면 남은 교환 자산을 고객 잔고로 돌려주며 이미 발생한 교환과 수수료를 취소하지 않습니다. 불명확한 환불은 예약금을 유지하고 REVIEW에 둡니다. 오래된 담당권의 보고는 거절합니다.

## 어디를 고치고 무엇을 확인하나요?

금액 규칙은 trading.RampProcessor, 요청 값은 RampTask, 외부 계약은 RampHttpGateway, 조회는 RampMapper/XML입니다. 정책 수정은 새 견적부터 적용됩니다. 원장·예약금·재생 기록을 함께 확인하세요. 기본 API와 작업자는 꺼져 있으며 공급자 잔고와 SYSTEM 계정을 준비해야 합니다.

## 자세한 설명과 검증 범위

[숫자로 읽는 전체 업무·실습·장애 안내](../../development/performance-ha/stage10-ramp.md). DB 및 실제 HTTPS 모의 기관 검증 범위입니다. 실제 은행·운영 블록체인 및 기존 regtest 지갑과 직접 연결한 Ramp는 아닙니다.

## 관련 파일 전체 찾기

- [RampAdminController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampAdminController.java)
- [RampAdminPage.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampAdminPage.java)
- [RampConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampConfiguration.java)
- [RampController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampController.java)
- [RampGateway.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampGateway.java)
- [RampHttpGateway.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampHttpGateway.java)
- [RampMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampMapper.java)
- [RampReply.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampReply.java)
- [RampRow.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampRow.java)
- [RampService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampService.java)
- [RampState.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampState.java)
- [RampWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/ramp/RampWorker.java)

## 이번 공통 모듈 적용 (2026-11-11)

- RampConfiguration: RestClients를 사용합니다.
- RampHttpGateway: JsonSupport, TraceHeaders를 사용합니다.
- RampService: JsonSupport를 사용합니다.
- RampWorker: PollingWorkers를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
