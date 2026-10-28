# Bitcoin regtest 입금 수집·확인·원장 반영

## 사용하는 방법

실제 Bitcoin Core regtest 지갑으로 받은 RBTC를 거래소 내부 잔고에 반영합니다. 주소 발급은 [regtest 주소 안내](bitcoin-regtest-guide.md)를 따릅니다. 입금 수집은 별도 옵션이며 기본값은 꺼짐입니다.

```sh
python3 dev/bitcoin_regtest.py start
export BITCOIN_REGTEST_ENABLED=true
export BITCOIN_RPC_COOKIE_FILE="$PWD/dev/runtime/bitcoin-regtest/regtest/.cookie"
export BITCOIN_DEPOSIT_COLLECTOR_ENABLED=true
./dev/start.sh
```

기존 앱은 먼저 정상 종료합니다. 개발 시작 도구는 Flyway 적용 후 SYSTEM 주체·청산 계정·RBTC 정책을 준비하고 수집자를 시작합니다. 기본 정책은 블록 확인 3회입니다. 초기 마이그레이션용 앱에서는 수집자를 강제로 끄므로 준비되지 않은 계정으로 시작하지 않습니다. 운영용 설정에서는 시스템 주체와 청산 계정을 직접 지정해야 합니다.

고객 화면에서 regtest 주소를 발급한 뒤 입금하면 **입출금**에서 확인 횟수와 상태를 볼 수 있습니다. 3회 확인 전에는 DETECTED이며 사용 가능 잔고를 늘리지 않습니다. 조건을 충족하면 CREDITED와 RBTC 잔고를 확인할 수 있습니다. 개인 화면은 새로고침해서 확인합니다. 메인넷 자산이나 실제 출금을 처리하는 기능은 아닙니다.

## 한 번의 수집 흐름

1. 10초 간격으로 작업자가 실행됩니다. PostgreSQL advisory lock으로 같은 DB의 수집 실행을 하나로 제한합니다.
2. `bitcoin_scan_position`의 마지막 블록 해시를 읽습니다. 처음에는 빈 값이므로 지갑의 과거 기록부터 읽습니다.
3. `listsinceblock`으로 새 거래와 제거된 블록의 거래를 가져옵니다. 일반 수신(receive)만 처리하고 채굴 보상과 송신 기록은 입금으로 만들지 않습니다.
4. 이전에 관찰했지만 확인 대기 중인 DETECTED 입금은 `gettransaction`으로 최대 50건 다시 조회합니다. 오래 확인하지 않은 순서대로 조회합니다.
5. 조회 중 체인 tip이 바뀌면 이번 처리를 중단하고 다음 주기에 다시 확인합니다.
6. 등록된 RBTC 주소의 수신만 기존 거래 엔진에 전달합니다. 한 입금은 **네트워크 + txid + vout**으로 식별합니다.
7. 엔진 안에서 관찰 기록과 조건부 잔고·원장 반영을 한 DB 트랜잭션으로 처리합니다. 노드 RPC는 엔진 트랜잭션 밖에서 호출합니다.
8. 모든 입금 결과를 확인한 뒤에만 마지막 블록 위치를 저장합니다. 응답 유실이나 실패가 있으면 위치를 유지합니다.

지갑 RPC에서 반환하는 실제 금액을 BigDecimal로 받아 계산합니다. 고객이 HTTP 요청으로 입금액·확인 횟수를 지정하는 API는 제공하지 않습니다.

## 코드와 DB

| 구성 | 책임 |
| --- | --- |
| BitcoinRpc.scan / payment | 블록 이후 수신·제거 이벤트와 대기 거래 재조회 |
| BitcoinDepositWorker | 수집 잠금·노드 조회·기존 엔진 전달·위치 저장 |
| BitcoinDepositMapper | 위치, 등록 주소, 대기 입금 50건 조회 |
| CollectBitcoinDeposit | 신뢰하는 작업자가 제출하는 내부 명령 |
| DepositProcessor.collectBitcoin | 관찰과 잔고 반영을 같은 거래로 처리 |
| V23 | 단일 지갑 조회 위치 테이블과 regtest 대기 입금 인덱스 |

새 입금·원장 테이블을 복제하지 않고 기존 deposits, balances, ledger_transactions, ledger_entries, transfer_events를 재사용합니다. 기존 SIM 명령 형식과 요청 해시 계산은 유지하고, regtest 내부 요청 해시에만 네트워크를 포함합니다.

원장에는 고객 사용 가능 RBTC 증가와 EXTERNAL_CLEARING RBTC 감소가 함께 기록됩니다. 자산별 증감 합계는 0입니다. 입금 상태와 원장은 함께 커밋합니다. 청산 계정의 음수는 외부 자산에 대응하는 내부 상대 분개이며 고객의 마이너스 잔고가 아닙니다.

