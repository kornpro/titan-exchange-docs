# 외래 키 제거와 로컬 DB 튜닝

처음 읽는다면 [주문 한 건부터 설명하는 교육 텍스트](../../learning/database-no-fk-first-steps.txt)를 먼저 보세요. PK/FK/파티션 차이, 저장 전 검사와 사후 점검의 차이, 화면 판독, 유지관리 명령과 측정 결과를 순서대로 설명합니다. 이 문서는 구현 상세입니다. 실제 검증 결과는 [진행 기록](progress.md)의 「2026-11-27 외래 키 제거와 대용량 DB 설정」에 있습니다.

## 무엇이 달라지나요?

체결을 저장할 때 연결된 주문이 있어야 한다는 업무 규칙은 필요합니다. 하지만 그 규칙을 PostgreSQL FOREIGN KEY로 묶지 않는 것이 이번 기준입니다. V46은 물리 외래 키147개를 제거하고, PK·UNIQUE·CHECK와 실제 거래 데이터는 유지합니다. 과거 V1~V45는 배포 이력이라 다시 쓰지 않습니다.

누락을 숨기거나 원장 금액을 자동으로 맞추지 않습니다. 입력 검증·변경 권한 제한·사후 점검을 나누어 사용합니다.

## 작은 예시

고객A가 없는 자산 XYZ로 원장을 만들려고 하면 원장 기록 전에 계정과 자산을 확인하여 거절합니다. 명령의 ID·시각 또는 실행 주체가 맞지 않아도 원장을 쓰지 않습니다. 검증과 기록은 같은 DB 트랜잭션에서 수행하고 확인한 행은 SHARE 잠금으로 보호합니다.

앱은 주문을 취소할 때 주문 행을 삭제하지 않고 상태와 잔고를 변경합니다. 참조 대상의 물리 삭제와 식별자 변경은 앱 DB 권한에서 금지합니다. 관리자 직접 SQL까지 금지하는 것은 아니므로 직접 SQL로 생긴 누락은 별도 점검기에서 찾습니다.

## 실제 구조

1. Flyway V46이 기존 관계의 테이블·컬럼·PK를 reference_rules에 보존합니다.
2. 모든 exchange 외래 키를 제거합니다. 하위 파티션의 복제된 FK도 함께 제거됩니다.
3. LedgerWriter는 원장 기록 전에 계정·자산·명령·주체를 확인합니다. ensureBalance는 존재하는 계정과 자산의 조합만 생성합니다. 고객·시장·규칙 조회와 주문 소유권 검사는 기존 서비스에 유지합니다.
4. 실제 로컬 앱은 titan_local_app 역할로 실행합니다. 관리자 역할은 migration/초기 자료 준비에만 사용합니다.
5. ReferenceAudit는 PK 커서로 관계마다1000건씩 읽습니다. 필요한 키 컬럼만 읽고 JSON 본문 등 큰 컬럼은 가져오지 않습니다. 전체 COUNT나 깊은 OFFSET은 사용하지 않습니다.
6. 점검 상태는 reference_audit_state에 저장합니다. 관리자 용량 화면은 이 작은 상태 테이블만 읽으며 화면 접속이 금융 이력 전체 스캔을 일으키지 않습니다.

## 점검 상태를 읽는 법

| 상태 | 의미 |
|---|---|
| PENDING | 아직 확인하지 않음 |
| SCANNING | 전체 순회 중 |
| OK | 마지막 완료된 전체 순회에서 누락을 찾지 못함 |
| BROKEN | 참조 대상 누락 발견 |
| ERROR | SQL 오류/제한 시간 초과 등으로 확인 실패 |

5초마다 한 관계의 한 페이지를 읽습니다. 마지막 완료 시각을 함께 확인합니다. 전체 순회 시간은 행 수와 설정에 따라 달라집니다. 이는 모든 임의 SQL의 커밋 전 정합성 보장이 아닙니다. 이미 지나간 키 위치에 뒤늦게 추가된 자료는 다음 순회에서 확인됩니다.

실패 시 커서를 진행하지 않고 savepoint로 실패 SQL을 되돌린 뒤 ERROR를 저장합니다. 다중 앱은 FOR UPDATE SKIP LOCKED로 같은 상태 행을 동시에 처리하지 않습니다. 수리는 운영자가 원인을 확인한 뒤 별도 절차로 하고 재점검합니다. 장애 상태를 돈/행 삭제로 자동 수정하지 않습니다.

로그에는 실행별 UUID와 REFERENCE_AUDIT_BROKEN/FAILED/UNAVAILABLE가 남습니다. API와 화면은 `/admin/capacity/references`, `/admin/capacity`이며 기존 관리자 ORDER_READ 접근 제어를 사용합니다.

## 앱 DB 권한

참조 대상 테이블은 앱 역할에서 DELETE/TRUNCATE를 금지합니다. 다른 자료가 참조하는 컬럼은 UPDATE를 금지하고 상태/금액 같은 업무 변경 컬럼만 허용합니다. 하위 파티션 직접 DML을 막고 부모 테이블을 사용합니다. 따라서 PARTITION OF 구조는 그대로 사용합니다.

