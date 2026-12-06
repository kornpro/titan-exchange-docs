# Rust 분산 분석: 작업 접수부터 결과 보관까지

## 어떤 일을 하나요?

운영자가 “1,000만 건의 거래를 시장별로 합산해줘”라고 요청합니다.
계산 중 화면을 닫아도 작업을 이어가고, 다음 날에도 같은 결과를 읽고 싶습니다.
이제 요청을 SQLite에 저장하고, 원본 파일 사본을 따로 보관한 뒤 Ballista로 계산합니다.
금융 원장에 쓰지 않는 별도 분석 앱이며, Kafka Streams는 그대로입니다.

## 용어를 쉽게 풀면

- Parquet: 필요한 열만 읽고 압축하기 좋은 분석 파일입니다.
- row group: 파일 안에서 일정 수의 행을 묶어 읽는 단위입니다.
- 스냅샷: 이 작업이 사용할 원본의 고정 사본입니다. 원본이 나중에 바뀌어도 같은 계산을 합니다.
- SHA-256: 파일 내용이 달라졌는지 비교하는 지문입니다. 접근 제어/암호화를 대신하지 않습니다.
- SQLite: 별도 DB 서버 없이 파일로 보관하는 DB입니다. 여기서는 원본 1,000만 행을 넣지 않고 작은 작업 기록과 결과만 넣습니다.
- WAL: 변경을 먼저 로그에 기록해 DB가 중간에 끊겨도 일관된 상태로 복구하도록 하는 방식입니다.
- 멱등 요청: 응답을 잃어 같은 요청 키로 다시 보내도 작업이 두 개 생기지 않는 것입니다.

## 실제 처리 순서

입력 검증 → 불변 스냅샷 확정 → QUEUED 저장 → 202 응답 → 작업자가 RUNNING으로 전환 → 해시 검증 → Ballista 계산 → 결과와 SUCCEEDED 동시 저장.

예를 들어 BTC 거래 100.10과 50.20의 결과는 150.30입니다.
SUM을 binary float로 계산하지 않고 Decimal로 계산하며 JSON에는 "150.30000000" 문자열로 보냅니다.
먼저 빠진 값/음수를 검사하고 ID별 GROUP BY로 중복을 검사한 뒤 합계를 냅니다.
ID 전체를 하나의 COUNT DISTINCT 최종 상태로 모으지 않아 분산 집계 단계에서 나눠 처리할 수 있습니다.
메모리 무제한 보장은 아닙니다. 실제 파일 수·키 분포·executor 자원으로 확인해야 합니다.

### 세 가지 ID를 구분하세요

- request_id: 호출자가 정하는 접수 키. 응답을 놓쳤을 때 같은 키로 다시 보냅니다.
- job id: 저장된 작업 번호. 상태와 결과를 조회할 때 씁니다.
- execution_uuid: 각 실행 시도의 로그 번호. 재실행마다 새로 만들고 parent_uuid에 job id를 둡니다.

같은 키로 같은 dataset/format을 다시 보내면 기존 작업을 돌려줍니다.
원본 파일이 바뀌었어도 같은 키는 이전 작업입니다. 새 분석은 새 키를 사용합니다.
접수는 입력 복사 완료 이후 확정됩니다. 거대한 입력을 POST하면 파일을 복사하는 동안 응답을 기다립니다.
복사 중 쓰는 원본을 지원하지 않습니다. 닫힌 데이터셋을 제출하세요.

## 주요 클래스는 (Rust 구조체·함수·모듈)

