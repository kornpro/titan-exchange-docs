# 출금 실행과 지갑 경계

## 어떤 일을 하나요? 작은 예시부터

출금 승인이 끝난 뒤 지갑이 돈을 보냈지만 응답만 끊길 수 있습니다. 예약금을 즉시 돌려주면 이미 나간 돈을 고객이 다시 쓸 수 있어 위험합니다.

## 용어를 쉽게 풀면

WalletGateway는 지갑 종류를 가리는 업무 계약입니다. transferKey는 같은 출금을 다시 조회/전송할 때 유지하는 번호입니다. 담당권은 이번 시도를 맡은 작업자 표시입니다.

## 실제 처리 순서

```text
출금 신청·예약·승인은 거래 엔진 → WithdrawalWorker가 담당권 확보
→ NetworkWallet → 지갑 조회/전송 → ReportWithdrawal → 엔진의 금융 반영
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [WalletGateway](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WalletGateway.java) | 지갑의 send/lookup와 결과 계약. 같은 번호/동일 본문은 한 번만 접수해야 합니다. |
| [NetworkWallet](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/NetworkWallet.java) | 네트워크에 맞는 모의 지갑 또는 Bitcoin 지갑을 선택합니다. |
| [WithdrawalWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WithdrawalWorker.java) | DB 담당권 확정 후 외부 지갑 호출, 결과를 다시 엔진에 보고합니다. |
| [WithdrawalTransferMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WithdrawalTransferMapper.java) | 전송 대상과 진행 정보 조회. |
| [SimulatedWallet](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/SimulatedWallet.java) | 실습용 지갑 구현. |
| [WithdrawalMonitorMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WithdrawalMonitorMapper.java) | 정체된 출금 등을 조회하는 운영 관찰 SQL. |

## 공통 처리와 업무별 처리

지갑 선택/외부 실행과 금융 규칙을 분리합니다. 예약·승인 규칙은 trading.WithdrawalProcessor, 지급 결과 반영은 WithdrawalTransferProcessor에 있습니다.

## 고장 나거나 중복 요청이 오면?

RPC/HTTP 실패는 미지급 증거가 아닙니다. 담당권 만료 후 다음 작업자가 조회로 복구합니다. 지원하지 않는 네트워크를 자동으로 모의 지갑에 보내지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

새 지갑은 WalletGateway 계약과 중복 번호·조회 가능성부터 구현합니다. 네트워크별 확정 기준을 일반 성공 코드 하나로 뭉개지 않습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [deposit-withdrawal-design](../../database/deposit-withdrawal-design.md)
- [bitcoin-regtest-guide](../../development/bitcoin-regtest-guide.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [NetworkWallet.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/NetworkWallet.java)
- [SimulatedWallet.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/SimulatedWallet.java)
- [SimulatedWalletMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/SimulatedWalletMapper.java)
- [WalletGateway.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WalletGateway.java)
- [WithdrawalConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WithdrawalConfiguration.java)
- [WithdrawalMonitorMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WithdrawalMonitorMapper.java)
- [WithdrawalTransferMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WithdrawalTransferMapper.java)
- [WithdrawalWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/withdrawal/WithdrawalWorker.java)

## 이번 공통 모듈 적용 (2026-11-11)

- SimulatedWallet: JsonSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
