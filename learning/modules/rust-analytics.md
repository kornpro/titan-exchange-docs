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
