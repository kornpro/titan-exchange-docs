# Bitcoin regtest 출금: 서명 보관부터 전파와 정산까지

기존 출금 신청·승인·예약·정산에 실제 Bitcoin Core 지갑을 연결했습니다. RBTC는 BITCOIN_REGTEST 전용이며 나머지 자산은 기존 SIM 방식입니다. 메인넷 출금이나 운영 지갑 보안 구성이 완료된 것은 아닙니다.

## 사용 흐름

1. `/trade/bitcoin`에서 발급한 주소에 regtest 코인을 입금합니다. 입금 수집 작업자가 3블록 확인 뒤 RBTC 잔고에 반영합니다.
2. `/trade/transfers`에서 자산 `RBTC`, 수령인의 `bcrt1...` 주소, 수량을 입력합니다. 메모는 비워 둡니다.
3. 신청 시 수량과 고객 수수료를 예약하고 관리자가 기존 출금 화면에서 승인합니다.
4. 출금 작업자가 지갑에 거래 생성·자금 선택·서명을 요청합니다. 개인키는 노드 지갑에 남습니다.
5. 서명된 거래 전문과 거래 ID, 채굴 수수료를 DB에 커밋합니다. 여기까지는 전파하지 않습니다.
6. 저장된 거래를 전파하고 `BROADCAST`로 기록합니다. 응답을 잃으면 `UNKNOWN`으로 예약금을 유지합니다.
7. 다음 조회에서 동일 거래 ID와 저장된 서명본으로 복구합니다. 신청 당시 규칙의 확인 횟수(로컬 기본 3)에 도달하면 기존 원장 정산을 수행합니다.

## 실행 설정

먼저 `python3 dev/bitcoin_regtest.py start`로 로컬 노드를 준비합니다. 기존 앱은 정상 종료한 뒤 아래 환경변수와 함께 `./dev/start.sh`를 실행합니다. Java 25가 필요합니다.

```sh
export BITCOIN_REGTEST_ENABLED=true
export BITCOIN_DEPOSIT_COLLECTOR_ENABLED=true
export BITCOIN_WITHDRAWAL_ENABLED=true
export BITCOIN_RPC_COOKIE_FILE="$PWD/dev/runtime/bitcoin-regtest/regtest/.cookie"
./dev/start.sh
```

출금 기능 기본값은 꺼짐입니다. `dev/start.sh`는 초기 스키마 준비 중 작업자를 끄고, SYSTEM 주체·청산 계정·규칙을 준비한 뒤 활성화합니다. 실제 출금 처리에는 거래 엔진과 활성 수수료 계정도 필요합니다. SIM 작업자를 함께 사용하려면 기존 `WITHDRAWAL_SIMULATOR_ENABLED=true`를 유지합니다.

서버 출금 작업자를 끈 상태에서도 RBTC 신청·승인 기록은 만들 수 있으나 전파되지 않습니다. 자산 또는 네트워크를 비활성화하면 새 전송을 중단하고 이미 시작한 거래의 조회·복구는 계속합니다.

## 코드 읽는 순서

| 파일 | 책임 |
|---|---|
| RequestWithdrawal / WithdrawalProcessor | 요청 형식, 중복 방지, 규칙 선택, 잔고 예약 |
| WithdrawalWorker | DB 시도 소유권 확보, 지갑 호출, 결과 보고 |
| NetworkWallet | RBTC를 실제 regtest 지갑으로, 그 외 자산을 SIM으로 전달 |
| BitcoinWallet | 서명본 저장 트랜잭션을 끝낸 뒤 조회·전파 |
| BitcoinRpc | 실제 노드 RPC, regtest 확인, 출력 금액·거스름돈 검증 |
| BitcoinWithdrawalMapper / V24 | 변경하지 않는 서명본 보관 |
| WithdrawalTransferProcessor | 확정 시 예약금 정산, 명확한 거절 시 반환 |

기존 SIM 요청 record의 필드와 직렬화 형식은 유지했습니다. RBTC 전용 규칙을 선택하는 방식이므로 기존 SIM 요청의 재처리 해시가 바뀌지 않습니다. 향후 하나의 자산에 여러 네트워크를 지원할 때에는 별도 버전의 명시적 네트워크 요청을 설계해야 합니다.

## 재시도가 중복 출금이 되지 않는 이유