## 재시도와 체인 재구성

커밋 후 조회 위치 저장 전에 중단되면 같은 거래를 다시 읽습니다. 네트워크·txid·vout 유일 키와 이미 CREDITED인 입금의 상태 확인으로 중복 원장을 만들지 않습니다. 재시작 이후에도 DB 기록이 기준입니다.

확정 전 무효화된 거래는 HELD, 이미 잔고에 반영했는데 확인 횟수가 부족해지거나 무효화된 거래는 REVIEW_REQUIRED로 전환합니다. 자동으로 음수 잔고나 반대 원장을 만들지 않습니다. 보류·검토 상태는 체인이 회복되어도 자동 해제하지 않습니다.

현재 검토 상태로 바꾸는 것만 구현했습니다. 이미 사용한 자금의 회수, 고객 거래·출금 자동 동결, 운영자 승인에 따른 조정 원장은 후속입니다. 따라서 이 구현을 운영 자산의 완전한 체인 재구성 대응으로 간주하면 안 됩니다.

## 성능과 관측 범위

매번 지갑 전체를 조회하지 않고 블록 해시를 저장해 이어 읽습니다. 확인 대기 재조회는 전용 부분 인덱스를 사용해 50건으로 제한합니다. RPC 한 번에 거래·제거 항목 합계가 1,000건을 넘으면 위치를 전진시키지 않고 실패 로그를 남깁니다. 대용량 최초 백필과 큰 누적 구간을 나누어 처리하는 작업은 후속입니다.

수집 중 연결 하나를 advisory lock 유지에 사용하며 실제 엔진 거래는 다른 연결을 사용합니다. 여러 앱에서도 한 수집자가 동작하지만, 운영용 처리량·장시간 부하를 검증한 것은 아닙니다. 설정된 단일 지갑과 하나의 위치만 지원합니다. 노드 초기화로 기존 블록을 찾을 수 없으면 자동 초기화하지 않고 오류로 남깁니다.

조회 직후에도 체인은 변할 수 있습니다. 이후 수집에서 제거 이벤트를 읽어 검토 상태로 전환하며 실시간 원자적 체인·DB 일치를 보장하지 않습니다. 로그는 수집 실행 UUID와 엔진의 자식 UUID로 연결합니다. 주요 로그는 BITCOIN_DEPOSIT_PROCESSED, BITCOIN_DEPOSIT_SCAN_FINISHED, BITCOIN_DEPOSIT_SCAN_FAILED입니다.

## 검증

`python3 dev/bitcoin_deposit_smoke.py`는 기존 개발 체인을 건드리지 않는 새 regtest 노드와 PostgreSQL을 만들고 다음을 확인합니다.

- 실제 송금의 0회·2회 확인에서는 잔고 미반영, 3회에서는 0.125 RBTC 반영.
- 고객 +0.125 / 청산 계정 -0.125, 입금 원장 1건.
- 엔진 재시작과 조회 위치 초기화 후 재처리해도 중복 없음.
- 같은 txid·vout의 SIM과 BITCOIN_REGTEST 이벤트 분리.
- 실제 블록 무효화 후 REVIEW_REQUIRED, 자동 잔고 차감 없음.
- 기존 SIM 입금 회귀 테스트.

결과와 로그는 Git 제외 경로 dev/runtime/titan-bitcoin-deposit-*/에 남기며 테스트 노드·DB는 종료합니다. 별도 `python3 dev/customer_bitcoin_deposit_smoke.py`는 실행 중인 개발 앱에서 실제 고객 로그인, 미확정 잔고 유지, 3블록 후 0.03125 RBTC 반영과 입금 화면 표시를 확인합니다. 이 도구는 로컬 regtest 지갑에 테스트 거래·블록과 고객 입금 내역을 남깁니다.

공식 참고: [listsinceblock](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/listsinceblock/), [gettransaction](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/gettransaction/).

단위 테스트 69개와 실제 regtest·SIM 입금 DB 테스트 13개가 통과했습니다. 입금 검증은 별도 노드·DB에서 실행했으며 사용자 개발 체인을 무효화하지 않았습니다.

실행 중인 로컬 앱에서도 실제 OIDC 로그인 후 0.03125 RBTC 입금을 확인했습니다. 미확정 시 잔고 유지, 3블록 후 잔고 증가, 고객 입금 화면의 CREDITED 표시, 다음 수집 주기의 중복 없음이 통과했습니다. 이전 실습에서 남은 미확정 입금은 먼저 확정한 뒤 시험 전 잔고를 기록하도록 실행 도구에 반영했습니다.

후속 구현: [실제 regtest 출금 서명 보관·전파·정산](bitcoin-withdrawal-guide.md)을 연결했습니다. 기존의 출금 미구현 설명은 이전 단계의 범위입니다.
