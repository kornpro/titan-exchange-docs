# 별도 Rust 분석 앱 실행과 자료 보관

소스 applications/rust-analytics에서 `./dev.sh up`을 실행합니다. Java 거래소/Streams 실행은 필요 없습니다.
Mac 설치기는 필요한 Homebrew/Docker/Python을 준비합니다. 관리자 승인과 Docker 최초 안내는 직접 완료합니다.
Linux는 Docker Engine/Compose v2/Python3 선행 설치가 필요합니다. 새 빈 PC 최초 설치는 별도 미검증입니다.
Rust1.94.1/Ballista54.0.0/DataFusion54.2.0와 Cargo.lock을 Docker 내부에서 사용합니다.

- `./dev.sh setup` 후 `./dev.sh restart`: 변경한 소스를 실행합니다.
- `./dev.sh verify-jobs`: 작은 작업 접수·보관·결과 확인.
- `./dev.sh generate generated-large 1000000 parquet`: 분할 샘플 생성.
- `python3 scripts/verify_jobs.py --dataset generated-large --rows 1000000 --format parquet`: 대량 집계 확인.
- `./dev.sh stop`: 이 앱만 종료하고 자료는 유지.

API http://localhost:18080/health 는 생존 확인입니다. 웹 로그인 화면은 없습니다.
POST /v1/jobs로 접수한 뒤 GET /v1/jobs/ID와 /result를 조회합니다. 예제는 examples/async_client.py입니다.
구형 /v1/reports/market-summary는 동기 미리보기이며 결과를 저장하지 않습니다.

Docker 볼륨 titan-rust-analytics_state에 jobs.db/WAL을,
titan-rust-analytics_snapshots에 입력 사본/manifest를 보관합니다.
stop/restart는 지우지 않습니다. down -v나 Docker 초기화는 자료를 삭제하므로 사용하지 않습니다.
자동 외부 백업·보존 기간은 아직 없습니다. 입력10GiB/4096파일 한도와 디스크512MiB 여유 검사를 사용합니다.
WORKER_ENABLED=false는 접수만 하고 작업자를 멈추는 복구 실습 설정입니다. 기본true로 복귀하세요.
MAX_INPUT_BYTES는 입력 파일 총합 한도입니다. 기본10737418240입니다.

빌드2CPU/6GiB, 실행 메모리 상한 합계6GiB. 기존 full 환경과 함께 실행할 때 여유를 확인하세요.
같은 Mac의 컨테이너 실습이며 독립 서버 HA와 구분합니다.
[업무·코드·장애 교육](../../learning/modules/rust-analytics.md).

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


Rust 분석 데이터는 이제 [백업·격리 복원 자동화](07-rust-backup-restore.md)로 보관·비교할 수 있습니다. 거래 DB·지갑 통합 백업과는 별개입니다.
