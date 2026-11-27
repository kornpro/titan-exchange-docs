# 개발 서비스 통합 실행

`./dev/env.sh verify --profile full`은 HTTPS·인증·Redis·Kafka·실제 ClickHouse 저장·Logstash 경유 검색·Kibana 응답을 확인합니다. 분석 예제 한 건이 추가되고 JSON 결과가 runtime에 남습니다.
만료된 개발 인증서는 기존 개인키를 보존해 자동 갱신하고 앱 신뢰 저장소와 인증 서버도 맞춥니다. 브라우저·OS 신뢰는 자동 변경하지 않습니다.

## 통합 실행기 (2026-11-27 추가)

소스 저장소의 `dev/ENVIRONMENT.md`에 한 명령 실행 안내가 있습니다.
`./dev/env.sh doctor`로 필수 도구를 확인하고 `./dev/env.sh up --profile full`로 일반 개발 구성을 시작합니다.
시작 명령은 준비 후 입력창을 돌려주며, 터미널을 닫아도 앱과 분석 작업자는 계속 실행됩니다. 준비 중 창을 닫아도 이어집니다. 시작 로그는 `dev/runtime/environment.log`입니다.
기본 구성은 `up`, 추가 선택은 `--with redis,kafka,logs,analytics`입니다.
`infra`는 컨테이너만, `status`는 컨테이너·앱·작업자·HTTPS 준비 상태, `logs`는 최근 로그를 보여줍니다.
종료는 `./dev/env.sh stop --profile full` 한 명령입니다. 이 저장소의 앱·작업자부터 정상 종료합니다. 데이터 볼륨은 보존합니다.
Docker Desktop·JDK 25·Python·OpenSSL·curl은 최초 1회 준비합니다. 설치된 JDK 25는 자동 선택하며 전역 Java 설정을 바꾸지 않습니다. full은 Docker 메모리 최소 12GB가 필요합니다.
앱과 분석 작업자는 호스트 Java에서 실행합니다. Bitcoin regtest·Rust·HA 실습은 별도 시나리오입니다.

# 3. 개별 실습: 기본 거래 환경 → Kibana → Bitcoin 순서로 켜기

[전체 목차](README.md) · [문제 해결](04-troubleshooting.md)

이 아래는 직접 실행·디버깅을 위한 개별 실습 방식입니다. `start.sh`는 전경 실행이므로 Ctrl+C로 종료합니다. 일상 실행은 위의 `env.sh up/stop`을 사용하세요.

모든 명령은 소스 저장소의 `titanproject` 루트에서 실행합니다. Docker Desktop이 켜져 있어야 합니다. 처음부터 모든 기능을 한꺼번에 켜지 말고, 기본 화면을 확인한 뒤 로그와 블록체인을 추가합니다.

## 1. 기본 환경 한 번에 실행

```sh
cd "$HOME/IdeaProjects/titanproject"
export JAVA_HOME="$(/usr/libexec/java_home -v 25)"
export PATH="$(brew --prefix openssl@3)/bin:$JAVA_HOME/bin:$PATH"
./dev/start.sh
```

스크립트는 다음 일을 합니다.

1. 이미 쓰고 있는 앱·수신기 포트인지 확인합니다. 다른 프로세스를 강제로 끄지 않습니다.
2. 최초 로컬 비밀번호·realm 설정·localhost 인증서를 준비합니다.
3. PostgreSQL과 Keycloak의 Docker 이미지를 받아 서버를 켭니다.
4. Java 앱을 빌드하고 Flyway로 DB 스키마를 준비합니다.
5. 로컬 시장·계정·초기 원장·필요 파티션을 준비합니다. 기존 잔고를 초기화하지 않습니다.
6. 준비용 앱을 끄고 실제 거래 앱과 Python 알림 수신기를 켭니다.

초기화 중 앱이 한 번 꺼졌다 다시 켜지는 것은 의도된 흐름입니다. 마지막에 다음 안내가 나오면 화면을 엽니다.

```text
개발 환경 준비 완료: https://localhost:18443/trade (고객 거래)
관리자: https://localhost:18443/admin
```

터미널에 입력 커서가 돌아오지 않아도 정상입니다. 서버를 계속 실행 중인 창이기 때문입니다. 다음 명령은 두 번째 터미널에서 입력합니다. 첫 다운로드는 인터넷 속도에 따라 오래 걸릴 수 있습니다.

## 2. 고객·관리자 로그인

| 용도 | 주소 | 사용자 |
|---|---|---|
| 고객 주문·잔고 | `https://localhost:18443/trade` | buyer 또는 seller |
| 고객 입출금 | `https://localhost:18443/trade/transfers` | buyer 또는 seller |
| 관리자 | `https://localhost:18443/admin` | operator |
| 로그인 인증 서버 | `https://localhost:18444` | 앱에서 로그인할 때 이동 |

각 비밀번호는 `dev/runtime/access.json`에서 **같은 이름의 항목**을 확인합니다. `database`, `admin_client`, `customer_client`, `receiver` 값은 고객 로그인 비밀번호가 아닙니다. 파일 내용 전체를 복사하거나 Git에 넣지 않습니다.

고객과 관리자를 동시에 사용할 때는 브라우저 프로필이나 시크릿 창을 나누면 계정 혼동이 줄어듭니다. 로그인 후 원래 앱으로 돌아오는 것이 정상입니다. 로그인 버튼이 Keycloak으로 이동하는 것은 오류가 아닙니다.

이미 오래전부터 쓰던 Keycloak realm에서 고객 화면·권한이 없다면, 앱을 Ctrl+C로 멈춘 뒤 `python3 dev/customer_web_setup.py`로 보완하고 다시 시작·로그인합니다. 이 도구는 인증 서버를 잠시 재시작합니다. **새 설치에는 필요 없습니다.** 현재 이 보완 도구는 Docker 실행 경로 `/usr/local/bin/docker`를 전제로 하므로 해당 경로가 없는 환경은 무작정 실행하지 말고 도구의 경로를 먼저 맞춰야 합니다.

## 3. HTTPS 인증서 경고 읽기

18443과 18444는 HTTPS입니다. `http://localhost:18443`으로 접속하면 TLS 오류가 납니다. 자동 전환은 하지 않습니다.

개발 인증서는 프로젝트에서 만든 localhost 전용 자체 서명 인증서입니다. 브라우저의 신뢰 목록에 자동 등록하지 않으므로 경고가 나올 수 있습니다. 주소와 인증서가 이 프로젝트의 것인지 확인하고 브라우저가 제공하는 해당 사이트 예외 절차를 사용합니다. 진행 기능이 없으면 멈추고 다른 지원 브라우저에서 확인합니다. 브라우저 전체의 인증서 검증을 끄지 않습니다.

```sh
openssl x509 -in dev/runtime/certs/localhost.crt -noout -subject -dates -fingerprint -sha256
curl --cacert dev/runtime/certs/localhost.crt https://localhost:18443/actuator/health/readiness
```

두 번째 명령에서 HTTP 성공과 UP을 확인하면 앱의 준비 상태를 확인한 것입니다. 브라우저의 신뢰 설정까지 자동으로 완료했다는 뜻은 아닙니다. 인증서는 30일 유효이며 갱신은 4장에 있습니다.

