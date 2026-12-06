# 컴퓨터 이사: DB·지갑·분석 결과를 함께 옮기기

작성: 2026-12-04. 대상은 Titan의 **로컬 개발 데이터**입니다.
문서만 작성했으며 기존 데이터 백업·서비스 중단·새 PC 복원은 이번 작업에서 실행하지 않았습니다.

## 1. 먼저 이해할 것: 설계도와 살림은 다릅니다

Git으로 받는 코드는 집의 설계도입니다. DB, 지갑, 분석 결과는 그 집에 들어 있는 살림입니다.
Git clone만 하면 프로그램은 다시 만들 수 있지만, 어제 만든 주문과 지갑·분석 결과는 따라오지 않습니다.

이번 방법은 “쓰는 프로그램을 모두 멈춘 다음, 관련 저장소를 한 묶음으로 복사”하는 방식입니다.
백업 도중 새 주문·출금·분석을 실행하면 서로 다른 시점의 자료가 섞일 수 있습니다.
복원이 확인될 때까지 기존 PC와 백업 원본을 보존합니다. 두 PC를 동시에 업무 처리에 사용하지 않습니다.

**적용 조건:** 기존·새 PC 모두 같은 CPU 계열의 Docker Linux 환경이고, 같은 소스 커밋과 같은 서비스 이미지 버전을 사용합니다. Apple Silicon Mac → Apple Silicon Mac이 대표 예입니다.
Intel↔Apple Silicon, DB 버전 변경, Windows/Linux로 이전은 이 파일 복사 절차를 그대로 적용하지 않습니다. 10절의 별도 이전 방법을 따릅니다.

## 2. 무엇을 챙겨야 하나요?

| 데이터 | 현재 위치 | 빠뜨리면 생기는 일 |
|---|---|---|
| 주문·체결·잔고·원장 | titan-demo_demo-postgres 볼륨 | 거래 기록을 잃음 |
| 오래된 월별 금융 이력 | titan-demo_history-cold 볼륨 | DB만 복원해도 일부 테이블 파일이 없음 |
| 조회용 복제 DB·보관 이력 | titan-data_replica, titan-data_replica-cold | 조회 복제본 불완전 |
| 고객별 이력 샤드 | titan-data_shard0, titan-data_shard1 | 분산 조회 자료 누락 |
| 로그인 사용자·인증 상태 | titan-demo_demo-keycloak | 로그인 계정과 업무 사용자가 어긋날 수 있음 |
| Kafka 사건·소비 위치 | titan-demo_demo-kafka | 처리 위치나 분석 재생 자료를 잃음 |
| ClickHouse 분석 데이터 | titan-analytics_analytics-data | 저장한 분석 결과 누락 |
| Rust 작업·결과 SQLite | titan-rust-analytics_state | 작업 목록·완료 결과 누락 |
| Rust 입력 사본 | titan-rust-analytics_snapshots | 작업은 보여도 재실행할 입력이 없음 |
| Rust 원본 CSV/Parquet | applications/rust-analytics/data | 새 분석 요청에 사용할 원본 없음 |
| Bitcoin 지갑·로컬 체인 | dev/runtime/bitcoin-regtest | 주소·키·블록·출금 기록 누락 |
| 설정·인증서·분석 키·Streams 상태 | dev/runtime 전체 | 암호·계정·처리 위치가 데이터와 불일치 |

볼륨은 Docker가 보관하는 전용 폴더입니다. Finder에서 소스 폴더만 복사하면 볼륨은 따라오지 않습니다.
Redis는 현재 일반 개발 구성에서 영구 저장을 사용하지 않는 캐시라 새로 채웁니다.
Rust 빌드 캐시와 컨테이너 임시 계산 파일은 결과 저장소가 아니므로 다시 만듭니다.

**Kibana의 과거 검색 인덱스는 이 목록에 포함하지 않습니다.** Elasticsearch 데이터 폴더를 tar로 복사하는 것은 지원되는 복원 방법이 아닙니다. 과거 검색 결과까지 필요하면 별도의 Elasticsearch Snapshot/Restore를 준비해야 합니다. runtime에 보관된 원본 로그와 검색 인덱스는 서로 다릅니다. 현재 설정에는 그 스냅샷 저장소가 준비되어 있지 않습니다.

