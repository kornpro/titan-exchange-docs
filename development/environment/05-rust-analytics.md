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