## 4. PostgreSQL·Keycloak은 별도 수동 설치하지 않는다

```sh
./dev/services.sh ps
```

DB와 Keycloak이 실행 중인지 봅니다. Compose 프로젝트 이름은 `titan-demo`, DB 이름·사용자는 `titan_demo`입니다. Postgres는 Mac의 55439에서 컨테이너의 5432로 연결됩니다. Keycloak은 18444를 사용합니다.

실행 파일만 내려받는 것과 데이터 보관은 다릅니다. Docker 이미지는 프로그램이고, volume은 DB·인증 데이터를 보관하는 곳입니다. 컨테이너를 멈춰도 volume은 유지됩니다. `down -v`, volume 삭제, Docker 데이터 초기화를 일반 종료 방법으로 사용하지 않습니다.

프로젝트 루트의 `compose.yml`은 별도의 최소 API 환경(5432, `titan`)입니다. 지금 안내하는 통합 환경은 `dev/compose.yml`(55439, `titan_demo`)입니다. 두 설정의 사용자·비밀번호·포트를 섞지 않습니다. 처음에는 `./dev/services.sh`만 사용합니다.

## 5. 로그 검색 서버 설치·실행

기본 앱이 실행되고 `dev/runtime/app.log`가 생긴 뒤 두 번째 터미널에서 실행합니다.

```sh
./dev/observability/start.sh
```

Elasticsearch·Kibana·Filebeat·Logstash 9.5.5 이미지를 받습니다. 검색 서버와 Kibana를 켠 뒤 인덱스·데이터 보기를 준비하고 Logstash, Filebeat 순서로 시작합니다. 네 서비스를 Mac에 따로 설치하지 않습니다.

```text
Java 앱 → app.log → Filebeat → Logstash → Elasticsearch → Kibana
```

- Kibana: `http://localhost:15601/app/discover`
- Elasticsearch: `http://localhost:19200`
- 데이터 보기: `Titan 로컬 거래 로그`

Elasticsearch·Kibana와 Logstash 상태 API는 로컬 개발용 **HTTP**이며 인증을 구성하지 않았습니다. localhost 전용 설정을 외부에 공개하지 않습니다. 앱 주소의 HTTPS와 구분합니다.

```sh
./dev/observability/services.sh ps
curl --fail http://localhost:19200
```

두 번째 응답의 `version.number`가 Elasticsearch 버전입니다. Kibana Dev Tools가 보이면 `GET /`로 같은 서버 정보를 볼 수 있습니다.

Discover에서 시간 범위를 최근 실행 시각까지 포함하고 `uuid : "실제 UUID"`로 검색한 뒤 `sequence`를 오름차순으로 정렬합니다. 비동기 실행은 별도 UUID이고 부모·루트 관계로 연결합니다. 여러 실행을 한꺼번에 검색한 로그와 하나의 실행 순서를 구분합니다. 상세 예시는 [Kibana 안내](../kibana-guide.md)에 있습니다.

Logstash의 역할·디스크 큐·장애 확인은 [쉬운 Logstash 안내](../logstash-guide.md)를 보세요. 기본 경로에는 항상 Logstash가 포함됩니다.

## 6. 거래를 실제로 만들어 확인하는 선택 실습

화면이 열린 것과 거래 흐름 확인은 다른 단계입니다. 아래 명령은 **주문·체결·관리자 조치 등 개발 데이터를 추가**합니다. 설치 상태만 확인하려는 경우 꼭 실행할 필요는 없습니다.

```sh
python3 dev/smoke.py
python3 dev/observability/verify.py
```

첫 명령은 고객 주문·체결·알림 재시도 등을 실행합니다. 두 번째는 로그 파일과 Elasticsearch 결과를 대조하고 추가 요청도 만듭니다. 거래 앱과 로그 서비스를 켜 둔 상태에서 순서대로 실행합니다. 동시에 여러 실습을 돌리지 않습니다.

결과 위치는 `dev/runtime/smoke-result.json`, `dev/runtime/kibana-links.json`입니다. UUID와 링크를 이용해 한 거래 흐름을 따라갈 수 있습니다. 실패했다면 앞 단계에서 이미 생성된 거래가 있을 수 있으므로 재실행 전에 결과를 봅니다.

## 7. Bitcoin Core 설치 — Apple Silicon에서만

기본 화면과 로그 확인 후 진행합니다. 현재 `dev/bitcoin_regtest.py`가 macOS ARM64 배포본 이름을 고정해 검사합니다. Intel Mac·Windows·Linux는 다운로드 URL만 바꾸어 그대로 실행할 수 있다고 안내하지 않습니다. 플랫폼 대응이 필요합니다.

처음 한 번, 공식 배포 파일과 체크섬을 받습니다.

```sh
mkdir -p dev/runtime/bitcoin-download
curl -fL https://bitcoincore.org/bin/bitcoin-core-30.2/bitcoin-30.2-arm64-apple-darwin.tar.gz -o dev/runtime/bitcoin-download/bitcoin.tar.gz
curl -fL https://bitcoincore.org/bin/bitcoin-core-30.2/SHA256SUMS -o dev/runtime/bitcoin-download/SHA256SUMS
python3 dev/bitcoin_regtest.py start
python3 dev/bitcoin_regtest.py status
```

