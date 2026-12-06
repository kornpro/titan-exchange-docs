# 독립 Rust 분석 앱의 현재 구조

HTTP 접수 → 작업 입력 스냅샷 → SQLite QUEUED → 단일 작업자 → Ballista scheduler/executor → 결과+SUCCEEDED 원자 저장.
API와 worker는 같은 Rust 프로세스이고, SQLite 소유자 잠금으로 단일 인스턴스만 허용합니다.
Ballista worker2개는 별도 프로세스이며 공통 스냅샷 볼륨을 읽기 전용으로 사용합니다.
기존 거래소/Kafka Streams/금융 DB에는 쓰지 않습니다.

## 현재 구현

- CSV/Parquet 입력, 분할 생성기, 투영 읽기, ID별 분산 중복 검사, 제한된 시장 집계.
- dataset-snapshot 공통 모듈의 제한된 복사/SHA-256/동일 입력 재실행.
- job-store 공통 모듈의 작업 상태/멱등 접수 키/원자 결과 기록/커서 조회.
- API 복구: QUEUED 유지, RUNNING→INTERRUPTED, SUCCEEDED 결과 유지, 명시적 재실행 최대3회.
- 로컬 볼륨으로 재시작 내구성 제공. 자동 외부 백업과 보존 기간은 별도 개발 범위.

## 다음 확장 경계

S3/Parquet 수집 자동화, 대규모 운영 데이터 측정, 여러 API를 위한 공유 작업 저장소/임대, 원격 취소,
보존·외부 백업·복원 운영 절차는 현재 구현과 구분합니다.

[업무부터 읽는 설명](../../learning/modules/rust-analytics.md), [텍스트](../../learning/rust-analytics.txt), [검증 기록](progress.md).

## Rust 분석 백업·격리 복원 (2026-12-06)

작업 DB·입력 사본·원본 파일을 함께 보관합니다. backup은 원래 서비스를 잠시 멈춰 일관된 복사본을 만들고 원래 실행 상태로 복귀합니다. verify-backup은 파일 지문과 DB·사본을 확인합니다. restore는 새 폴더에서 작업자를 끈 API로 기존 작업·결과를 비교하고 별도 Compose를 생성합니다. 기존 볼륨을 덮어쓰지 않습니다.

코드: applications/rust-analytics/scripts/backup_files.py(파일/SQLite/사본 검사), applications/rust-analytics/scripts/backup.py(환경 제어/복원 API 비교), applications/rust-analytics/scripts/test_backup.py(손상·실패 보호 검사).

실제10개 작업·10개 결과 비교와 복원본100만건 Parquet 재계산 통과. 단위8개 통과. 다른 PC 실물 이전·암호화·외부 업로드·주기 백업은 별도입니다. 원본 백업과 실행 후 변경되는 복원 폴더를 구분합니다.

[실행 안내](../environment/07-rust-backup-restore.md).