| 파일 | 책임/읽는 순서 |
|---|---|
| applications/rust-analytics/crates/analytics-api/src/main.rs | 설정 → 저장소 잠금 → 중단 상태 복구 → HTTP와 작업자 시작 |
| applications/rust-analytics/crates/analytics-api/src/jobs.rs | 접수 검증 → 같은 키 조회 → 입력 사본 → 작업 저장; 상태/결과/페이지/재실행 API |
| applications/rust-analytics/crates/analytics-api/src/worker.rs | FIFO claim → execute_job → 결과/실패 확정 |
| applications/rust-analytics/crates/job-store/src/lib.rs | JobStore: 상태 변경·결과 저장·커서 조회, 모든 SQL 값은 바인딩 |
| applications/rust-analytics/crates/job-store/src/schema.sql | jobs 구조·상태 제약·조회 색인; 금융 DB와 별개 |
| applications/rust-analytics/crates/dataset-snapshot/src/lib.rs | capture → manifest → fsync → rename, verify로 크기/해시 재확인 |
| applications/rust-analytics/crates/market-analysis/src/lib.rs | trade_schema → 값 검증 → 중복 검증 → 합계 SQL |
| applications/rust-analytics/crates/market-analysis/src/bin/sample-generator.rs | 1만 건씩 메모리 생성 → 10만 건 파일 분할 → 완성 디렉터리 공개 |
| applications/rust-analytics/crates/compute-ballista/src/lib.rs | connect → CSV/Parquet 테이블 등록 → 작은 결과만 수신 |
| applications/rust-analytics/crates/compute-ballista/examples/reuse.rs | 거래소 없이 공통 모듈로 10+20을 원격 계산 |
| applications/rust-analytics/crates/cluster-runtime/src/bin/scheduler.rs | upstream scheduler 시작 |
| applications/rust-analytics/crates/cluster-runtime/src/bin/executor.rs | upstream executor 시작 |

## 공통 처리와 업무별 처리

compute-ballista/dataset-snapshot/job-store는 거래의 의미를 모릅니다.
market-analysis만 거래 컬럼과 돈 계산을 압니다. 다른 프로젝트는 공통 crate만 가져가 다른 SQL과 결과를 쓰면 됩니다.
HTTP는 analytics-api가 담당하고, 클러스터 시작은 cluster-runtime이 담당합니다.
Java JVM 안에 Rust를 넣지 않습니다. 다른 언어는 HTTP로 연결합니다.
Cargo workspace 전체를 보존해 path dependency로 사용합니다. crates.io 배포 완료는 아닙니다.

## 고장 나거나 중복 요청이 오면

| 상태 | 쉬운 뜻 | 다시 시작하면 |
|---|---|---|
| QUEUED | 접수됐고 아직 기다림 | 계속 기다렸다가 실행 |
| RUNNING | 계산 중 | API 시작 시 INTERRUPTED로 바꿈 |
| SUCCEEDED | 결과까지 저장 완료 | 결과 유지 |
| FAILED | 계산/검증 실패 | 확인 후 명시적으로 재실행 |
| INTERRUPTED | 앱이 끊겨 완료 기록을 확정하지 못함 | 확인 후 명시적으로 재실행 |

실패/중단 작업은 같은 스냅샷으로 총3회까지만 시도합니다. 성공한 작업은 재실행하지 않습니다.
같은 SQLite 경로에 두 API가 접근하지 않도록 파일 잠금을 유지합니다. 다중 API HA 설계는 아닙니다.
결과 JSON과 성공 상태는 한 UPDATE로 저장합니다. 성공 상태만 먼저 기록하는 틈을 만들지 않습니다.
API를 강제 종료해도 원격 Ballista 계산이 잠시 남을 수 있습니다. 계산 자체가 정확히 한 번이라는 보장은 없습니다.
작업 결과 저장에 실패하면 작업자는 추가 계산을 멈춥니다. 상태가 RUNNING이면 다음 시작에서 중단 상태로 표시합니다.
스냅샷 저장 뒤 DB 기록 전에 끊기면 참조 없는 사본이 남을 수 있습니다. 자동 삭제하지 않으며 운영자가 참조를 확인해야 합니다.
일반 /health는 프로세스 생존입니다. 전체 계산 정상 여부는 verify-jobs로 확인합니다.

## 어디를 고치고 어떻게 실행하나요?

```bash
cd applications/rust-analytics
./dev.sh up
python3 examples/async_client.py
./dev.sh generate generated-large 1000000 parquet
python3 scripts/verify_jobs.py --dataset generated-large --rows 1000000 --format parquet
./dev.sh stop
```

status/logs/verify/test/reuse 명령도 유지합니다. setup 후 restart하면 소스 변경을 적용합니다.
up은 터미널을 닫아도 유지되고 stop은 이 앱만 종료합니다.
Mac 설치기 지원과 Linux 선행 준비, 관리자 승인 조건은 환경 안내를 따릅니다.

