# Bitcoin regtest 주소·입출금·지갑 점검

## 어떤 일을 하나요? 작은 예시부터

고객에게 로컬 Bitcoin 입금 주소를 발급하고, 그 주소에 도착한 거래를 찾아 확인 횟수를 충족하면 잔고에 반영합니다. 출금은 서명본을 보관한 뒤 전파합니다.

## 용어를 쉽게 풀면

regtest는 개발자가 블록을 만들 수 있는 로컬 시험 체인입니다. RPC는 노드에 일을 요청하는 통신입니다. 서명본은 전파할 거래 데이터, txid는 거래 식별자입니다.

## 실제 처리 순서

```text
주소: 고객 → BitcoinAddressService → 노드 label/주소 → DB 연결
입금: BitcoinDepositWorker → 노드 관찰 → 거래 엔진
출금: WithdrawalWorker → BitcoinWallet → 서명 보관 → 조회/전파 → 확정 확인
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [BitcoinRpc](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinRpc.java) | 노드 RPC 요청과 응답을 다루는 통신 경계. |
| [BitcoinAddressService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinAddressService.java) | 고객 계정과 입금 주소 연결. 재시도 시 같은 지갑 label을 확인합니다. |
| [BitcoinDepositWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinDepositWorker.java) | 블록/미확정 입금을 확인하고 엔진에 반영을 요청합니다. |
| [BitcoinWallet](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWallet.java) | 서명본 저장 → 커밋 → 조회/전파 순서를 지킵니다. |
| [BitcoinWithdrawalMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWithdrawalMapper.java) | 서명본과 출금 관련 DB 기록. |
| [BitcoinWalletCheckService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletCheckService.java) | 노드와 내부 기록을 비교하며 변동/시차가 있으면 판정을 보류합니다. |
| [BitcoinWalletOpeningService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletOpeningService.java) | 처음부터 지갑에 있던 돈의 비교 기준과 근거를 저장합니다. |
| [BitcoinWalletCheckSchedule](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletCheckSchedule.java) | 지갑 점검을 정기 실행합니다. |

## 공통 처리와 업무별 처리

BitcoinRpc는 통신 공통부입니다. 주소 발급·입금 수집·출금·대사는 서로 다른 업무로 나뉩니다. 예외적으로 주소 발급은 계정 잠금을 잡고 RPC를 수행하는 짧은 경로가 있습니다. 모든 RPC가 DB 잠금 밖이라고 일반화하지 않습니다.

## 고장 나거나 중복 요청이 오면?

서명 후 중단되면 저장한 같은 서명본으로 이어갑니다. 입금 수집은 처리 위치와 network/txid/vout 식별을 사용합니다. 지갑 기준 금액이 없거나 비교 중 값이 바뀌면 정상 일치로 꾸미지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

시작 자금 기준 설정은 고객 잔고를 늘리는 기능이 아닙니다. 네트워크·개인키·노드 설정을 실제 자산으로 바꾸는 것은 별도 운영 작업입니다. 현재 문서와 구현 완료 범위는 regtest입니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [bitcoin-regtest-guide](../../development/bitcoin-regtest-guide.md)
- [bitcoin-opening-guide](../../development/bitcoin-opening-guide.md)
- [03-blockchain-wallet](../../learning/handbook/03-blockchain-wallet.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [BitcoinAddressMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinAddressMapper.java)
- [BitcoinAddressService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinAddressService.java)
- [BitcoinConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinConfiguration.java)
- [BitcoinDepositConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinDepositConfiguration.java)
- [BitcoinDepositMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinDepositMapper.java)
- [BitcoinDepositWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinDepositWorker.java)
- [BitcoinRpc.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinRpc.java)
- [BitcoinWallet.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWallet.java)
- [BitcoinWalletCheck.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletCheck.java)
- [BitcoinWalletCheckMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletCheckMapper.java)
- [BitcoinWalletCheckSchedule.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletCheckSchedule.java)
- [BitcoinWalletCheckService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletCheckService.java)
- [BitcoinWalletHistoryMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletHistoryMapper.java)
- [BitcoinWalletOpening.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletOpening.java)
- [BitcoinWalletOpeningMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletOpeningMapper.java)
- [BitcoinWalletOpeningService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletOpeningService.java)
- [BitcoinWalletScheduleConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWalletScheduleConfiguration.java)
- [BitcoinWithdrawalMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/bitcoin/BitcoinWithdrawalMapper.java)

## 이번 공통 모듈 적용 (2026-11-11)

- BitcoinRpc: JsonSupport를 사용합니다.
- BitcoinWallet: JsonSupport를 사용합니다.
- BitcoinWalletCheckSchedule: JsonSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
