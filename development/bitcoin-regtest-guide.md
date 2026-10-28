> 후속 구현: [regtest 입금 수집·원장 반영](bitcoin-deposit-collection-guide.md)을 추가했습니다. 아래의 ‘아직 구현하지 않음’은 주소 발급 단계 당시의 범위입니다. 입금 자동 반영은 별도 옵션이며 실제 출금은 여전히 후속입니다.

# Bitcoin Core regtest 연결과 고객 입금 주소

## 구현 범위

실제 Bitcoin Core 30.2 노드·지갑 RPC를 사용합니다. 로컬 regtest 체인의 주소를 발급하고 고객 계정과 연결해 PostgreSQL에 보관합니다. 기존 SIM 공급자의 문자열 주소를 생성하는 방식과 다릅니다.

자산은 `RBTC`, 네트워크는 `BITCOIN_REGTEST`입니다. 실제 BTC와 혼동하지 않도록 별도 코드로 저장합니다. 메인넷·testnet 연결은 거절하며 RPC는 명시적인 포트를 가진 `http://127.0.0.1/...`의 wallet 경로로만 연결합니다. 개인키와 지갑 파일은 Bitcoin Core 전용 데이터 디렉터리에 두고 앱이나 Git에 복사하지 않습니다.

이번 구현은 **노드 연결·주소 발급·주소 재조회**입니다. 테스트 노드에 테스트 코인을 전송해 수신까지 확인하지만, 이 입금을 거래소 잔고로 자동 반영하는 수집 작업자와 실제 출금 서명·전파는 아직 구현하지 않았습니다. 기존 SIM 입출금은 그대로 유지됩니다. 지갑의 수신과 거래소 내부 원장의 입금 확정은 별도 업무입니다.

## 파일별 책임

| 파일 | 역할 |
| --- | --- |
| bitcoin/BitcoinRpc | 인증 쿠키로 RPC 호출, regtest 확인, label 조회·주소 생성·지갑 소유 확인 |
| bitcoin/BitcoinAddressMapper | 고객 계정 잠금, 네트워크 허용 확인, 주소 저장·조회 |
| bitcoin/BitcoinAddressService | 발급 순서와 트랜잭션, 재시도·장애 응답 |
| customer/CustomerBitcoinController | 고객 인증·권한과 화면/API 연결 |
| templates/customer/bitcoin.html | 노드 상태와 입금 주소 화면 |
| static/trade/assets/bitcoin.js | 상태 확인·주소 발급 버튼 처리 |
| V22__bitcoin_regtest_addresses.sql | RBTC와 기본 비활성 네트워크 등록 |

기존 deposit_addresses의 계정·자산·네트워크 유일 제약을 재사용합니다. 새 주소 테이블은 만들지 않습니다.

## 발급 순서

1. 고객 세션과 `deposits:write` 권한을 검사합니다. 고객 ID를 요청 본문으로 받지 않습니다.
2. 인증된 고객의 활성 계정·principal 행을 잠급니다. 여러 앱의 동시 발급도 DB에서 순서대로 처리합니다.
3. RBTC 자산과 BITCOIN_REGTEST 네트워크가 활성인지 확인합니다.
4. 기존 DB 주소가 있으면 현재 지갑이 소유하고 같은 고객 label이 있는지 확인하여 반환합니다. 비활성 주소는 새로 만들지 않고 거절합니다.
5. 주소가 없으면 노드의 chain이 regtest인지 확인하고 `titan-regtest-{accountId}` label로 주소를 찾습니다.
6. 해당 label이 없다는 RPC 오류(-11)일 때만 `getnewaddress`로 bech32 주소를 생성합니다. 다른 오류는 새 주소 생성으로 우회하지 않습니다.
7. 지갑 소유·고객 label·잔돈 주소 여부를 확인하고 DB에 저장합니다.

주소 생성 뒤 DB가 롤백되어도 지갑 label이 남습니다. 재요청은 그 주소를 찾아 저장합니다. 같은 label의 주소가 여러 개이면 임의 선택하지 않고 오류로 돌려 운영자가 확인하도록 합니다. 응답 유실·긴 노드 처리로 미사용 주소가 생길 가능성 자체를 완전히 없애는 것은 아니며, 모든 고객 label 주소를 모호하지 않게 관리해야 합니다.

RPC 타임아웃은 호출당 5초, DB 트랜잭션 타임아웃은 25초입니다. 이 경로는 외부 RPC 동안 고객 계정 잠금을 유지하므로 같은 계정의 작업이 대기할 수 있습니다. 자주 실행되는 거래 엔진 안에서는 RPC를 호출하지 않습니다. 대규모 발급으로 확장할 때는 발급 예약 상태와 별도 작업자로 전환합니다.

로그는 기존 요청 UUID/MDC 안에 발급 시작·저장 준비·실패를 기록합니다. 저장 준비 로그는 DB 커밋 확정 로그가 아닙니다. 인증 쿠키·개인키·RPC 응답 본문은 로그에 남기지 않습니다.

## 로컬 시작 (macOS Apple Silicon)

JDK 25, Docker와 기존 로컬 개발 환경을 사용합니다. 다음 바이너리 다운로드 예시는 macOS ARM64 전용입니다. 다른 운영체제는 해당 플랫폼의 공식 배포본이 필요합니다.

