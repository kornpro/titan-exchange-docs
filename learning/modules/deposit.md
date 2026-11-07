# 모의 입금 관찰

## 어떤 일을 하나요? 작은 예시부터

실습용 수신 기록에 입금 한 건을 넣으면 수집자가 이를 발견합니다. 고객이 HTTP로 “입금했습니다”라고 말하는 것만으로 잔고를 늘리지 않습니다.

## 용어를 쉽게 풀면

관찰값은 외부에서 확인한 입금 정보입니다. 입금 발견과 잔고 반영은 별개 단계이며 중복 관찰이 중복 돈으로 이어지면 안 됩니다.

## 실제 처리 순서

```text
SimulatedDepositMapper → SimulatedDepositWorker → CollectSimulatedDeposit
→ 거래 엔진의 DepositProcessor → 관찰/입금 상태와 원장 반영
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [SimulatedDepositConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/deposit/SimulatedDepositConfiguration.java) | 모의 입금 수집의 활성화와 SYSTEM 주체 설정. |
| [SimulatedDepositMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/deposit/SimulatedDepositMapper.java) | 모의 수신 자료와 처리 위치 조회. |
| [SimulatedDepositWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/deposit/SimulatedDepositWorker.java) | 한 번에 한 관찰값을 엔진에 전달합니다. |

## 공통 처리와 업무별 처리

입금 금액 반영 규칙은 trading.DepositProcessor를 공유합니다. 모의 자료를 읽는 부분은 이 패키지, 실제 regtest 노드를 읽는 부분은 bitcoin입니다.

## 고장 나거나 중복 요청이 오면?

결과가 불명확하면 처리 위치를 성급히 완료로 넘기지 않고 동일 관찰을 다시 확인합니다. 고객 입력과 외부 관찰 자료를 같은 신뢰 수준으로 취급하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

실습 시나리오는 관찰 데이터와 중복 식별을 바꿉니다. 잔고 직접 UPDATE로 입금 모듈을 우회하지 않습니다. 실제 체인 연동을 추가하려면 bitcoin의 수집 흐름을 함께 읽습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [deposit-withdrawal-flow](../../business/deposit-withdrawal-flow.md)
- [bitcoin-regtest-guide](../../development/bitcoin-regtest-guide.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [SimulatedDepositConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/deposit/SimulatedDepositConfiguration.java)
- [SimulatedDepositMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/deposit/SimulatedDepositMapper.java)
- [SimulatedDepositWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/deposit/SimulatedDepositWorker.java)
