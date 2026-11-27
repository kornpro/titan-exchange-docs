> 최신 기준: V46부터 물리 외래 키는 제거합니다. 아래 관계 설명은 논리적인 업무 관계이며 PK/UNIQUE/CHECK는 유지합니다. [현재 동작과 검증](../development/performance-ha/database-no-fk-tuning.md)을 우선하세요.

# 현물 거래 시스템 데이터베이스 설계

DB는 여러 장으로 나뉜 기록장입니다. accounts는 돈의 주인과 용도, balances는 지금 금액, orders는 주문, trades는 성사된 거래, ledger_entries는 돈이 변한 이유를 적습니다. 시작 자금 표는 비교에 쓸 출발 숫자만 적으며 고객 돈을 바꾸지 않습니다.


이 문서는 주문·체결·원장·비동기 발송·관리자 기능의 전체 업무 스키마를 설명한다. 생성 SQL이 컬럼과 제약의 기준이며, Java 코드는 MyBatis XML Mapper로 이 스키마에 접근한다. 목표 DB는 PostgreSQL 18이다.

스키마 초안과 검증 SQL에 이어 Flyway 적용과 MyBatis 시장 목록 조회, 내부 주문 정산의 원장·잔고·Outbox 원자적 저장을 구현했다. Java 거래 엔진, 개발용 OIDC 로그인과 로컬 Kibana 연결을 구현했다. 운영 인증 공급자와 운영 DB 권한 분리는 별도 구성해야 한다. 실제 인증 공급자가 결정되기 전에는 비밀번호·OTP·세션 영속화 테이블을 임의로 추가하지 않는다.

과거 V1~V20 집계 기준 exchange 스키마는 42개 테이블·368개 컬럼입니다. 별도 simulated_wallet 스키마에는 모의 원천 테이블 2개·17개 컬럼이 있습니다. 수동 잔고 대사의 저장 이력은 `balance_reconciliation_runs`에서 관리합니다. 운영 경보는 `operational_alerts`에서 관리하며 [경보 안내](../development/operational-alert-guide.md)를 참고합니다. source_id는 종류에 따라 점검 회차·Outbox 또는 출금을 가리키는 논리 참조이며 FK는 없습니다.

## 초기 설계 기준 소스 버전