```sh
mkdir -p dev/runtime/bitcoin-download
curl -fL https://bitcoincore.org/bin/bitcoin-core-30.2/bitcoin-30.2-arm64-apple-darwin.tar.gz -o dev/runtime/bitcoin-download/bitcoin.tar.gz
curl -fL https://bitcoincore.org/bin/bitcoin-core-30.2/SHA256SUMS -o dev/runtime/bitcoin-download/SHA256SUMS
python3 dev/bitcoin_regtest.py start
```

시작 도구가 공식 SHA256SUMS와 파일 해시를 비교합니다. 같은 공식 HTTPS 배포 경로에서 받은 체크섬 비교이며, 별도 서명자 신뢰 확인까지 수행하는 도구는 아닙니다. RPC는 18453, 데이터는 dev/runtime/bitcoin-regtest, 지갑 이름은 titan-regtest입니다. 외부 P2P 연결은 사용하지 않습니다.

기존 개발 realm에는 신규 발급 권한을 추가해야 합니다. 설정 도구는 scope 생성과 고객 클라이언트의 default-client-scopes 연결을 각각 수행합니다. 아래 설정 도구는 로컬 Keycloak을 잠시 재시작합니다. 임시 관리자 계정은 작업 후 제거합니다.

```sh
python3 dev/customer_web_setup.py
export BITCOIN_REGTEST_ENABLED=true
export BITCOIN_RPC_COOKIE_FILE="$PWD/dev/runtime/bitcoin-regtest/regtest/.cookie"
./dev/start.sh
```

기존 앱이 실행 중이면 먼저 정상 종료합니다. start.sh는 다른 프로세스의 포트를 강제로 종료하지 않습니다. Flyway로 V22를 적용하고, regtest 옵션을 켠 경우에만 개발 DB의 해당 네트워크를 활성화합니다. 일반 실행에서는 기본 비활성입니다.

다시 로그인한 뒤 **입출금 → Bitcoin regtest 입금 주소 발급·연결 확인**으로 이동합니다. `/trade/bitcoin`에서 연결된 체인·블록 높이를 확인하고 본인 주소를 발급합니다. 버튼을 다시 눌러도 같은 주소가 반환됩니다. 기본 API는 다음과 같습니다.

- GET `/trade/api/bitcoin/status`: deposits:read.
- POST `/trade/api/bitcoin/address`: deposits:write 및 CSRF. 요청 본문 없음.
- 권한 부족 403, 네트워크·주소 비활성 409, 노드 장애·지갑 불일치 503.

종료는 `python3 dev/bitcoin_regtest.py stop`입니다. 데이터·지갑 파일은 보존합니다. `dev/runtime` 전체는 Git에서 제외됩니다.

## 검증과 다음 단계

`python3 dev/bitcoin_smoke.py`는 별도 PostgreSQL 컨테이너를 만들고 실제 노드와 연결해 주소 발급, DB 롤백 뒤 재조회, 동시 요청, 고객 간 주소 분리, 비활성 주소 차단을 확인합니다. regtest에서 블록을 채굴하고 발급 주소로 0.125 RBTC를 전송하여 노드의 수신량 증가도 확인합니다. 격리 DB는 종료 후 삭제하며 노드 지갑과 테스트 블록은 보존합니다.

다음 단계는 네트워크를 명시한 입금 관찰 명령, txid·vout 기준 중복 방지, 확인 횟수·체인 재구성 처리, 원장 반영입니다. 출금에는 전송 전 서명 트랜잭션 보관, 같은 raw transaction 재전파, 수수료·UTXO 관리가 필요합니다. 단순 sendtoaddress 호출을 기존 WalletGateway.send에 연결하면 응답 유실 시 중복 출금 위험이 있으므로 이번에 그렇게 연결하지 않았습니다.

공식 참고: [Bitcoin Core RPC](https://bitcoincore.org/en/doc/30.0.0/rpc/), [getnewaddress](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/getnewaddress/), [getaddressesbylabel](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/getaddressesbylabel/), [30.2 공식 배포](https://bitcoincore.org/bin/bitcoin-core-30.2/).

## 2026-10-28 실제 실행 결과

- 공식 30.2 macOS ARM64 배포본의 SHA256 일치를 확인했습니다.
- 실제 Bitcoin Core와 새 PostgreSQL에서 주소 재사용, DB 롤백 복구, 동시 발급, 고객 분리, 비활성 주소 거절을 확인했습니다.
- 발급 주소로 0.125 RBTC를 전송하고 블록 생성 후 수신량 증가를 확인했습니다. 거래소 원장에는 반영하지 않았습니다.
- 실행 중인 HTTPS 앱의 실제 고객 OIDC 로그인, 입출금·Bitcoin 화면 렌더링, 익명 거절, CSRF 거절, 고객별 주소 발급·재조회를 확인했습니다.
- 로컬 결과는 dev/runtime/customer-bitcoin-smoke.json 및 dev/runtime/titan-bitcoin-*/result.json에 저장합니다. 비밀값과 실행 데이터는 Git에 넣지 않습니다.
- 기존 realm에서 신규 scope 생성만으로는 권한이 연결되지 않는 점을 실제 로그인에서 확인하고, 고객 클라이언트에 scope를 연결하는 API까지 설정 도구에 반영했습니다.

실제 브라우저의 화면 배치 검토는 수행하지 않았으며 HTTP로 렌더링과 동작을 확인했습니다. 운영 메인넷, 실제 자금, 자동 원장 반영·출금은 이 결과의 검증 범위가 아닙니다.

후속 구현: [실제 regtest 출금 서명 보관·전파·정산](bitcoin-withdrawal-guide.md)을 연결했습니다. 기존의 출금 미구현 설명은 이전 단계의 범위입니다.