서명본 테이블은 출금 ID를 기본키로, transfer key와 거래 ID를 각각 유일 키로 사용합니다. 저장된 서명본은 수정하지 않습니다. 동일 출금에서 주소·금액·메모·자산이 달라지면 전파하지 않고 불명확 상태로 남깁니다.

- DB 저장 실패: 전파를 호출하지 않습니다. 서명만 만들어지고 사라질 수 있으며 이는 자금 전송이 아닙니다.
- 저장 후 종료: 새 지갑 객체가 DB의 서명본을 읽어 이어갑니다.
- 전파 후 응답 유실: 같은 거래 ID를 조회하고 같은 전문만 재전파합니다.
- 노드 조회 실패·충돌: 실패로 단정하거나 예약금을 돌려주지 않습니다.
- 노드가 서명 전에 주소 자체를 유효하지 않다고 판정: 명확한 거절로 처리합니다.

단순한 첫 버전으로 한 지갑에서 미정산 서명본은 한 건만 허용합니다. DB advisory lock은 여러 앱의 준비 작업도 직렬화합니다. 이전 거래가 확정 정산될 때까지 다음 거래는 기다립니다. 노드의 메모리 UTXO 잠금에 의존하지 않습니다. 이 DB와 노드 지갑은 일대일로 묶어 사용해야 하며, 다른 앱이나 수동 `sendtoaddress`로 같은 지갑에서 별도 출금을 실행하면 이 보장을 벗어납니다.

## 수수료와 운영 한계

수령 금액에서 채굴 수수료를 차감하지 않습니다. regtest에서는 2 sat/vB의 고정 요율을 사용하고, 계산된 채굴 수수료가 0.001 RBTC를 넘으면 중단합니다. 최소 3회 확인된 입력을 선택하고 RBF를 요청하지 않습니다.

고객 수수료와 채굴 수수료는 서로 다릅니다. 기존 정산은 고객 예약금에서 출금액을 청산 계정으로, 고객 수수료를 수수료 계정으로 옮깁니다. 실제 채굴 수수료는 서명본에 보관하고 확정 시 별도 비용 원장에 함께 기록합니다. [채굴 비용 원장 안내](bitcoin-mining-fee-guide.md)를 참고하세요. [노드 지갑 총액 수동 대사](bitcoin-wallet-check-guide.md)를 후속 구현했습니다.

확정 후 체인 재구성의 지속 감시, 충돌 거래의 운영 조치, 수수료 인상/RBF, 다중 출금·UTXO 예약, HSM/외부 서명, 지갑 백업·복원과 접근 제어는 남아 있습니다. 노드와 DB의 불일치 복원 상태에서 재전송을 시작하지 마세요. 저장된 서명본은 전파 가능한 데이터이므로 API·화면·로그로 노출하지 않습니다.

## 검증과 관측

`python3 dev/bitcoin_withdrawal_smoke.py`는 별도 regtest 노드·수취 지갑·PostgreSQL을 만들고 종료 후 테스트 프로세스와 DB를 정리합니다. 기존 데모 체인은 변경하지 않습니다.

실제 노드 검증은 서명본 저장 롤백 시 미전파, 저장 후 거래 엔진 재시작, 지갑 객체 재생성, 전파 결과 보고 유실, 동일 서명본 재전파, 수취 금액, 2/3블록 경계와 단일 원장 정산을 포함합니다. 기존 SIM 출금 회귀도 함께 실행합니다. 이번 변경에서 실제 노드·DB 검증 22개와 단위 검증 69개가 통과했습니다. 이 검증에서 노드 자체의 재시작이나 OS 강제 종료까지 재현한 것은 아닙니다.

기존 출금 작업자의 자식 UUID를 사용합니다. Kibana에서 실행 UUID와 sequence로 `WITHDRAWAL_ATTEMPT_STARTED`, `BITCOIN_WITHDRAWAL_SIGNED`, `BITCOIN_WITHDRAWAL_BROADCAST`, 결과 기록을 확인합니다. 저장 후 복구는 서명 단계를 반복하지 않으므로 SIGNED 로그가 없는 실행도 정상입니다. raw transaction과 쿠키·개인키는 기록하지 않습니다.

RPC 근거: [Bitcoin Core fundrawtransaction](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/fundrawtransaction/), [sendrawtransaction](https://bitcoincore.org/en/doc/30.0.0/rpc/rawtransactions/sendrawtransaction/).