HA 별도 실습, 사용자 추가 볼륨, 외부 저장소는 이 표의 기본 구성에 포함되지 않습니다. 컨테이너 mount 목록을 확인해 추가 대상이 있는지 먼저 점검하세요. 다른 프로젝트의 볼륨은 옮기거나 삭제하지 않습니다.

## 3. 이사 전 기록하기

기존 PC에서 소스 루트로 이동합니다. 아래 명령은 읽기 확인입니다.

```sh
git status --short
git rev-parse HEAD
git -C titan-exchange-docs rev-parse HEAD
docker info --format '{{.Architecture}}'
docker ps -a --format '{{.Names}}  {{.Status}}'
docker volume ls --format '{{.Name}}'
```

미커밋 코드가 있다면 별도로 보존합니다. 자동으로 reset하거나 버리지 않습니다.
각 대상 컨테이너의 이미지와 mount 위치를 확인할 때는 다음처럼 필요한 항목만 출력합니다. 전체 inspect에는 비밀 환경변수가 들어갈 수 있습니다.

```sh
docker inspect titan-demo-postgres-1 --format '{{.Config.Image}} {{.Image}} {{json .Mounts}}'
docker inspect titan-rust-analytics-api-1 --format '{{.Config.Image}} {{.Image}} {{json .Mounts}}'
```

표에 있는 다른 서비스도 같은 방법으로 확인하여 이미지 버전·digest를 기록합니다. 새 PC에서 태그가 같아도 digest가 달라지면 무작정 버전을 바꾸지 않습니다. Rust 로컬 이미지는 같은 커밋으로 다시 빌드합니다.

종료 전 기록할 기준값:
- 고객별 잔고, 미체결 주문, 마지막 체결 ID와 시각.
- Bitcoin getblockchaininfo의 blocks/bestblockhash, 지갑 getwalletinfo의 이름·잔고.
- ClickHouse 주요 분석의 건수·합계와 조회 조건/시각.
- Rust 완료 작업 ID 몇 개와 GET /v1/jobs/{id}/result 응답.
- Kafka/Streams/Sink의 오류 및 처리 지연. 대기 사건이 있으면 그 수와 상태도 기록.

기준값은 암호화된 백업 폴더에 보관하고 공개 Git에는 올리지 않습니다.
상태가 Restarting/Unhealthy이면 원인을 해결하거나 문제를 기록하고 복구 계획을 먼저 정합니다. 정상 결과를 확인하지 못했는데 정상 백업으로 표시하지 않습니다.

## 4. 기존 PC: 쓰기를 멈추기

새 요청을 중단하고 Rust 작업은 가급적 완료될 때까지 기다립니다. 오래 걸려 멈춰야 하면 작업 ID·상태를 기록합니다. Rust 재시작 시 실행 중 작업은 INTERRUPTED가 될 수 있습니다.

```sh
./dev/env.sh stop --profile full
(cd applications/rust-analytics && ./dev.sh stop)
```

Bitcoin이 실행 중인 경우에만 정상 종료합니다.

```sh
python3 dev/bitcoin_regtest.py stop
```

종료 RPC가 응답한 직후는 파일 정리가 아직 끝나지 않았을 수 있습니다. bitcoind 프로세스가 끝나고 debug.log의 종료 완료를 확인한 뒤 복사합니다. 노드가 처음부터 꺼져 있었다면 stop 오류를 이유로 새 노드를 만들지 않습니다.

IDE에서 직접 시작한 Java 앱, 수동 Streams/Sink, 분석 도구, Bitcoin·HA 실습 프로세스도 종료합니다. 통합 stop만으로 별도 실행한 모든 프로세스가 종료되는 것은 아닙니다.

Docker Desktop 자체는 켜 둡니다. 아래는 대상 볼륨을 사용하는 **실행 중 컨테이너가 없는지** 확인하는 예입니다.

```sh
docker ps --filter volume=titan-demo_demo-postgres --format '{{.Names}}'
```

아무 이름도 나오지 않아야 합니다. PostgreSQL은 정상 shutdown 로그까지 확인합니다. 이후 백업 완료까지 다시 시작하지 않습니다. `docker compose down -v`, `docker volume prune`은 데이터 삭제 명령이므로 사용하지 않습니다.

## 5. 기존 PC: 백업 파일 만들기

아래 작업은 Bash 터미널에서 순서대로 실행합니다. 실패하면 다음 단계로 넘어가지 않습니다.
백업에는 비밀번호와 지갑 키가 포함됩니다. **암호화된 외장 디스크 또는 암호화된 저장 공간** 안에 백업 폴더를 만드세요. tar.gz 자체는 암호화가 아닙니다. 이메일·대화 첨부·Git에 업로드하지 않습니다.