POST /v1/jobs의 본문은 {"request_id":"example-1","dataset":"demo","format":"csv"}입니다.
GET /v1/jobs/작업ID → 상태, GET /v1/jobs/작업ID/result → 결과입니다.
GET /v1/jobs?limit=20의 next_before를 다음 요청 before로 전달합니다.
이것은 마지막 sequence보다 작은 행만 읽는 커서 방식입니다. 페이지 번호/전체 건수 계산은 하지 않습니다.
POST /v1/jobs/작업ID/retry는 실패/중단 작업을 다시 대기 상태로 바꿉니다.
작업 목록은 최대100개, 대기+실행100개, 계산1개, 입력4096파일/10GiB, 결과1000시장/4MiB로 제한합니다.
입력 파일 복사는 1MiB 버퍼를 사용합니다. 512MiB 디스크 여유를 남기는 사전 검사도 합니다.

저장소는 Docker state/snapshots 볼륨입니다. stop/restart는 보존하지만 down -v/초기화는 삭제하므로 사용하지 않습니다.
보존 기간과 자동 외부 백업은 아직 없습니다. 이것은 영구 보존 약속이 아닌 로컬 재시작 내구성입니다.
기존 동기 미리보기 endpoint는 계속 사용할 수 있지만 영구 결과를 저장하지 않습니다.

## 검증 범위

2026-12-02: 현재 Mac의 executor2개에서 100만/1,000만 건 Parquet 집계와 정확한 Decimal 결과를 확인했습니다.
1,000만 건은100파일/81,574,094바이트로 압축된 합성 입력입니다. 이 파일 크기와 규칙을 일반 대규모 운영 부하로 확대 해석하지 않습니다.
재시작 후 완료 결과/대기 작업 유지, 원본을 변경해도 스냅샷 결과 동일, 실제 SIGKILL 후 INTERRUPTED와 수동 재실행을 확인했습니다.
작업 저장소 단위 검사, 스냅샷 변조/한도 검사, HTTP 오류/멱등 키/충돌/커서 조회도 확인합니다.
독립 서버 HA, 운영 데이터 성능, 원격 계산 취소, S3, 자동 백업/보존정책, 운영 인증, ELK 수집은 아직 범위 밖입니다.

## 잠자는 Mac과 executor 재시작 (2026-12-06)

### 업무 예시부터

밤에 분석 환경을 켜 두고 Mac이 잠들면 계산하는 작업자도 함께 멈춥니다.
아침에 깨웠을 때 scheduler는 “한동안 연락이 없던 작업자”를 장애로 판단할 수 있습니다.
이때 작업자가 종료되고 Docker가 새 작업자를 띄웁니다. 작업 DB가 삭제됐다는 뜻은 아닙니다.

heartbeat는 작업자가 주기적으로 보내는 “살아 있습니다” 신호입니다.
현재 간격은60초이고, scheduler의 장애 판정은180초입니다.
조사 시 두 executor의 재시작 횟수가 각각84였고, 로그에 heartbeat timed out after 180s와 종료 코드0이 있었습니다.
보존된 heartbeat 종료84건 모두 Mac Wake/DarkWake 기록과30초 이내였고, 마지막 건은 약12초 차이였습니다. 관찰한 재시작은 잠자기 복귀와 일치합니다. 이 기록 밖의 모든 장애 원인을 같은 것으로 일반화하지 않습니다.

### 평소 실행과 긴 작업을 구분합니다

```sh
./dev.sh up                  # 기본: 자동 잠자기 허용
./dev.sh up --keep-awake     # 선택: 자동 잠자기 방지
./dev.sh restart --keep-awake
./dev.sh status
./dev.sh stop
```

명령은 applications/rust-analytics 폴더에서 실행합니다.
--keep-awake는 macOS에서만 지원하고 다른 OS에서는 시작/종료 전에 오류로 안내합니다.
caffeinate -i를 사용하므로 화면 꺼짐은 허용합니다. 덮개 닫기·수동 잠자기·배터리 소진을 막거나 잠자는 동안 분석이 진행됨을 보장하지 않습니다.
Mac 전체 자동 잠자기에 영향을 주므로 장시간 사용 시 배터리·발열을 고려하세요. OS 전원 설정을 영구 변경하지 않습니다.

옵션 없이 up을 다시 실행하면 이 앱이 만들었던 잠자기 방지를 해제합니다.
restart도 옵션을 다시 지정해야 유지합니다. 터미널을 닫아도 백그라운드 앱과 방지 프로세스는 유지됩니다.
stop은 방지 프로세스를 먼저 해제하고 컨테이너를 종료합니다. up 실패 시에도 해제합니다.
API 컨테이너가 사라지면 주기 점검에서 해제하고, Docker 점검이 연속3회 실패해도 해제합니다.
API가 잠깐 재생성되어 방지가 해제됐다면 필요할 때 up --keep-awake로 다시 설정합니다.