관계 정의 목록을 앱이 임의 수정할 수 없습니다. 운영 역할 스크립트는 신규 테이블에 기본 SELECT만 허용하고 migration 후 명시적 권한 적용을 요구합니다. 로컬 앱 암호는 dev/runtime의600권한 파일에 보존하며 공개하지 않습니다. 역할 제한이 FK와 같은 모든 삽입 검사를 수행한다는 뜻은 아닙니다.

## 대용량 설정

로컬 PostgreSQL18.1에2GiB/CPU2개를 배정한 기준입니다. 다른 서버에 그대로 복사하는 만능 운영값이 아닙니다.

| 항목 | 설정 | 목적 |
|---|---|---|
| shared_buffers |512MiB| DB 공유 캐시 |
| work_mem |8MiB| 연산별 정렬/해시 메모리 |
| maintenance_work_mem |128MiB| 유지관리 작업 메모리 |
| effective_cache_size |1536MiB| 실행 계획용 캐시 가정, 실제 예약 아님 |
| max_connections |60| 연결 폭증 제한 |
| autovacuum 기준 |vacuum2%, analyze1%, threshold1000| 변경량에 따른 정리/통계 갱신 |
| 체크포인트 |15분, completion_target0.9| 쓰기 분산 |
| WAL |압축 켬, min512MiB/max2GiB| WAL 기록 관리 |
| 관측 |pg_stat_statements, track_io_timing| 느린 SQL/읽기 확인 |

fsync, synchronous_commit, full_page_writes는 켭니다. PostgreSQL의2GiB는 Docker 전체 메모리가 아닙니다. 다른 컨테이너를 포함한 전체 예산을 별도로 계산합니다. work_mem은 연산별이므로 모든 연결에 복잡한 쿼리를 무제한 실행하면 안 됩니다.

대량 적재 후 `bash dev/postgres/maintain.sh`로 부모 ANALYZE와 SQL 관측을 수행합니다. 자동 VACUUM만으로 파티션 부모의 통계가 항상 최신이 된다고 가정하지 않습니다. 운영 스케줄러 등록 자체는 이 도구가 대신하지 않습니다. pg_stat_statements 보고서에는 SQL 본문 대신 queryid와 실행/읽기 통계만 표시합니다. 서버의 느린 SQL 로그는 문장을 포함하므로 접근을 제한합니다.

## 코드와 실행 순서

- src/main/resources/db/migration/V46__remove_foreign_keys.sql: 관계 목록 보존·FK 제거·페이지 검사.
- src/main/java/com/titanexchange/config/ReferenceAudit.java: 한 페이지 읽기·진행 상태·실패 처리.
- src/main/java/com/titanexchange/trading/LedgerWriter.java와 TradingMapper: 저장 전 검증.
- db/operations/restrict_reference_writes.sql: 참조 대상 삭제·식별자 변경 제한.
- dev/postgres/application_role.py: 로컬 역할/비밀 준비.
- dev/postgres/settings.conf, start.sh: 같은 설정을 개발 환경과 비교 측정에서 사용.
- dev/performance/history.py: 실제 Mapper SQL·반환값·순서·실행 계획 비교.

시작·종료는 기존 `./dev/env.sh up --profile full`, `./dev/env.sh stop --profile full`입니다. 앱을 임의로 실행하면서 기존 JAR를 덮어쓰지 않습니다. 별도 실행기에서 작업할 경우 운영 역할 적용 절차를 따라야 하며 단일 로컬 실행기의 역할 분리가 모든 HA 실습에 자동 적용되는 것은 아닙니다.

## 측정 범위

두 환경 모두 CPU2개/메모리2GiB, PostgreSQL18.1, 같은 V46 스키마입니다. 체결100만건·고객별 체결200만건, 워밍업1회·측정5회, 실제 고객 체결 Mapper의 첫 페이지와90% 깊이 커서를 비교했습니다.

| 조회 | 기본 설정 중앙값 | 튜닝 설정 중앙값 |
|---|---:|---:|
| 첫 페이지 |0.229ms|0.230ms|
|90% 깊이 커서 |0.208ms|0.215ms|

이 조회는 기존 인덱스만으로도 매우 짧게 끝나므로 뚜렷한 속도 개선을 확인하지 못했습니다. 튜닝 적용을 지연 개선이라고 표현하지 않습니다. 읽기 범위·ID·순서 검증은 두 환경 모두 통과했습니다. HTTP/인증/동시 쓰기/콜드 캐시/운영5년 물량은 이 수치에 포함되지 않습니다. 외래 키 유무의 성능 비교도 아닙니다.

전체 DB 검사·실행 앱 적용 결과는 progress.md의 후속 기록을 따릅니다. 별도 운영 서버의 최대 처리량이나 모든 실패 상황의 무결성을 보장한다는 의미는 아닙니다.


후속: 실제 읽기 복제·고객별 이력 샤딩·BRIN/GIN 측정·정기 통계·월별 보관/복원까지 [대용량 통합](large-data.md)에서 연결했습니다. 이 문서의 V46 검증과 후속 V47 범위를 구분해 읽으세요.