```sh
bash
set -euo pipefail
umask 077
# 아래 경로를 본인의 암호화된 디스크 경로로 바꿉니다.
export TITAN_BACKUP_DIR="/Volumes/EncryptedBackup/titan-move-2026-12-04"
mkdir "$TITAN_BACKUP_DIR"
git rev-parse HEAD > "$TITAN_BACKUP_DIR/source-commit.txt"
git -C titan-exchange-docs rev-parse HEAD > "$TITAN_BACKUP_DIR/docs-commit.txt"
docker info --format '{{.Architecture}}' > "$TITAN_BACKUP_DIR/docker-architecture.txt"
```

폴더가 이미 있으면 새 이름을 사용합니다. 기존 백업에 덧씌우지 않습니다. 원본 크기와 압축·복원 임시 공간을 감안한 디스크 여유가 필요합니다.

현재 기본 구성의 대상 목록을 저장합니다. 사용한 적 없는 서비스는 실제 볼륨도 없습니다. 그런 항목만 확인 후 목록에서 빼고, 제외한 이유를 기록하세요. “없으니 새 빈 볼륨 생성”으로 넘어가면 안 됩니다.

```sh
cat > "$TITAN_BACKUP_DIR/volumes.txt" <<'VOLUMES'
titan-demo_demo-postgres
titan-demo_history-cold
titan-demo_demo-keycloak
titan-demo_demo-kafka
titan-data_replica
titan-data_replica-cold
titan-data_shard0
titan-data_shard1
titan-analytics_analytics-data
titan-rust-analytics_state
titan-rust-analytics_snapshots
VOLUMES
```

복사 도우미는 DB를 실행하지 않고 정지된 볼륨의 파일만 읽습니다. 기존 볼륨 존재 여부와 실행 중 여부를 매번 검사합니다.

```sh
docker pull mirror.gcr.io/library/debian:bookworm-slim
while IFS= read -r volume; do
  docker volume inspect "$volume" >/dev/null
  test -z "$(docker ps -q --filter "volume=$volume")"
  docker run --rm --network none     --mount "type=volume,src=$volume,dst=/source,readonly"     --mount "type=bind,src=$TITAN_BACKUP_DIR,dst=/backup"     mirror.gcr.io/library/debian:bookworm-slim     tar --numeric-owner -czpf "/backup/$volume.tgz" -C /source .
done < "$TITAN_BACKUP_DIR/volumes.txt"
```

PostgreSQL의 원본·cold·복제본·샤드는 모두 멈춘 같은 작업 구간에서 복사합니다. 테이블 파일 일부만 골라 복사하지 않습니다. 권한·소유자·심볼릭 링크를 보존하며 `tar -h`로 링크를 따라가게 만들지 않습니다.

소스 폴더 안의 로컬 데이터도 함께 챙깁니다. PID와 소켓은 새 PC에서 다시 생성할 실행 흔적이므로 제외합니다. wallet 파일, SQLite WAL/SHM, Streams 상태·잠금 파일을 임의로 제외하지 않습니다.

```sh
tar -czpf "$TITAN_BACKUP_DIR/runtime.tgz"   --exclude='*.sock' --exclude='*.pid' -C dev runtime
tar -czpf "$TITAN_BACKUP_DIR/rust-input.tgz"   -C applications/rust-analytics data
```

macOS tar가 소켓을 건너뛰었다는 경고 외에 읽기 실패·파일 변경·공간 부족을 출력하면 중단하고 원인을 해결하세요. runtime에는 로그·옛 검증 파일도 있어 클 수 있습니다. 처음 이사에서는 키·지갑·설정을 임의로 골라 버리지 않는 편이 안전합니다.

마지막으로 압축 파일을 끝까지 읽고 SHA-256 목록을 만듭니다.

```sh
(cd "$TITAN_BACKUP_DIR" &&   for f in *.tgz; do gzip -t "$f"; tar -tzf "$f" >/dev/null; done &&   shasum -a 256 *.tgz *.txt > SHA256SUMS)
```

SHA-256은 복사 중 파일이 달라졌는지 확인하는 지문입니다. 해시가 같아도 DB 복원이 된다는 보장은 아니므로 마지막 실행 확인이 필요합니다.
암호화된 디스크를 안전하게 분리합니다. 기존 PC 자료는 지우지 않습니다.