[Bitcoin Core 30.2 공식 배포 목록](https://bitcoincore.org/bin/bitcoin-core-30.2/)

도구는 다운로드 해시를 비교하고 전용 폴더에 압축을 풀어 실행합니다. 체크섬 파일의 별도 서명자 신뢰 검증까지 수행하지는 않습니다. 기존 개인 지갑을 사용하지 않으며 전용 `titan-regtest` 지갑을 만듭니다.

status 결과에서 `chain`이 `regtest`인지 확인합니다. RPC는 127.0.0.1:18453, 외부 P2P 연결은 끈 상태입니다. 개인키·인증 쿠키·체인 파일은 `dev/runtime`에 있고 Git에서 제외됩니다. 파일을 열어 공유하지 않습니다.

## 8. 앱과 regtest 연결

기존 앱 실행 터미널에서 Ctrl+C를 눌러 앱과 수신기를 종료합니다. 노드·DB·인증 서버는 켜 둡니다. 같은 프로젝트 루트의 터미널에서 다음을 실행합니다.

```sh
export BITCOIN_REGTEST_ENABLED=true
export BITCOIN_RPC_COOKIE_FILE="$PWD/dev/runtime/bitcoin-regtest/regtest/.cookie"
export BITCOIN_DEPOSIT_COLLECTOR_ENABLED=true
export BITCOIN_WITHDRAWAL_ENABLED=true
export BITCOIN_WALLET_CHECK_ENABLED=true
./dev/start.sh
```

이 환경변수는 해당 터미널에서 시작하는 앱에 적용됩니다. 이미 실행 중인 앱에 나중에 입력해도 설정이 바뀌지 않습니다. start.sh는 필요한 로컬 네트워크·SYSTEM·청산·비용 계정을 준비합니다.

| 옵션 | 켰을 때 |
|---|---|
| BITCOIN_REGTEST_ENABLED | 로컬 노드 연결·주소 발급 |
| BITCOIN_DEPOSIT_COLLECTOR_ENABLED | 입금을 관찰하고 확인 후 반영 |
| BITCOIN_WITHDRAWAL_ENABLED | 승인된 출금의 서명·전파·확인 |
| BITCOIN_WALLET_CHECK_ENABLED | 정기 지갑 대사·이력 |

`https://localhost:18443/trade/bitcoin`에서 연결 상태와 입금 주소를 확인합니다. `/trade/transfers`에서 입출금 내역을 봅니다. 관리자 지갑 점검은 `/admin/reconciliation/bitcoin-wallet`입니다.

**노드와 주소가 생겼다고 잔고가 자동 충전되지는 않습니다.** regtest는 스스로 블록을 만들어 진행하는 실험용 체인입니다. 입출금 실습과 확인 횟수는 [입금 수집](../bitcoin-deposit-collection-guide.md), [출금](../bitcoin-withdrawal-guide.md)을 따릅니다. 검증 도구는 실제 regtest 거래·블록·일부 로컬 데이터를 만들므로 설치 확인과 구분합니다.

시작 자금 근거가 없으면 `BASELINE_REQUIRED`는 정상 표시입니다. 금액을 맞춰 없애려고 입력하지 않습니다. 근거가 있을 때 [시작 자금 입력 안내](../bitcoin-opening-guide.md)에 따라 기록합니다. 화면 저장값이 있으면 환경변수 기준액보다 우선하며 다음 점검부터 적용됩니다.

한 노드 지갑과 한 Titan DB를 짝으로 유지합니다. 같은 지갑에서 다른 앱·수동 출금을 동시에 하지 않습니다. 여기까지 해도 운영 BTC 연결이나 운영 수탁 보안 완성을 뜻하지 않습니다.

## 9. Redis 공개 시세 캐시 켜기

Redis는 여러 앱이 함께 읽는 공개 시세 복사본입니다. 고객 잔고의 원본이 아닙니다. 별도 설치 프로그램 없이 기존 Docker Desktop을 사용합니다. 현재 버전은 8.2.3이며 Docker Hub 인증 문제를 피하기 위해 공개 미러 이미지 `public.ecr.aws/docker/library/redis:8.2.3`을 사용합니다.

소스 저장소에서 개발 환경 준비(`./dev/prepare.sh`)가 끝난 뒤 실행합니다.

```sh
./dev/services.sh --profile redis up -d --wait redis
./dev/services.sh exec -T redis redis-cli ping
```

`PONG`이면 Redis가 준비됐습니다. localhost `16379` 포트를 사용합니다. 데이터 메모리 128MiB, 컨테이너 256MiB이며 저장 volume은 없습니다. 재시작하면 캐시는 비고 다음 조회로 다시 채웁니다. 로컬 인증 없는 서비스이므로 외부 인터페이스에 포트를 열지 않습니다.

앱을 시작하는 터미널에서 설정합니다. 실행 중인 앱이 있으면 원래 실행 터미널에서 먼저 정상 종료합니다.

```sh
export MARKET_REDIS_ENABLED=true
export REDIS_HOST=127.0.0.1
export REDIS_PORT=16379
./dev/start.sh
```

IntelliJ 실행이면 Run Configuration의 환경변수에 같은 세 값을 넣습니다. Gradle 새로고침으로 Spring Data Redis 의존성을 받습니다. 새 서비스 때문에 전역 JDK 인증서를 바꿀 필요는 없습니다.

고객 거래 화면을 열거나 `/v1/markets/TBASE-TQUOTE/snapshot`을 조회합니다. 응답의 `observedAt`은 실제 관측 시각, `sequence`는 DB 거래 순번입니다. 금융 순번은 Kibana 로그 순번과 다릅니다. Redis 모드에서 조회가 몰려 503이 나오면 장애나 DB 대체 조회 한도를 확인합니다. [전체 동작](../performance-ha/redis-market-cache.md)

원래 내부 캐시로 돌아가려면 앱을 정상 종료하고 `MARKET_REDIS_ENABLED=false`로 다시 시작합니다. Redis만 종료하는 명령은 다음과 같습니다.

```sh
./dev/services.sh stop redis
```

이는 로그용 Elasticsearch나 개발 PostgreSQL을 삭제하지 않습니다. Redis를 켜지 않으면 기존 실행 절차는 그대로입니다. Kafka는 아래 선택 실행 절차로 추가했습니다. Disruptor는 선택형 큐로 구현했고 Rust 비교 실행은 아래 7단계를 따릅니다. [현재 진행표](../performance-ha/progress.md)

SQLite는 Python 로컬 수신기에서 사용하는 저장소이며 별도 DB 서버를 켜지 않습니다. Node는 선택 실습 도구이고 프론트 실행용 npm 서버는 없습니다. Flyway는 앱 시작 과정의 DB 변경 도구이며 별도 서버가 아닙니다.

## 10. Kafka 거래 결과 전달 켜기

Kafka는 이미 끝난 거래의 소식을 보관하고 다음 작업자에게 전달합니다. 새 주문의 잔고 판단을 Kafka로 옮긴 것이 아닙니다. 현재 수신기는 결과 보관까지 담당합니다. [쉬운 업무 설명](../performance-ha/kafka-order-results.md)

기존 Docker Desktop으로 실행합니다. 별도 Java 서버 설치나 ZooKeeper 설치는 필요하지 않습니다. 고정 이미지 `mirror.gcr.io/apache/kafka:4.1.1`을 사용합니다. 공개 미러에서 이미지를 받고, Spring Boot 기준 Kafka 클라이언트 4.2.1은 Gradle이 받습니다.

소스 저장소에서 개발 환경 준비가 끝난 뒤 실행합니다.

```sh
./dev/kafka/start.sh
```

이 스크립트는 브로커 준비를 기다리고 기본 topic을 파티션 1개·복제 1개로 만듭니다. topic 보관 설정은 7일·256MiB이며 정확한 디스크 상한은 아닙니다. 이미 있는 topic 설정을 강제로 덮어쓰지 않습니다. 서비스 포트는 localhost `19092`, 컨테이너 메모리 1GiB, JVM 힙 최대 512MiB입니다. 데이터는 `demo-kafka` named volume에 남습니다.

앱 실행 환경에 설정합니다. 이미 앱이 켜져 있으면 원래 터미널에서 정상 종료한 뒤 새 버전으로 시작합니다.

```sh
export KAFKA_ENABLED=true
export KAFKA_BOOTSTRAP_SERVERS=127.0.0.1:19092
./dev/start.sh
```

IntelliJ는 Gradle 프로젝트 새로고침 후 같은 값을 Run Configuration의 환경변수에 넣습니다. `KAFKA_ENABLED=false`가 기본입니다. false 동안의 과거 거래는 자동 전송되지 않습니다. 할 일만 쌓고 작업자를 잠시 켜지 않으려면 `KAFKA_ENABLED=true`, `KAFKA_WORKER_ENABLED=false`를 사용합니다.

고객 주문을 실행하고 읽기 전용 점검을 실행합니다.

```sh
./dev/services.sh exec -T postgres psql -U titan_demo -d titan_demo < db/operations/kafka_status.sql
```

`pending`은 아직 Kafka 발송 완료를 기록하지 못한 건수입니다. `last_received_sequence`는 수신 DB가 반영한 마지막 금융 순번입니다. 둘이 즉시 같은 숫자가 되어야 한다는 뜻은 아닙니다. 발송과 수신은 다른 작업입니다. Kafka 전용 관리자 화면은 아직 없습니다.

Kafka만 정지하려면 다음을 실행합니다.

```sh
./dev/services.sh stop kafka
```

앱은 주문을 확정하면서 Kafka 할 일을 쌓을 수 있으므로 장기간 정지할 때는 DB 용량도 점검합니다. 앱에서 Kafka 옵션을 끄면 새 할 일을 만들지 않습니다. 이미 쌓인 행은 삭제되지 않습니다. 볼륨을 지우면 메시지·offset이 사라질 수 있으므로 단순 정지에 볼륨 삭제 명령을 쓰지 않습니다.

한 대의 인증 없는 로컬 구성입니다. 외부 네트워크에 포트를 열지 않습니다. 클러스터 복제·TLS·운영 권한·보관 기간을 넘긴 복구는 별도 운영 설계입니다.


Kafka와 Redis를 함께 사용할 때는 앱에 `KAFKA_ENABLED=true`, `MARKET_REDIS_ENABLED=true`를 함께 지정합니다. 이제 수신 작업자가 공개 시세까지 갱신한 뒤 처리 위치를 확정합니다. 같은 소비 그룹의 앱들은 같은 Redis 설정을 사용해야 합니다. Redis 장애 시 소비는 재시도하며 거래 확정은 별도로 진행됩니다. [상세 설명](../performance-ha/kafka-order-results.md#주문-결과로-전광판도-갱신하기)


관리자 Kafka 화면의 offset 거리 주의 기준은 `KAFKA_LAG_WARNING_OFFSETS`로 지정합니다(기본 1000, 1 이상). IntelliJ 환경 변수 변경 후 앱을 재시작하세요. 화면 주의이며 외부 알림은 아닙니다. 앱당 5초 캐시를 사용합니다. [상태 해석](../performance-ha/kafka-order-results.md#브로커에-직접-물어보는-소비-지연)


Kafka 신규 주문 제한 기준은 `KAFKA_PENDING_ORDER_LIMIT`(기본 10000, 1~100000)입니다. `KAFKA_MONITOR_ENABLED=true`로 10초 간격 자동 로그 점검을 켭니다(기본 false). 둘 다 Kafka 활성 구성에서 사용하며 IntelliJ 환경 변수 변경 후 앱 재시작이 필요합니다. 취소·기존 요청 재조회는 제한하지 않습니다. [설명과 한계](../performance-ha/kafka-order-results.md#발송-대기가-꽉-차면-신규-주문을-잠시-쉬기)


Kafka 장애/복구를 기존 운영 수신처로 보내려면 `KAFKA_ENABLED=true`, `KAFKA_MONITOR_ENABLED=true`, `KAFKA_EXTERNAL_ALERTS_ENABLED=true`와 기존 `OPERATIONAL_ALERTS_ENABLED=true`·`OPERATIONAL_ALERTS_URL`(HTTPS)를 함께 설정합니다. 인증 토큰은 환경 변수로만 주입합니다. 저장만 켜면 큐에 쌓이며 발송을 나중에 켤 때 과거 알림도 전송됩니다. [설정·중단·검증 범위](../performance-ha/kafka-order-results.md#장애와-복구를-같은-사건-번호로-알리기)


Kafka 완료 발송 이력 정리는 기본 꺼져 있습니다. `KAFKA_RETENTION_ENABLED=true`, `KAFKA_RETENTION_DRY_RUN=true`로 먼저 후보만 기록합니다. 실제 삭제는 dry-run을 false로 설정해야 합니다. `KAFKA_RETENTION_DAYS`는 기본 30(7~3650)이며 60초마다 최대 100건을 처리합니다. 관리자 `/admin/kafka/retention`에서 조회할 수 있습니다. 중단은 retention-enabled=false 후 재시작입니다. [보호 대상과 한계](../performance-ha/kafka-order-results.md#오래된-발송-이력만-작게-정리하기)


Disruptor는 서버 설치 없이 Gradle 의존성으로 사용합니다. IntelliJ 환경 변수에 `TRADING_QUEUE_TYPE=disruptor`, `TRADING_QUEUE_CAPACITY=1024`를 함께 넣고 앱을 재시작합니다. 기본 array의 1000은 Disruptor에서 허용하지 않습니다. 되돌릴 때는 정상 종료 후 queue-type=array로 바꾸세요. [원리와 한계](../performance-ha/disruptor-command-queue.md)


큐 전달 비교는 JDK25 JAVA_HOME 설정 후 `python3 dev/performance/queue_compare.py`로 실행합니다. DB·추가 서버 설치 없이 별도 JVM 12회를 순차 실행하며 결과는 build/reports/queue-comparison 아래에 저장합니다. 다른 Gradle 실행과 겹치지 마세요. [구간·누락·결과 해석](../performance-ha/queue-comparison.md)

실제 거래 할당 조사는 JDK25와 Docker 준비 후 `python3 dev/performance/trading_allocation.py`로 실행합니다. 별도 JFR 설치는 필요 없습니다. 새 임시 PostgreSQL만 만들고 삭제하며 기존 앱은 건드리지 않습니다. 보고서와 JFR은 build/reports/trading-allocation에 저장되고 재실행 시 덮어씁니다. 다른 Gradle 실행과 겹치지 마세요. [해석·실행·한계](../performance-ha/trading-allocation.md)

로그 순번 필터만 비교하려면 JDK25에서 `./gradlew traceFilterAllocation`을 실행합니다. Docker나 추가 설치는 필요 없으며 결과는 build/reports/trace-filter/allocation.json에 저장됩니다. 재실행 시 덮어쓰며 다른 Gradle 실행과 겹치지 마세요. [측정 범위](../performance-ha/logging-allocation.md)


주문장 기록 재생 실습은 JDK25와 Docker 준비 후 `python3 dev/recovery/order_replay.py`로 실행합니다. 새 임시 DB만 사용·삭제합니다. 개발 앱에는 V31과 `TRADING_INITIALIZE_REPLAY_SNAPSHOT=true`로 최초 기준점을 만들 수 있으며 관리자 ORDER_READ 권한으로 `/admin/order-replay` JSON을 조회합니다. 옵션은 생성만 제어하므로 이미 기준점이 있으면 false로 바꿔도 기록을 계속합니다. 안전한 교체 API를 추가했으며 자동 교체·이력 정리는 후속이므로 우선 임시 DB에서 실습하세요. [범위·한도·검증](../performance-ha/order-replay.md)

V32 적용 후 OPERATOR·SUPERADMIN의 REPLAY_SNAPSHOT_WRITE 권한으로 POST `/admin/order-replay/snapshot`을 요청할 수 있습니다. 관리자 세션·CSRF가 필요하며 기준 순번·요청 번호·이유를 함께 보냅니다. 기존 격리 실습 도구에 교체·경합·롤백·권한 검증이 포함됩니다. [요청 예시와 제한](../performance-ha/snapshot-rotation.md)


V33은 기준점 복구 증거 테이블을 추가합니다. 기존 서비스 설치 구성은 동일합니다. 최신 앱을 재시작하면 마이그레이션이 적용되며, 관리자 세션·CSRF·REPLAY_SNAPSHOT_WRITE 권한으로 POST `/admin/order-replay/snapshot/restore`를 사용할 수 있습니다. [필수 순번·요청 예시·실패 시 행동](../performance-ha/snapshot-restoration.md). 실제 실행 앱 재시작은 이번 격리 검증에 포함하지 않았습니다.


최신 앱 재시작 후 관리자 메뉴의 **기준점 비교·복구** 또는 `https://localhost:18443/admin/replay`에서 보관본 선택·비교·복구 이력을 확인합니다. 기존 Thymeleaf를 사용하므로 추가 설치는 없습니다. [화면 순서와 오류 안내](../performance-ha/snapshot-admin-page.md).


V34 매칭 입력 진단은 추가 서비스 없이 동작합니다. 기본 `TRADING_RECORD_MATCHING_REPLAY=false`이며 작은 진단 환경에서만true로 켭니다. 기록 비용과 실패 시 금융 롤백을 이해한 뒤 사용하세요. [설정·조회·중단 안내](../performance-ha/matching-input-replay.md).


추가 설치 없이 최신 앱에서 `https://localhost:18443/admin/replay/matching`으로 최대100개 순번의 매칭 입력을 검사할 수 있습니다. 기존 기록 설정은 그대로이며, 조회만 할 때는 켤 필요가 없습니다. [사용법과 한도](../performance-ha/matching-range-replay.md).


같은 매칭 검사 화면의 **연속 재생** 체크로 상태를 이어 검사합니다. 추가 설치·마이그레이션 없이 최신 앱 재시작이 필요합니다. [지원 범위와 중단 결과](../performance-ha/matching-chain-replay.md).


V35가 활성 주문 취소 입력 테이블을 추가합니다. 기존 `TRADING_RECORD_MATCHING_REPLAY` 옵션을 공유하며 최신 앱 재시작이 필요합니다. 별도 설치는 없습니다. [취소 연속 검사 안내](../performance-ha/matching-cancel-replay.md).


V36은 주문장 불변 기록 테이블을 추가합니다. 기존 기록 옵션과 관리자 연속 재생 화면을 그대로 사용하며 최신 앱 재시작이 필요합니다. [거절/재취소 지원 범위와 전체 활성 주문 한도](../performance-ha/matching-no-change-replay.md).


## 금융 재생·복구 실습 환경

새 외부 서비스 설치는 없습니다. 기존 PostgreSQL·관리자 로그인을 사용합니다.
V37·V38은 새 앱 실행 시 적용됩니다. 금융 기준점은 자동 생성하지 않습니다.
작은 실습 DB에서 최고 관리자로 /admin/replay/financial을 열어 기준점을 만들면 이후 기록이 시작됩니다.

실제 복구는 모든 거래 엔진·외부 입출금 작업자를 정상 종료하고,
TRADING_ENGINE_ENABLED=false인 정비용 앱에서 실행합니다.
복구 후 비교·대사를 확인하고 정비 앱을 종료한 뒤 기존 엔진 설정으로 돌아갑니다.
사용 중인 DB를 고의로 훼손하지 말고 격리 검증 도구를 사용하세요.
소스에서 python3 dev/recovery/order_replay.py를 실행하면 자신이 만든 임시 DB만 정리합니다.

전체 단계와 크기 제한은 [금융 복구 실습](../performance-ha/financial-replay.md)을 참고하세요.
이번 작업은 실행 중인 로컬 앱을 재시작하거나 사용자 DB에 기준점을 생성하지 않았습니다.


## 5단계 파일 보관과 정비 앱

새 V39 마이그레이션과 FINANCIAL_ARCHIVE_DIRECTORY 설정을 추가했습니다.
기본 경로는 소스 실행 위치의 dev/runtime/financial-archives입니다.
다른 디렉터리에서 앱을 실행할 때도 같은 보관본을 찾으려면 절대 경로를 지정하세요.
파일에는 금융 데이터가 있으므로 앱 계정만 접근할 수 있는 보관 위치를 사용합니다.

관리자 /admin/replay/financial에 파일 보관·기준점 교체·DB 기록 정리·파일 기준점 복구를 추가했습니다.
모든 거래 엔진과 입출금 작업자를 멈춘 뒤 정비 앱에서 실행합니다.
읽기 ORDER_READ, 쓰기 FINANCIAL_RECOVERY_WRITE(기본 SUPERADMIN), CSRF 보호가 필요합니다.
새 DB 복원 실습은 python3 dev/recovery/backup_restore.py로 실행하며 파일도 별도 폴더에 복사해 사용합니다.
[준비·실행·고장 시 행동·종료](../performance-ha/stage5-completion.md).


## 담당·대기 엔진 실습

HAProxy는 고객 대신 접속할 서버를 고르는 작은 프로그램입니다. IntelliJ에는 앱 실행 설정을 두 개 만듭니다.
먼저 자동 격리 실험을 권합니다. 실제 개발 잔고나 지갑을 건드리지 않고 강제 종료를 재현합니다.

### 준비와 자동 검증

JDK 25, Docker Desktop, Python 3을 준비합니다. 소스 저장소 루트에서 실행합니다.

```sh
docker pull postgres:18.1
docker pull haproxy:3.2-alpine
python3 dev/recovery/order_replay.py
```

Docker 연결 주소가 별도인 Mac에서는 기존 안내의 DOCKER_HOST를 사용합니다.
공개 이미지 다운로드에서 기존 Docker 로그인 오류가 나면 로그인 상태를 확인합니다.
계정 설정을 바꾸지 않고 공개 미러를 사용하는 대안은 다음과 같습니다.

```sh
docker pull mirror.gcr.io/library/haproxy:3.2-alpine
docker tag mirror.gcr.io/library/haproxy:3.2-alpine haproxy:3.2-alpine
```

결과는 `build/reports/tests/databaseTest/index.html`에 저장됩니다.
종료하면 임시 DB·프록시 컨테이너와 자식 JVM을 정리합니다.
이 실습은 고객 인증 주문 API 전체 검사가 아닙니다. 시험 파일로 엔진에 주문을 넣고
진짜 HTTP 준비 상태와 프록시의 공개 시장 조회 연결을 검사합니다.

### IntelliJ에서 두 앱 보기

기존 앱 실행 설정을 복사하여 `Titan-A`, `Titan-B`로 이름을 바꿉니다.
**평소 쓰는 개발 DB와 분리한 실습 DB**에 기존 방식으로 마이그레이션·시험 계정·시장·잔고를 준비합니다.
A/B는 같은 실습 DB와 수수료 계정 ID를 사용합니다. HA가 꺼진 세 번째 앱을 이 DB에 같이 연결하지 않습니다.

| 환경 변수 | A | B |
|---|---|---|
| TRADING_ENGINE_ENABLED | true | true |
| TRADING_HA_ENABLED | true | true |
| TRADING_HA_POLL_MILLIS | 1000 | 1000 |
| SERVER_PORT | 18481 | 18482 |
| SERVER_ADDRESS | 0.0.0.0 | 0.0.0.0 |
| SERVER_SSL_ENABLED | false | false |
| DB_URL / DB_USER / DB_PASSWORD | 실습 DB 설정 | A와 같음 |
| TITAN_TRADING_FEE_ACCOUNT_ID | 실습 수수료 계정 UUID | A와 같음 |

로컬 HAProxy가 호스트 앱에 연결하려고 0.0.0.0을 사용합니다. 신뢰하는 로컬 개발망에서만 사용하고
실제 운영에서는 내부 네트워크 접근 제어와 TLS를 별도 구성합니다. 프록시 포트는 127.0.0.1에만 노출합니다.
기존 HTTPS 실행 인수를 복사했다면 SSL 설정을 확인하세요. 이번 프록시의 뒷단은 HTTP입니다.
추가 외부 작업자는 기본 false를 유지합니다. 사용자 인증 API를 함께 사용하려면 두 앱의 issuer/JWK/audience를
같게 구성해야 합니다. 인증을 끈 상태가 주문 API 사용 허용을 의미하지는 않습니다.

A/B를 켜고 소스 루트에서 프록시를 실행합니다.

```sh
docker compose -p titan-ha-local -f dev/ha/compose.yml up -d
curl -i http://localhost:18480/v1/markets
curl -i http://localhost:18481/actuator/health/readiness
curl -i http://localhost:18482/actuator/health/readiness
```

프록시는 18480과 예비 18483 두 주소로 실행됩니다. 하나가 꺼지면 다른 주소를 사용합니다. 단일 URL 전환은 별도입니다.
담당자는 200, 대기자는 503입니다. 프록시 응답의 X-Titan-Node가 연결된 앱을 알려줍니다.
처음에는 상태 확인이 끝나지 않아 잠시 503일 수 있습니다.
담당 앱을 종료하면 대기 앱이 DB 복구를 마친 뒤 200이 됩니다. 연결이 바뀌기까지 잠시 실패할 수 있습니다.
고객 주문은 같은 요청 번호로 결과를 확인합니다. 새 번호로 무조건 다시 보내지 않습니다.

관리자 로그인을 켠 구성에서는 ORDER_READ 권한으로 `/admin/engine/failover` JSON을 볼 수 있습니다.
서버가 바뀌면 관리자 로그인이 다시 필요할 수 있습니다.

### 종료와 원래 구성

A/B를 모두 종료합니다. 한 앱만 종료하면 다른 앱이 업무를 이어갑니다.

```sh
docker compose -p titan-ha-local -f dev/ha/compose.yml down
```

TRADING_HA_ENABLED=false로 돌리고 기존 단일 앱 설정을 사용합니다.
DB 복구 정비 때도 모든 HA 앱부터 종료합니다. DB를 삭제해서 원래대로 돌아가는 방식은 사용하지 않습니다.
[원리·실패 상황·검증 범위](../performance-ha/engine-failover.md).


## 6단계 인프라 실습

앱만 두 개 띄우는 것에서 더 나아가 장부(DB), 전광판(Redis), 전달함(Kafka)의 장애도 실습합니다.
소스 루트에서 실행합니다.

```sh
python3 dev/ha/infrastructure/verify.py
```

JDK 25/JAVA_HOME, Python 3, Docker가 필요합니다. postgres:18.1, Redis 8.2.3,
Kafka 4.1.1, HAProxy 3.2-alpine 이미지를 준비합니다. 정확한 이미지 이름은 소스의
`dev/ha/infrastructure/README.md`에 있습니다.
PostgreSQL → Redis → Kafka → 앱·DB 검증 → 빌드 순서로 진행하고 생성한 컨테이너만 종료합니다.
`--section postgres`, `redis`, `kafka`, `exchange`로 나눠 실행할 수 있습니다.
실습 로그·JSON 결과는 `dev/runtime/ha-infrastructure`, DB 상세 결과는 `build/reports/tests/databaseTest`입니다.
실습이 끝나면 임시 클러스터는 사라집니다. 기존 개발 환경은 그대로입니다.

### IntelliJ에서 별도 클러스터 연결을 사용할 때

별도 클러스터를 이미 준비한 경우에만 실행 설정의 Active profiles에 `ha-infrastructure`를 추가합니다.
기존 프로필을 사용 중이면 지우지 말고 함께 지정합니다.

| 환경 변수 | 예시와 의미 |
|---|---|
| HA_DB_URL | `jdbc:postgresql://db-a:5432,db-b:5432/titan?targetServerType=primary&hostRecheckSeconds=1&connectTimeout=3&socketTimeout=10` |
| HA_REDIS_MASTER | `titan-cache`: Sentinel이 감시하는 주 노드 그룹 이름 |
| HA_REDIS_SENTINELS | `sentinel-a:26379,sentinel-b:26379,sentinel-c:26379` |
| HA_KAFKA_BOOTSTRAP | `broker-a:9092,broker-b:9092,broker-c:9092` |

위 호스트 이름은 예시입니다. 앱에서 실제로 접속 가능한 주소로 바꿉니다.
DB_USER/DB_PASSWORD, 앱의 엔진·HA 활성화 옵션은 기존 안내대로 유지합니다.
캐시와 Kafka 기능은 기존 MARKET_REDIS_ENABLED/KAFKA_ENABLED로 별도 활성화합니다.
인증서·서비스 인증은 실제 환경 정책에 맞춰 별도 설정합니다.
프로필은 DB 승격기나 클러스터 설치기가 아닙니다. 잘못된 DB 승격을 연결 URL로 해결할 수 없습니다.
Docker 내부 Sentinel이 알려준 IP는 호스트 IntelliJ에서 접근하지 못할 수 있습니다.
실습은 내부 네트워크의 클라이언트를 사용하며, 운영 연결은 서비스가 광고하는 주소까지 라우팅되어야 합니다.
원래 구성으로 돌아갈 때는 추가한 프로필과 HA_* 환경 변수만 제거합니다. DB 데이터는 지우지 않습니다.

[숫자로 설명하는 6단계와 검증 범위](../performance-ha/stage6-completion.md).


## 6단계 통합 클러스터와 Keepalived

기존 단독 서비스와 별도로 제품 앱 두 개·복제 DB·Redis Sentinel·Kafka·단일 VIP를 함께 실행합니다.
JDK 25, Python 3, Docker, OpenSSL과 Docker 메모리 8GiB 이상을 준비합니다.
추가 실행 이미지는 eclipse-temurin:25-jre, 추가 패키지는 라우터 이미지 안의 Keepalived입니다.
Mac에 Keepalived를 설치하거나 호스트 네트워크를 바꾸지 않습니다.

```sh
./gradlew bootJar
docker pull mirror.gcr.io/library/eclipse-temurin:25-jre
docker build -t titan-ha-router:local dev/ha/cluster/router
python3 dev/ha/cluster/verify.py
```

[켜 두고 주문하기·종료·초보자 설명](../performance-ha/integrated-ha.md).
IntelliJ에서 코드를 고친 뒤 bootJar를 다시 만들고 클러스터를 새로 시작하면 변경이 적용됩니다.
Docker 내부 DNS와 VIP를 사용하므로 IntelliJ에서 앱 하나만 실행해 이 주소들로 연결하지 않습니다.
기존 IntelliJ 단독 실행 구성은 그대로 유지됩니다. 통합 클러스터는 별도 내부망이며 호스트 포트를 공개하지 않습니다.


## 7단계 Rust 비교 환경

이 설치는 실제 금융 서버를 Rust로 바꾸기 위한 설치가 아닙니다.
Java와 Rust로 같은 작은 계산을 해 보는 별도 실습입니다.

1. 기존 JDK 25의 JAVA_HOME과 Python 3을 준비합니다.
2. [Rust 공식 설치](https://www.rust-lang.org/tools/install)에서 해당 OS의 rustup을 설치합니다.
3. rustup toolchain install 1.90.0 --profile minimal을 실행합니다.
4. macOS는 Xcode Command Line Tools, Linux는 C 링커/빌드 도구,
   Windows는 MSVC용 Visual Studio C++ Build Tools를 준비합니다.
5. 소스 루트에서 python3 dev/rust/run.py를 실행합니다.

현재 개발 Mac에는 시스템 PATH를 바꾸지 않고 소스의 dev/runtime/rust 아래에 도구를 설치했습니다.
run.py는 이 로컬 도구가 있으면 사용하고 없으면 PATH의 Cargo를 사용합니다.
Gradle의 rustVerify를 직접 실행할 때는 Cargo가 PATH에 있어야 합니다.
결과는 build/reports/rust-comparison/summary.json과 GC/JVM별 CSV입니다.

실제 검증 플랫폼은 macOS Apple Silicon입니다. Linux/Windows는 빌드 절차만 제공하며 미검증입니다.
라이브러리는 OS와 CPU에 맞게 다시 빌드합니다. Mac dylib을 Linux so나 Windows dll로 이름만 바꾸면 안 됩니다.
[초보자 교육·계약·결과](../performance-ha/stage7-rust.md).


## 8단계 모의 파트너 실습

다른 회사의 주문 창구와 결과 통지를 로컬에서 확인합니다. 기존 서비스에 필수로 켜지는 기능은 아닙니다.
JDK 25·Python 3·Docker·OpenSSL 3을 사용하며 별도 Python 패키지를 설치하지 않습니다.
소스 루트에서 `python3 dev/partner/verify.py`를 실행하면 임시 PostgreSQL 18.1을 만들고 검증 후 제거합니다.
`python3 dev/partner/test_receiver.py`는 로컬 HTTPS 수신기와 SQLite 중복 기록의 재시작을 확인합니다.
수동 수신기는 localhost:18446을 사용합니다. 기존 서비스 포트와 충돌하면 --port로 바꿉니다.
관리자는 `https://localhost:18443/admin/partners/ui`에서 회사와 키를 관리합니다.
API/발송은 PARTNER_API_ENABLED, PARTNER_CALLBACKS_ENABLED로 각각 활성화합니다.
콜백 호스트·비밀 키 ID/값·작업자 수는 PARTNER_CALLBACK_HOSTS, PARTNER_CALLBACK_SECRETS, PARTNER_CALLBACK_WORKERS입니다.
설정 예·인증서 만들기·신뢰 저장소·준비/실행/종료는 소스의 `dev/partner/README.md`를 그대로 따라 하세요.
비밀 키는 dev/runtime 아래에만 보관하고 Git에 넣지 않습니다. API 키는 발급 때 한 번만 보입니다.
수신기 종료는 Ctrl+C, 앱은 추가 환경 변수와 JVM 신뢰 저장소 옵션을 제거하고 재시작하면 기본 비활성 상태로 돌아갑니다.
[초보자용 업무 설명](../performance-ha/stage8-partner-api.md). 실제 회사나 운영 자산을 연결하지 않습니다.


## 9단계 모의 금융기관 정산

예를 들어 회사가 가진 1,000 중 100을 보내고 수수료가 1이면, 먼저 101을 따로 잡아 둡니다.
금융기관의 확실한 지급 기록을 받은 뒤에만 그 금액을 지급 완료로 바꿉니다.
통신이 끊기면 같은 번호로 조회합니다. 새 번호로 다시 보내지 않습니다.

자동 실습은 소스 루트에서 다음과 같이 실행합니다.

```sh
PARTNER_TEST_FILTER='*Settlement*DatabaseTest' python3 dev/partner/verify.py
```

임시 PostgreSQL과 실제 HTTPS Python 모의 금융기관을 사용합니다. 실행기가 만든 자원만 정리합니다.
직접 켜 두는 금융기관은 https://localhost:18447, 관리자 화면은 https://localhost:18443/admin/settlements/ui입니다.
PARTNER_API_ENABLED, SETTLEMENT_API_ENABLED, SETTLEMENT_WORKER_ENABLED를 켜고,
SETTLEMENT_PROVIDER_URL/KEY_ID/SECRET와 SETTLEMENT_SYSTEM_ACTOR_ID를 설정합니다.
TRANSFER_CLEARING_ACCOUNT_ID와 TITAN_TRADING_FEE_ACCOUNT_ID에는 기존 활성 계정을 사용합니다.
작업자 수 SETTLEMENT_WORKERS는 1~4입니다. 회사당 미지급 예약 건수 한도는 SETTLEMENT_MAX_PENDING_PER_PARTNER이며 기본 1,000건입니다.
인증서 만들기부터 신청·승인·장애 모드·종료까지의 정확한 명령은 소스 dev/settlement/README.md에 있습니다.

기존 주문 키에는 정산 권한이 없습니다. 파트너 관리 화면에서 별도 정산 권한 키를 발급합니다.
관리자 계약/승인에는 SETTLEMENT_MANAGE 권한이 필요합니다. API 키만으로 관리자 승인을 대신하지 못합니다.
종료할 때 모의 금융기관은 Ctrl+C, 앱은 추가 설정을 제거하고 재시작합니다. 금융 기록을 자동 삭제하지 않습니다.
[용어·돈의 흐름·코드·한계](../performance-ha/stage9-settlement.md). 실제 은행이나 운영 자산의 연결을 완료한 것은 아닙니다.

## Ramp 모의 기관 추가

기존 Python 3의 표준 라이브러리(HTTPS·SQLite)를 사용합니다. 별도 pip 설치는 필요 없습니다. 모의 기관 기본 포트는 HTTPS 18448입니다. 기존 T+0 기관 포트와 다릅니다. 앱의 Ramp API·작업자는 기본적으로 꺼져 있습니다.

IntelliJ 실행 구성에는 RAMP_API_ENABLED, RAMP_WORKER_ENABLED, RAMP_PROVIDER_URL, RAMP_PROVIDER_KEY_ID, RAMP_PROVIDER_SECRET, RAMP_SYSTEM_ACTOR_ID를 준비하고 로컬 인증서 신뢰 설정을 적용합니다. 관리자에서 공급자 계정·모의 가격·수수료·원입금처·수취처를 설정합니다. 공급자 잔고가 없으면 견적을 수락할 수 없습니다.

[인증서 생성 → 기관 실행 → IDE 설정 → 계약/키 → 견적 수락 → 종료 명령](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ramp/README.md)을 순서대로 따르세요. 기관 종료 전 앱 작업자를 먼저 멈춥니다. 재시작 실습에서는 기관 SQLite 파일을 보존합니다. 인증서·비밀값·실행 DB는 커밋하지 않습니다. 신규 IDE 설치나 실제 금융기관 연결을 이번 기능 검증에 포함하지 않습니다.

## 증설·저장 용량 점검

기존 관리자에서 `/admin/capacity`를 엽니다. ORDER_READ 권한이 필요합니다. 추가 서비스 설치는 없습니다. 카탈로그 관측과 미래 가정 계산을 구분합니다. [쉬운 순서·계산·증설 절차](../performance-ha/scale-completion.md). 로컬 재현은 소스에서 `python3 dev/scale/verify.py`이며 JDK25·Python3·Docker/PostgreSQL18.1을 사용합니다. 기존 개발 DB와 별도 임시 DB만 생성·정리합니다.


## 모의 심사 기능 실행 옵션
추가 설치 도구는 없습니다. 앱 환경 변수 COMPLIANCE_ENABLED=true로 켜며 기본 false입니다. 모든 금융 처리 앱에 동일하게 적용하고 재시작합니다. DB 풀은 별도 심사 트랜잭션을 위한 여유 연결이 필요하므로 1로 설정하지 않습니다. `/admin/compliance`에서 서로 다른 두 관리자가 자료 준비와 승인을 수행합니다. [상세 순서](../performance-ha/vasp-security.md)를 참고하세요. 실제 개인정보·개인키를 입력하지 않습니다.


## 출금 허용 주소와 OTP
추가 서버 설치는 없습니다. 소스 루트에서 `python3 dev/withdrawal-security/configure.py`를 실행하면 Git 제외 경로에 로컬 암호화 키와 활성화 설정이 생깁니다. `dev/start.sh`의 다음 실행부터 읽습니다. IntelliJ 직접 실행은 같은 파일의 값을 환경 변수에 설정합니다. 키는 재시작할 때 새로 만들지 않습니다. [쉬운 설정·사용 순서](../performance-ha/withdrawal-address-security.md)를 참고하세요. 기존 실행 앱은 자동 전환되지 않습니다.

기존 인증 서버에서는 `python3 dev/customer_web_setup.py`로 OTP 등록에 필요한 실제 로그인 시각 전달 설정을 갱신하고 다시 로그인합니다. 서버가 잠시 재시작되지만 기존 계정은 유지됩니다. 실행 앱 검사는 `python3 dev/withdrawal-security/live_smoke.py`이며 seller 모의 계정에 OTP가 등록된 상태로 남습니다. [사용 순서와 비밀 파일 보관](../performance-ha/withdrawal-address-security.md)을 확인하세요.

## 공통화 적용 중 확인한 개발 인증서 만료

2026-11-11 재시작 시 개발 HTTPS 인증서 만료가 확인되어 기존 인증서/키 저장소를 Git 제외 폴더에 백업하고 인증서를 갱신했습니다. 기존 로컬 개인키로 새30일 인증서를 만들고 Java 서버/신뢰 저장소를 다시 생성한 뒤 Keycloak을 재시작합니다. 거래 DB와 OTP 암호화 키는 그대로 둡니다. 재현 명령은 소스 `dev/README.md`의 인증서 갱신 절차를 따르세요. 브라우저는 새 인증서를 별도로 확인할 수 있습니다.


## 선택 기능: 고객 분석
ClickHouse 25.8 LTS는 dev/analytics/compose.yml의 Docker 컨테이너로 실행합니다. 포트는 localhost:18123입니다.
Kafka Streams는 별도 서버 설치가 아니라 Java 의존성입니다. JDK 25로 빌드하고 분석 JAR는 Java 21 대상으로 컴파일합니다.
IntelliJ에서 Gradle 새로고침 후 7개 하위 모듈을 확인하세요. AnalyticsExample 인수로 streams/sink를 각각 실행합니다.
Run Configuration에서 환경변수를 주입하되 공유 설정에 비밀값을 저장하지 마세요.
[준비·실행·화면·종료 순서](../performance-ha/customer-analytics.md).


## 5년치 월별 파티션 준비

11월 체결을 INSERT INTO exchange.trades로 저장하면 DB가 11월 하위 파티션에 넣습니다. SELECT FROM exchange.trades는 연결된 하위 파티션의 데이터를 함께 조회합니다. 이름 규칙 때문이 아니라 PARTITION OF로 DB에 연결했기 때문입니다. 애플리케이션은 월별 테이블 이름을 만들지 않습니다. 저장 시각의 밀리초는 그대로 남습니다.

개발 앱 시작 시 기준 연도 1월부터 5개 연도 전체, 60개월을 준비합니다. 기본 기준은 현재 UTC 연도이며 PARTITION_START_YEAR=2026처럼 실행 환경변수로 고정할 수 있습니다. 2026년 기준은 2026년 1월~2030년 12월이고 2031-01-01은 마지막 파티션의 제외 경계입니다. 6개 부모 각각 60개이므로 총 360개입니다. 기존 기간 밖의 파티션을 지우지는 않습니다.

처음 한 번 생성한 파티션은 앱을 꺼도 DB에 남습니다. 같은 기준으로 다시 실행하면 기존 것을 재사용합니다. 매달 사람이 DDL을 작성할 필요가 없습니다. 이 동작은 5년 자동 삭제나 운영 정기 스케줄러가 아닙니다. 준비 범위가 끝나기 전에 다음 기간을 관리 SQL로 추가하고, 과거 복구는 필요한 기간을 별도로 준비합니다.

수동 관리 SQL은 db/operations/create_partitions.sql이며 start_month=2026-01-01, month_count=60으로 실행합니다. 관리 연결에서 수행하며 잠금을 5초 넘게 기다리면 전체 생성 작업을 롤백합니다. 원인을 확인한 뒤 같은 명령으로 재시도합니다. 거래 데이터나 기존 파티션은 삭제하지 않습니다.


## V46 이후 DB 실행

일반 통합 실행은 PostgreSQL2GiB/CPU2개 튜닝 프로필을 사용합니다. 앱은 titan_local_app으로 실행하며 관리 계정은 migration/seed에만 씁니다. 비밀은 dev/runtime/postgres-app.json에 보존합니다. 관리자 /admin/capacity에서 참조 점검 상태를 확인하고, 대량 적재 뒤 bash dev/postgres/maintain.sh로 부모 통계와 SQL 관측을 확인합니다. [원리와 전후 측정](../performance-ha/database-no-fk-tuning.md).


## 대용량 조회 DB

full 또는 --with data를 선택하면 PostgreSQL 읽기 복제본(55440)과 고객 이력 샤드 두 대(55441/55442)를 자동 준비합니다. 별도 설치 명령은 없습니다. full은 Docker 가용 메모리 14GiB 이상을 요구하며 16GB 이상 설정을 권장합니다. [쉽게 읽는 설명](../../learning/database-large-data.txt)과 [운영 명령](../performance-ha/large-data.md)을 보세요. 종료는 기존 dev/env.sh stop --profile full이며 자료 볼륨은 보존합니다.