이 설명은 [소스 커밋 030c3d8](https://github.com/kornpro/titan-exchange/tree/030c3d83dc724a2086eba68e1bc1d69adae6bf9b)을 기준으로 합니다. [생성 SQL](https://github.com/kornpro/titan-exchange/blob/030c3d83dc724a2086eba68e1bc1d69adae6bf9b/src/main/resources/db/migration/V1__initial_schema.sql)이 실제 제약의 기준입니다.

## 파일

SQL과 테스트 경로는 소스 저장소 `titan-exchange` 기준이며 문서 경로는 이 저장소 기준입니다.

- `src/main/resources/db/migration/V1__initial_schema.sql`: Flyway 형식의 전체 테이블·제약·인덱스.
- `db/operations/create_partitions.sql`: UTC 월별 파티션 사전 생성.
- `db/operations/read_queries.sql`: MyBatis로 구현할 커서 검색과 Outbox 확보 SQL 예시.
- `db/tests/schema_checks.sql`: 독립 테스트 DB에서 실행하는 제약 검증.
- `database/erd.md`: 테이블 관계도.
- `database/columns.md`: 전체 컬럼의 타입·역할 사전.

## 테이블 구성

| 영역 | 테이블 | 책임 |
|---|---|---|
| 실행 주체 | principals | 인증 발급자와 subject를 내부 실행 주체에 연결 |
| 계정 | accounts | 고객·수수료·테스트 자산 공급 계정 |
| 거래 규칙 | assets, markets, market_rules | 자산, 시장 상태, 수정 불가능한 규칙 버전 |
| 잔고 | balances | 사용 가능·예약 잔고의 현재 값 |
| 명령 | commands, command_results | 전 기간 중복 방지와 확정 응답 |
| 엔진 | engine_state | 엔진 소유 세대와 마지막 명령 순번 |
| 주문 | orders | 주문의 현재 상태와 예약 자산 |
| 체결 | trades, account_trades | 체결 원본과 사용자별 조회 연결 |
| 원장 | ledger_transactions, ledger_entries | 자산 이동 묶음과 개별 증감 |
| 업무 이력 | transaction_events | 확정 거래에서 파생된 필수 이벤트 |
| 외부 발송 | outbox, outbox_payloads, outbox_attempts | 발송 상태·본문·각 실행 UUID |
| 관리자 | admins, admin_roles, admin_permissions | 관리자와 권한 정의 |
| 권한 연결 | admin_role_members, admin_role_permissions | 역할 배정과 기능 권한 |
| 감사 | admin_audit_logs | 관리자 시도와 확정 변경 기록 |
| 알림 재시도 | admin_outbox_retries | 실행자별 중복 요청 방지 |
| 잔고 대사 이력 | balance_reconciliation_runs | 당시 원장·잔고 비교값과 실행자·로그 UUID 보존 |
| 집계 | market_daily_stats, projection_checkpoints | 일별 집계와 처리 위치 |

## 한 주문의 저장 순서

전용 거래 스레드가 명령을 실행하며, 다음 변경은 한 `TransactionTemplate` 안에서 저장한다.

1. engine_state 행을 잠그고 현재 소유자와 epoch를 확인한다.
2. actor_id와 request_id로 기존 확정 결과를 확인한다.
3. 규칙·잔고·체결 계획을 검증한다. command_sequence와 recorded_at를 한 번 결정한다.
4. commands에 성공 또는 업무상 거절 결과를 기록한다.
5. 성공이면 orders, trades, account_trades를 저장한다.
6. balances를 갱신하고 ledger_transactions와 ledger_entries를 저장한다.
7. command_results, transaction_events, outbox를 저장한다.
8. 관리자 명령이면 성공 감사로그도 같은 트랜잭션으로 저장한다.
9. engine_state의 마지막 처리 순번을 갱신하고 커밋한다.
10. 커밋 성공을 확인한 뒤 메모리 주문장에 반영하고 결과를 돌려준다.

거절된 명령도 request_id와 결과를 보존하지만 주문·체결·원장은 생성하지 않는다. DB 오류는 업무상 거절로 바꾸지 않는다. 커밋 결과가 불명확하면 다음 명령을 멈추고 확정 상태를 조회한다.

commands.recorded_at는 커밋 완료 시각이 아니라 명령의 기준 시각이다. 커밋 완료 로그는 실제 커밋 확인 후 남긴다. 미실행 단계를 완료 이벤트로 미리 저장하지 않는다.

## 파티션과 외래 키

월별 분할 대상은 trades, account_trades, ledger_transactions, ledger_entries, transaction_events, admin_audit_logs다. 업무 데이터는 commands.recorded_at를 동일하게 복사하고, 감사로그는 occurred_at로 분할한다. 월 경계는 UTC 기준이다.

체결 테이블의 기본 키는 `(recorded_at, id)`다. 원장 항목 등 연관 자료도 날짜와 ID를 함께 사용한다. V46부터 물리 외래 키는 없으며 원장 저장 시 명령 ID와 기준 시각을 Java에서 확인한다. 앱 DB 역할은 다른 자료가 참조하는 식별자 컬럼의 변경을 허용하지 않는다.

UUID만으로는 날짜 파티션을 좁힐 수 없다. 거래 검색은 기간을 받고, command_id가 있으면 일반 테이블 commands에서 recorded_at를 먼저 찾는다. 주문·체결 상세 링크와 API 커서에는 필요한 기준 시각을 함께 제공한다. 기간 없는 UUID 검색은 여러 파티션을 확인할 수 있으며 즉시 응답을 보장하지 않는다.

명령의 결과·중복 방지 정보는 월별 분할하지 않는다. `(actor_id, request_id)`의 전 기간 유일성을 유지한다. 이 테이블 또한 무한히 작지는 않으므로 보존·분리 정책은 중복 방지 기간 계약과 함께 결정해야 한다.

파티션은 기준 연도 1월부터 5개 연도 전체(60개월)를 미리 준비한다. 개발 실행의 기본 기준은 현재 UTC 연도이며 PARTITION_START_YEAR로 명시할 수 있다. 예를 들어 2026년 기준이면 2026-01-01 이상 2031-01-01 미만이다. 이는 5년치 저장 공간 준비이며 5년 경과 자료의 자동 삭제 정책이 아니다. 재실행은 누락분만 추가하고 기존 월은 유지한다. 이 스크립트는 생성만 하며 자동 삭제하지 않는다. 초기 설치와 복구에서는 필요한 과거 월도 명시적으로 준비한다. 생성 작업의 잠금은 짧은 관리 구간에 실행하고 운영에서는 분리 생성 후 ATTACH 방식도 검토한다.

물리 외래 키를 제거해도 업무 관계는 남는다. account_trades, ledger_entries, ledger_transactions, trades 및 outbox가 참조하는 events의 관계를 고려한 별도 보관 절차가 필요하다. DROP/DETACH 전에 관련 자료의 보관 범위와 참조 점검을 확인한다. 앱 계정에는 이러한 DDL 권한이 없다.

## DB에서 막는 오류와 Java에서 검증할 규칙

| 규칙 | 책임 |
|---|---|
| 동일 실행 주체의 요청 키 중복 | commands UNIQUE |
| 같은 요청 키에 다른 명령 내용 | Java 정규화 + payload_hash 비교 |
| 고객 잔고 음수, NaN | DB CHECK/domain |
| 주문 수량 보존과 상태별 잔여량 | DB CHECK |
| 존재하지 않는 주문·시장·규칙 참조 | 업무 처리 중 조회·검증 + 삭제 제한 + 사후 참조 점검 |
| 명령과 체결·원장의 기준 시각 불일치 | 명령 시각 복사·원장 저장 전 확인 + 식별자 변경 제한 + 사후 참조 점검 |
| 자산별 원장 증감 합계 0 | Java 정산 검증 + 정기 SQL 대사 |
| 잔고 현재 값과 누적 원장 일치 | Java 동일 tx 갱신 + 재계산 대사 |
| BUY/SELL 주문 소유자와 account_trades 일치 | Java 체결 저장 로직 및 통합 테스트 |
| 가격 우선·접수 순서, 자기 체결 방지 | Java 체결 엔진 |
| 고객만 주문 가능, ADMIN principal과 admins 일치 | Java 인증·권한 검증 |
| 수수료 계산, 가격·수량 단위 | Java 규칙 검증 |
| 활성 주문+진행 중 출금 예약 합과 balances.reserved 일치 | Java 처리 + 복구 대사 |
| 과거 거래·원장·규칙의 수정 금지 | 운영 역할의 UPDATE/DELETE 권한 제한 |
| 다중 엔진 방지 | advisory lock + engine_state 행 잠금·epoch 프로토콜 |

여러 행의 합계는 일반 CHECK 제약으로 보장하지 않는다. 원장과 잔고를 트리거로 자동 갱신하지 않아 Java 코드에서 자산 이동을 읽을 수 있게 한다. 따라서 운영용 DB 계정에는 테이블별 최소 권한을 부여해야 한다. 마이그레이션 소유자와 런타임 계정 분리는 배포 단계의 필수 작업이다.

테스트 공급 계정과 EXTERNAL_CLEARING만 available 음수를 허용한다. 공급 계정 -100 / 고객 +100으로 테스트 발행의 반대 항목을 기록한다. 실제 자산 입출금은 본 스키마 범위 밖이다.

## 대용량 검색

사용자 주문은 `(account_id, created_at DESC, id DESC)`로 탐색하고 51건을 읽어 50건과 hasNext를 만든다. 커서에는 마지막 시각·ID, 고정된 검색 조건과 범위를 포함한다. SQL 값은 MyBatis `#{}` 바인딩을 사용한다.

사용자별 체결은 account_trades에서 먼저 페이지 크기만큼 읽은 뒤 날짜·체결 ID로 원본을 조인한다. 이 테이블은 임의로 늦게 갱신하는 캐시가 아니라 체결과 같은 트랜잭션에서 저장하는 조회 연결이다.

원장·체결·감사 이력에는 검색 기간을 요구한다. 인덱스가 있다고 모든 조건 조합이 빠른 것은 아니다. 대표 조회를 운영 규모 데이터로 EXPLAIN (ANALYZE, BUFFERS) 검증해야 한다. 현재 테스트는 성능 보증이 아니다.

명령 응답과 발송 본문은 별도 테이블로 분리해 목록에서 큰 JSON을 읽지 않는다. 집계는 market_daily_stats로 제공하고 기준 시각을 표시한다. 집계 갱신과 checkpoint는 한 트랜잭션에서 저장한다. UTC 일자별로 자산을 섞지 않고 시장 단위로 집계한다.

orders.created_at와 recorded_at는 갱신하지 않는다. 실시간 status 필터는 페이지 이동 중 변할 수 있으므로 커서 조회를 고정 스냅샷으로 설명하지 않는다. 회계 보고서의 일관된 시점 조회는 별도 작업이다.

## UUID 추적

- root_uuid: 최초 요청을 연결한다.
- uuid/execution_uuid: 현재 실행 구간이다.
- parent_uuid: 이 구간을 만든 상위 실행이다.
- sequence: 해당 실행 내부의 로그 순번이며 JSON 로그에 기록한다.
- transaction_sequence: 확정 명령 내부의 업무 이력 순번이며 DB에 기록한다.

HTTP를 포함한 모든 로그 행을 PostgreSQL에 저장하지 않는다. HTTP 부모 실행이 DB에 없을 수 있으므로 parent_uuid에는 실행 테이블 FK를 두지 않는다. 전체 진단 로그는 Kibana에서 조회한다.

Outbox 생성 시 생산자의 root/parent 정보를 저장한다. 최초 발송과 재시도는 각각 outbox_attempts에 새 UUID를 저장하고, 각 시도의 parent는 저장된 원래 생산자의 실행 UUID로 연결한다. MDC는 실행 시작 전에 설치하고 finally에서 이전 컨텍스트를 복원한다.

## 재시도와 동시 실행

발송 후보를 FOR UPDATE SKIP LOCKED로 확보한 뒤 PROCESSING, lease_owner, lease_until과 attempt를 짧은 트랜잭션으로 저장한다. DB 잠금을 해제한 다음 RestClient를 호출한다. 결과 갱신에는 현재 소유자와 시도 번호를 확인해 만료된 작업자의 쓰기를 거부한다.

lease 만료는 외부 호출 실패의 증명이 아니다. 이전 시도는 UNKNOWN으로 기록할 수 있으며 다음 시도는 같은 delivery_key로 외부 중복을 방지한다. 대상 시스템이 멱등성을 지원하지 않으면 결과 조회·대사 절차가 필요하다. 외부 전달의 exactly-once를 스키마만으로 보장하지 않는다.

## 운영과 검증 범위

테이블/인덱스 크기, 변경된 행 정리 상태, autovacuum, 파티션 부모 통계, 느린 조회를 관찰한다. 초기 초안 이후 실제 읽기 복제본·고객 이력 샤딩·분석 저장소·검증된 보관/복원이 추가됐다. 현재 구성은 [대용량 통합](../development/performance-ha/large-data.md)을 기준으로 읽는다. 아래 10월 검증 기록은 당시 범위이다.

2026년 10월 4일 로컬 PostgreSQL 16.14의 독립 임시 DB에서 생성 SQL과 파티션 생성, 14개 오류 차단 시나리오, 정상 체결·원장·발송 상태 변경 및 파티션 라우팅 검증을 통과했다. 파티션 생성 재실행도 확인했다. 목표 PostgreSQL 18, Flyway 실행, MyBatis 매핑, 거래 로직, 데이터 규모별 성능은 아직 검증하지 않았다.

테스트는 종료 시 ROLLBACK한다. 운영 DB에 테스트 스크립트를 실행하지 않는다.

## 실행 예시

빈 전용 개발 DB에서 순서대로 실행한다. 사용자와 DB 주소는 로컬 환경 변수로 설정한다.

```sh
psql -v ON_ERROR_STOP=1 -f src/main/resources/db/migration/V1__initial_schema.sql
psql -v ON_ERROR_STOP=1 -v start_month=2026-01-01 -v month_count=60 -f db/operations/create_partitions.sql
psql -v ON_ERROR_STOP=1 -f db/tests/schema_checks.sql
```

Java 구현에서는 커넥션의 기본 스키마를 exchange로 설정하거나 Mapper SQL에서 exchange 접두사를 사용한다. Flyway는 버전 관리만 담당하고, 미래 월의 파티션 준비는 운영 작업으로 분리한다.

## 공식 참고

- [PostgreSQL 파티셔닝과 유일성 제약](https://www.postgresql.org/docs/18/ddl-partitioning.html)
- [PostgreSQL 정리와 통계 관리](https://www.postgresql.org/docs/18/routine-vacuuming.html)
- [MyBatis XML 동적 SQL](https://mybatis.org/mybatis-3/dynamic-sql.html)

## 관리자 알림 재시도 (V5)

admin_outbox_retries에 관리자별 요청 ID와 확정 결과를 보존합니다. FAILED 행 잠금 → 발송 기회 1회 추가 → 결과·감사 기록을 하나의 트랜잭션으로 처리합니다. 거래 명령과 원장은 변경하지 않습니다. 실패 목록은 상태 조건의 부분 인덱스와 생성 시각·ID 커서를 사용합니다. [구현과 운영 절차](../development/outbox-retry-guide.md)를 참고하세요.

## 주문 단위 대사 조회 (V6)

새 테이블·컬럼 없이 조회 인덱스 두 개와 관리자 권한을 추가합니다. `idx_orders_account_reservation`은 계정·예약 자산의 활성 주문 합계용이고, `idx_ledger_transactions_trade`는 체결과 정산 원장 연결용입니다. 대용량 운영 환경에서의 인덱스 생성은 잠금·실행 시간 검토가 필요합니다. 현재 대사 범위와 전체 잔고 대사에 필요한 개시 원장은 [주문 대사 안내](../development/reconciliation-guide.md)를 참고하세요.

## 개발 개시 원장과 잔고 대사

새 스키마 없이 기존 SYSTEM 실행 주체, TEST_FUNDING 계정·명령·원장 유형을 사용합니다. `dev/opening-ledger.sql`은 고정 초기 자금으로 기존 잔고와 원장 차이를 설명할 수 있을 때만 원장을 보완하고, 고객 잔고는 변경하지 않습니다. 계정·자산별 전체 원장 집계는 기존 `idx_ledger_entries_account_page`를 활용하는 조건으로 조회합니다. 과거 파티션이 모두 연결·보관되어 있어야 하며, 요약 기준점이나 아카이브 연계는 아직 구현하지 않았습니다. [개시 원장과 잔고 대사 안내](../development/balance-reconciliation-guide.md)를 참고하세요.

정기 점검은 `balance_check_batches`와 `balance_check_issues`에서 회차·진행 위치·불일치·실패 증거를 보존합니다. [실행 및 실패 처리](../development/scheduled-balance-check-guide.md)를 참고합니다.

## 입출금 저장 기반 (V12)

[7개 추가 테이블과 기존 제약 변경](deposit-withdrawal-design.md)을 구현했습니다. 현재 스키마에 포함됩니다. 외부 이동 반대 계정, 기존 원장 유형, 주문+출금 예약 대사를 함께 변경했습니다. [모의 입금 내부 명령](../development/deposit-guide.md)을 추가했으며 [출금 내부 명령과 관리자 변경 권한](../development/withdrawal-request-guide.md)도 추가했습니다. V13은 권한 데이터만 추가하며 테이블·컬럼 수는 그대로입니다. API·화면·외부 전송은 후속입니다. [구현 범위](../development/transfer-foundation-guide.md)를 참고합니다.

V14는 WITHDRAWAL_READ 권한과 idx_withdrawals_created 인덱스를 추가합니다. 테이블·컬럼 수는 39개·334개로 유지합니다. 출금 API와 관리자 화면을 연결했으며 외부 전송은 후속입니다.

V15는 모의 공급자용 simulated_wallet.transfers(4컬럼)만 추가합니다. exchange 스키마의 39개 테이블/334개 컬럼은 유지됩니다. 공급자 접수는 거래 원장과 별도 커밋으로 보존합니다.

V16은 operational_alerts의 경보 종류 제약에 출금 점검 사유 3개를 추가합니다. 테이블·컬럼 수는 변하지 않습니다.

V17은 simulated_wallet.deposits 1개 테이블(13컬럼)과 관찰값 revision 트리거, DEPOSIT_READ 권한·입금 기간 인덱스를 추가합니다. exchange 스키마 테이블·컬럼 수는 그대로입니다.

V18은 관리자 요청형 입출금 점검 회차 transfer_check_batches(15컬럼)와 저장 결과 transfer_check_results(8컬럼)를 추가합니다. 기존 입출금 상태·금액은 변경하지 않습니다. [일괄 대사 안내](../development/transfer-batch-guide.md)를 참고합니다.

V19는 transfer_check_batches.last_progress_at을 추가하고 입출금 점검 경보 세 종류와 감지용 인덱스를 연결합니다. source_id는 해당 점검 회차 ID이며 FK는 없습니다. [경보 기준](../development/transfer-batch-alert-guide.md).

V20은 transfer_result_notes(10컬럼)를 추가합니다. 회차+입출금의 저장 결과에 운영 기록을 연결하고 원래 결과·금액은 변경하지 않습니다. [확인·조치 이력](../development/transfer-result-notes-guide.md).


## V27: 시작 자금 기록

`bitcoin_wallet_openings`는 지갑 비교에 쓸 시작 자금·근거·변경 이유를 보관합니다. 기존 기록을 덮어쓰지 않고 새 행을 추가합니다. 최신 기준은 지갑 RPC 주소와 청산 계정별로 찾습니다. `admins`와 `accounts`를 참조하고 금액은 음수를 허용하지 않습니다. 고객 잔고나 원장을 생성하는 테이블이 아닙니다. 자세한 입력칸은 [컬럼 사전](columns.md), 사용 순서는 [시작 자금 안내](../development/bitcoin-opening-guide.md)를 봅니다. 현재 스키마는 V1~V27 migration 전체가 기준입니다.


2026-11-27 V46 적용 전 기록: [기존 PK/FK 목록](key-audit-2026-11-27.csv)은 논리 테이블92개·PK92개·FK147개였던 과거 상태다. 현재 상태와 보완 장치는 [외래 키 제거 안내](../development/performance-ha/database-no-fk-tuning.md), 쉬운 교육은 [DB 교육자료](../learning/database-large-data.txt)를 따른다. 최종 스키마는 V46까지의 migration 전체를 기준으로 한다.