## 6. 새 PC: 빈 환경만 준비하기

[처음 설치 안내](00-first-start.md)를 따라 Git·Docker·JDK 등을 준비합니다. **아직 `--start`, full up, 앱 실행을 하지 않습니다.** 먼저 복원해야 합니다.

소스·문서 두 저장소를 받고 백업의 커밋이 현재 브랜치에 포함되는지 확인합니다. 동일 버전으로 복원 검증하기 전에 최신 마이그레이션을 실행하지 않습니다. 커밋이 달라졌다면 임의 reset 대신 별도 작업 폴더에서 백업 당시 버전을 사용합니다.

```sh
bash dev/setup.sh --install
```

환경·CPU 계열과 이미지 버전을 기존 PC 기록에 맞춥니다. 기존 프로그램 바이너리는 CPU가 다르면 복사해서 실행하지 않습니다.
백업 디스크를 연결하고 새 터미널에 경로를 다시 지정합니다.

```sh
bash
set -euo pipefail
umask 077
export TITAN_BACKUP_DIR="/Volumes/EncryptedBackup/titan-move-2026-12-04"
(cd "$TITAN_BACKUP_DIR" && shasum -a 256 -c SHA256SUMS)
```

하나라도 FAILED이면 복원하지 말고 파일을 다시 옮깁니다.
이 문서의 복원 대상은 **데이터가 없는 새 PC·새 개발 환경**입니다. 이미 대상 이름의 볼륨이나 runtime이 있으면 덮어쓰지 않습니다. 먼저 그 환경을 별도로 백업하고 충돌 원인을 확인합니다.

## 7. 새 PC: 복원하기

소스 루트에서 실행합니다. 먼저 모든 대상이 비어 있는지 전체 검사한 뒤 볼륨을 만듭니다.

```sh
while IFS= read -r volume; do
  if docker volume inspect "$volume" >/dev/null 2>&1; then
    echo "이미 있는 볼륨입니다. 덮어쓰지 않습니다: $volume" >&2
    exit 1
  fi
done < "$TITAN_BACKUP_DIR/volumes.txt"

docker pull mirror.gcr.io/library/debian:bookworm-slim
while IFS= read -r volume; do
  project="${volume%%_*}"
  logical_name="${volume#*_}"
  docker volume create     --label "com.docker.compose.project=$project"     --label "com.docker.compose.volume=$logical_name" "$volume" >/dev/null
  docker run --rm --network none     --mount "type=volume,src=$volume,dst=/restore"     --mount "type=bind,src=$TITAN_BACKUP_DIR,dst=/backup,readonly"     mirror.gcr.io/library/debian:bookworm-slim     tar --numeric-owner -xzpf "/backup/$volume.tgz" -C /restore
done < "$TITAN_BACKUP_DIR/volumes.txt"
```

복원 도중 실패하면 어떤 볼륨까지 복원했는지 기록합니다. 다시 실행해서 중간 데이터를 섞거나 기존 볼륨을 자동 삭제하지 않습니다.
볼륨 안의 postgres UID나 Rust UID10001을 자신의 Mac 사용자 번호로 바꾸지 않습니다.

runtime이 이미 생성되어 있다면 **사용하지 않은 새 설정인지** 확인하고 이름을 바꿔 보존한 뒤 복원합니다. 예를 들어 `dev/runtime.before-move`로 옮깁니다. 기존 실제 데이터와 합치지 않습니다.
Rust의 Git 기본 data/demo도 별도 이름으로 보존한 후 백업 원본을 복원합니다.

```sh
test ! -e dev/runtime
tar -xzpf "$TITAN_BACKUP_DIR/runtime.tgz" -C dev
# data가 있으면 먼저 data.before-move 등 겹치지 않는 이름으로 보존하세요.
test ! -e applications/rust-analytics/data
tar -xzpf "$TITAN_BACKUP_DIR/rust-input.tgz" -C applications/rust-analytics
chmod 700 dev/runtime
```

이 단계는 직접 만든 신뢰할 수 있는 백업만 사용합니다. 출처 불명의 tar를 풀지 않습니다.

## 8. 새 PC: 켜기 전에 경로·연결을 맞추기

이전 PC의 `/Users/...` 절대 경로가 들어 있는 설정을 찾아 새 소스 경로로 바꿉니다. 특히 Bitcoin RPC cookie 파일, 인증서·truststore, Streams 상태 경로, 백업·보관 경로를 확인합니다. 비밀값 자체를 새 값으로 일괄 교체하지 않습니다. DB·지갑과 설정의 키가 맞아야 합니다.