### 상태를 읽는 법

status는 각 executor의 restart 횟수, 현재 상태, 마지막 종료 코드/OOM 여부, heartbeat 경과 시간을 보여 줍니다.
등록 목록에 이름이 두 개 있다고 정상으로 보지 않습니다. executor-1과 executor-2 각각 180초 미만의 신호가 있어야 정상입니다.
오래된 기록, 누락된 작업자, 잘못된 시각은 준비 안 됨으로 처리합니다. 현재 두 작업자가 정상이어도 과거 restart 횟수84는 남습니다.
API /health가 정상이라는 것만으로 분산 계산 환경이 정상이라고 판단하지 않습니다.

잠자기에서 돌아온 뒤 status → verify 순서로 확인합니다. 자동 재등록이 실패하면 로그를 확인하고 진행 중 작업을 정리한 뒤 restart를 사용합니다.
실행 중 분석이 영향을 받았다면 작업 상태를 확인합니다. 실패를 숨기려고 완료 결과를 지우거나 모든 작업을 자동 재실행하지 않습니다.

### 코드와 검증 위치

- applications/rust-analytics/scripts/keep_awake.py: 잠자기 방지 수명 관리. Unix socket으로 종료 요청을 전달하며 오래된 PID를 읽어 임의 프로세스를 죽이지 않습니다. 파일 잠금으로 중복을 막습니다.
- applications/rust-analytics/scripts/executor_health.py: 기대한 두 호스트와 마지막 신호 시각을 검사합니다.
- applications/rust-analytics/scripts/verify.py: 생존 신호 검사와 기존 정확한 금액 검사를 연결합니다.
- applications/rust-analytics/dev.sh: 옵션·시작 실패 정리·종료·상태 조회를 연결합니다.
- applications/rust-analytics/scripts/test_executor_health.py: 정상/오래된 신호/누락/잘못된 옵션/시작 실패 정리 검사.
- applications/rust-analytics/scripts/test_keep_awake_runtime.py: 임시 소켓·가짜 서비스 상태와 실제 caffeinate로 중복/서비스 종료 시 해제를 검사합니다.
- applications/rust-analytics/scripts/verify_executor_recovery.py: 별도 임시 클러스터에서만 작업자 정지→만료→재등록→SQL 합계30을 확인합니다. 일반 앱 볼륨·포트는 사용하지 않습니다.

```sh
python3 -m unittest discover -s scripts -p 'test_executor_health.py'
python3 -m unittest discover -s scripts -p 'test_keep_awake_runtime.py'
python3 scripts/verify_executor_recovery.py
```

마지막 명령은 격리된 장애 실습용으로 임시 컨테이너3개를 생성·삭제합니다. 시험에서는 대기 시간을 줄이기 위해 heartbeat2초/만료12초를 사용합니다. 일반 구성의60초/180초는 바꾸지 않습니다.
실제 Mac을 강제로 잠재우는 검증은 수행하지 않았습니다. 한 호스트의 로컬 시험이며 독립 서버 HA를 입증하지 않습니다.

## Rust 분석 백업·격리 복원 (2026-12-06)

작업 DB·입력 사본·원본 파일을 함께 보관합니다. backup은 원래 서비스를 잠시 멈춰 일관된 복사본을 만들고 원래 실행 상태로 복귀합니다. verify-backup은 파일 지문과 DB·사본을 확인합니다. restore는 새 폴더에서 작업자를 끈 API로 기존 작업·결과를 비교하고 별도 Compose를 생성합니다. 기존 볼륨을 덮어쓰지 않습니다.

코드: applications/rust-analytics/scripts/backup_files.py(파일/SQLite/사본 검사), applications/rust-analytics/scripts/backup.py(환경 제어/복원 API 비교), applications/rust-analytics/scripts/test_backup.py(손상·실패 보호 검사).

실제10개 작업·10개 결과 비교와 복원본100만건 Parquet 재계산 통과. 단위8개 통과. 다른 PC 실물 이전·암호화·외부 업로드·주기 백업은 별도입니다. 원본 백업과 실행 후 변경되는 복원 폴더를 구분합니다.

[아주 쉬운 명령·실패 처리](../../development/environment/07-rust-backup-restore.md).