PID 파일·소켓은 이전하지 않았지만 다른 실행 상태 파일이 있을 수 있습니다. 새 PC PID를 옛 PID라고 판단해 강제 종료하지 않습니다. 실행기의 status와 오류를 확인하며 처리합니다.
새 PC의 인증서 신뢰 등록은 별도 OS 설정입니다. 지갑 키·DB 비밀번호와 인증서 신뢰는 서로 다른 것입니다.
복원된 설정에 실제 외부 은행·알림·지갑 주소가 있으면 그 연결을 비활성화한 격리 환경에서 먼저 확인합니다. 기본 로컬 regtest도 체인 이름을 확인한 후 사용합니다.

## 9. 새 PC: 정상 복원을 확인하기

먼저 DB·인증 등 기반 서비스만 기동하고 오류 로그를 봅니다.

```sh
./dev/env.sh infra --profile full
./dev/env.sh status --profile full
```

이 단계에서도 준비 코드가 실행되므로 반드시 백업 당시 코드로 시작합니다. DB가 비었다고 보이거나 initdb가 새 DB를 만든다면 진행하지 마세요. 잘못된 볼륨을 붙였을 수 있습니다.

Bitcoin을 쓰던 환경은 기존 다운로드·체인·지갑이 복원되었는지 확인 후 시작합니다.

```sh
python3 dev/bitcoin_regtest.py start
python3 dev/bitcoin_regtest.py status
```

현재 도구는 Bitcoin Core 30.2 Apple Silicon 배포물 전제입니다. 다른 CPU/OS에는 그대로 적용하지 않습니다. `regtest`와 기존 bestblockhash, wallet 이름·잔고를 비교합니다. 기존 wallet이 사라져 새로 생성되는 상황을 성공으로 보지 않습니다.

Rust는 실행 전에 복원된 두 볼륨을 확인하고, 먼저 자동 작업자를 끈 상태로 시작합니다.

```sh
(cd applications/rust-analytics && ./dev.sh setup && WORKER_ENABLED=false ./dev.sh up)
curl -fsS 'http://127.0.0.1:18080/v1/jobs?limit=20'
# 아래 ID를 기존 PC에서 기록한 완료 작업 ID로 바꿉니다.
curl -fsS 'http://127.0.0.1:18080/v1/jobs/기존작업ID/result'
```

기존 결과 JSON이 같은지 확인합니다. 작업은 있는데 입력 사본이 없다면 아직 복원이 끝난 게 아닙니다.
실행 중 상태는 INTERRUPTED로 바뀔 수 있으며 무조건 전부 재실행하지 않습니다. executor가 정상 등록된 후에만 작업자 활성화를 진행합니다.

```sh
(cd applications/rust-analytics && WORKER_ENABLED=true ./dev.sh restart)
```

마지막으로 거래 앱을 시작하고 비교합니다.

```sh
./dev/env.sh up --profile full
./dev/env.sh status --profile full
```

| 확인 항목 | 통과 기준 |
|---|---|
| 로그인 | 기존 고객·관리자로 접속되고 올바른 권한을 가짐 |
| 잔고·원장 | 이전 기준값과 같고 대사에 불일치가 없음 |
| 주문·체결 | 기존 ID와 수량·금액, 미체결 상태가 동일 |
| 조회 복제·샤드 | 복제 연결 정상, 고객 이력 누락 없음 |
| Bitcoin | 같은 regtest 체인 끝과 지갑, 주소·거래·잔고 확인 |
| ClickHouse | 동일 조건의 기존 건수·합계 비교; 소비 재개로 증가할 수 있는 범위는 기록 |
| Rust | 기존 완료 ID·결과 보존, 사본을 이용한 선택적 재실행 가능 |
| Kafka·Streams | 같은 토픽·소비 그룹·처리 위치를 사용, 오류/중복 효과 없음 |

비교 완료 후 `./dev/env.sh verify --profile full`과 Rust `./dev.sh verify-jobs`로 새 요청 처리도 점검할 수 있습니다. 이 명령은 검증용 사건·작업·로그를 만들 수 있으므로 **기존 자료 비교를 먼저** 합니다.
기준값 비교와 새 요청 확인까지 끝나야 “이사 성공”입니다. 컨테이너가 Up인 것만으로 완료가 아닙니다.

## 10. 다른 CPU·DB 버전으로 옮긴다면

이때는 PostgreSQL의 파일 복사 대신 pg_dump/pg_restore 논리 백업을 사용합니다. 논리 백업은 DB 내용을 다시 만들 수 있는 명령·데이터 묶음입니다. 서버 역할·권한·tablespace는 별도로 맞춰야 합니다.

예: 쓰는 앱을 중단하고 원본 PostgreSQL만 실행 중인 상태에서 별도 백업 파일을 만듭니다.

```sh
docker exec titan-demo-postgres-1   pg_dump -U titan_demo -d titan_demo -Fc > "$TITAN_BACKUP_DIR/titan-demo.dump"
test -s "$TITAN_BACKUP_DIR/titan-demo.dump"
```

빈 대상 DB에 복원할 때 사용하는 명령 형태는 다음과 같습니다. 아래 TARGET_CONTAINER는 준비한 **별도 빈 대상 컨테이너**로 바꿔야 합니다. 기존 개발 DB에 실행하지 않습니다.

```sh
docker exec -i TARGET_CONTAINER   pg_restore -U titan_demo -d titan_demo --single-transaction --exit-on-error   --no-owner --no-privileges --no-tablespaces < "$TITAN_BACKUP_DIR/titan-demo.dump"
```

이 예는 테이블을 기본 tablespace에 복원하고 원래 소유권·권한을 복원하지 않습니다. Titan의 참조 무결성 보호에 필요한 역할·권한, cold tablespace 재배치, 샤드 재작성, 복제본 재구축을 별도로 완료해야 합니다. 이 두 명령만으로 전체 이사 완료가 아닙니다.
Keycloak·Kafka/Streams·ClickHouse도 각 제품의 지원되는 export/backup과 복원 호환성을 따로 확인합니다. Rust SQLite/사본과 Bitcoin wallet은 새 플랫폼에서 별도 복원 검증합니다.
따라서 다른 CPU/버전 이전은 이 문서의 간단한 오프라인 복사 경로와 구분하고, 새 환경 사양을 확정한 후 별도 절차로 진행합니다.

## 11. 실패했을 때와 아직 하지 않은 것

복원 실패 시 새 PC 서비스만 멈추고 기존 PC의 보존된 데이터로 돌아갑니다. 새 PC에서 업무 요청을 이미 처리했다면 두 PC의 상태가 달라졌으므로 단순히 기존 PC를 다시 켜서 계속 처리하지 않습니다. 변경 내역을 대조해야 합니다.
기존 `dev/recovery/backup_restore.py`는 별도 합성 DB를 만드는 검증 도구입니다. 지금 사용하는 DB를 자동 백업하는 명령이 아닙니다.

이번 문서 작성에서는 Compose 저장 위치·시작/종료 코드·실제 볼륨 이름을 읽어 대조했습니다. 서비스를 중단하거나 지갑 키를 읽거나 실제 사용자 데이터를 복사하지 않았습니다. 새 PC 실제 복원, 전체 데이터 동일성, 운영 자산/PITR 복구는 이번 검증 범위가 아닙니다.
2026-12-04 확인 당시 Rust executor 2개가 Restarting이었습니다. 이사 전에 정상화/원인 확인이 필요하며 이전 실행이 정상이라는 가정을 하지 않습니다.

근거 문서:
- PostgreSQL은 정지된 전체 클러스터·WAL·별도 tablespace를 함께 보존해야 합니다: https://www.postgresql.org/docs/18/backup-file.html
- CPU/버전이 다른 이전에는 논리 백업을 검토합니다: https://www.postgresql.org/docs/18/backup-dump.html
- Elasticsearch 인덱스는 파일 복사 대신 Snapshot/Restore를 사용합니다: https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore

후속(2026-12-06): executor 반복 재시작의 heartbeat 만료와 Mac 잠자기 복귀 관계를 조사하고 선택형 --keep-awake 및 신호 최신성 검사를 추가했습니다. 이전의 Restarting 발견 기록은 당시 상태로 남깁니다. 이전 전 [Rust 상태 점검 안내](05-rust-analytics.md)에 따라 다시 확인하세요.


Rust 분석 데이터는 이제 [백업·격리 복원 자동화](07-rust-backup-restore.md)로 보관·비교할 수 있습니다. 거래 DB·지갑 통합 백업과는 별개입니다.
