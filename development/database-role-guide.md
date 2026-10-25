# 앱 실행 계정과 스키마 변경 계정 분리

2026-10-25에 새 격리 DB에서 역할 분리와 실제 앱 시작을 검증했습니다. 운영 DB의 계정이나 권한은 변경하지 않았습니다.

## 두 계정의 역할

| 역할 | 허용 | 부여하지 않는 권한 |
|---|---|---|
| titan_migrator | DB 접속·스키마 생성, public에서 Flyway 이력 생성, 자신이 만든 스키마·테이블의 변경 및 권한 부여 | superuser·다른 DB 생성·역할 생성·복제·RLS 우회 |
| titan_app | DB 접속, exchange 사용, exchange 테이블 SELECT/INSERT/UPDATE/DELETE, 시퀀스 USAGE/SELECT | 스키마·테이블 생성/변경/삭제, TRUNCATE, 임시 테이블, migrator 역할 전환, Flyway 이력·모의 지갑 접근 |

이것은 DDL과 업무 데이터 작업을 나누는 첫 단계입니다. 앱은 exchange 전체 테이블의 DML 권한을 가지므로 최소한의 테이블별 권한·행별 정책까지 구현한 것은 아닙니다. 계정·관리자 권한·원장 테이블도 포함됩니다. 역할 분리가 업무 로직을 우회한 직접 데이터 변경까지 방지하는 것은 아닙니다.

## 제공하는 SQL

소스 저장소의 `db/operations/create_database_roles.sql`은 새 전용 DB에서 관리자 연결로 한 번 실행합니다. exchange·simulated_wallet 스키마 또는 public 테이블이 있으면 거절합니다. 역할이 이미 있어도 실패하며 트랜잭션이 롤백됩니다. 기존 운영 DB의 소유권이나 공유 역할을 자동 변환하는 스크립트가 아닙니다.

이 스크립트는 PUBLIC의 DB 접속·CREATE·TEMP 권한과 public 스키마 CREATE를 회수하고 두 역할에 필요한 권한을 부여합니다. 고정 역할 이름은 클러스터 전체에서 유일해야 합니다. 비밀번호는 포함하지 않으며 별도 비밀 관리 절차로 설정합니다.

`titan_migrator`로 Flyway를 실행한 뒤 `db/operations/grant_application_access.sql`을 같은 역할로 실행합니다. 현재 exchange 테이블·시퀀스에 앱 권한을 부여하고, 이후 **같은 소유자**가 exchange에 만드는 테이블·파티션·시퀀스에도 기본 권한을 적용합니다. 다른 소유자나 새 스키마에는 자동 적용되지 않습니다. migration 실패나 권한 부여 실패 시 앱 시작 단계로 넘어가지 않습니다.

## 실행 순서

1. 새 DB와 역할 생성, 비밀 관리 시스템에서 자격 정보 설정.
2. 배포용 프로세스에만 migrator 자격 정보를 공급하여 migration 수행.
3. 앱 권한 부여, 필요한 시장·계정·파티션 준비.
4. 배포용 프로세스 종료 및 자격 정보 분리.
5. 앱은 DB_USER=titan_app으로 실행하고 Flyway를 비활성화. migrator 자격 정보는 공급하지 않음.

기존 application.yml의 Flyway 기본값은 true로 유지합니다. 실제 실행 도구에서 `spring.flyway.enabled=false`를 명시해야 합니다. 지금 단계는 일반 운영 시작 명령이나 비밀 공급 도구까지 완성한 것이 아닙니다. 잘못된 구성으로 Flyway가 켜진 앱을 운영에 투입하지 않습니다.

## 격리 리허설

Java 25 JAVA_HOME, Docker, OpenSSL, Python 3.9 이상, 준비된 Gradle 의존성과 PostgreSQL 이미지가 필요합니다.

```sh
python3 dev/staging/role_rehearsal.py
```

외부 DB나 명령 인수는 받지 않습니다. 새 PostgreSQL 18.1·임시 포트·합성 계정만 사용합니다. 기존 개발 서버를 변경하지 않습니다. 테스트 편의를 위해 첫 앱 프로세스에서 Spring의 별도 Flyway 연결에 migrator를 공급하고 기본 datasource에는 titan_app을 사용합니다. migration이 끝나면 이 프로세스를 종료합니다. 두 번째 실제 앱 프로세스에는 migrator 자격 정보를 넣지 않고 Flyway를 끈 뒤 엔진을 시작합니다.

검증 항목은 다음과 같습니다.

- 업무·모의 지갑·Flyway 이력 테이블이 titan_migrator 소유인지 확인.
- 권한 설정 이후 만든 새 시험 테이블에서 앱 SELECT/INSERT/UPDATE/DELETE 성공 확인.
- exchange/public 테이블 생성, 임시 테이블, 스키마 생성, 테이블 변경·삭제, TRUNCATE, Flyway 이력·모의 지갑 읽기, migrator 전환, 역할 생성 등 11개 작업이 SQLSTATE 42501로 거절되는지 확인.
- 시험 테이블은 migrator가 삭제. 활성 FEE 계정만 준비한 빈 엔진에서 앱 readiness 200/UP 확인.
- 실제 앱 TCP DB 세션이 비슈퍼유저 titan_app인지 확인.
- 앱 종료 후 소유 라벨을 확인해 이번 컨테이너만 삭제. 정리 실패는 전체 FAILED.

실행 폴더 `dev/runtime/staging/roles-<UUID>`에 JAR·도구·SQL 해시, 커밋·작업 트리 변경 여부, 각 검사와 정리 결과를 저장합니다. migration.log와 runtime.log를 분리합니다. 이 폴더는 Git에서 제외합니다. 비밀번호는 격리 시험 전용입니다.

## 검증 한계와 다음 단계

최초 역할 시험은 localhost HTTP와 일반 JDBC로 수행했습니다. 현재 도구는 아래 통합 검증처럼 HTTPS와 JDBC verify-full을 기본 사용합니다. 스테이징 환경 변수 검사도 수행하지만 도구가 직접 설정한 JVM 옵션·실제 운영 설정 전체를 검사한다는 뜻은 아닙니다.

후속 검증에서 분리 앱 계정으로 지정가 주문·부분 체결·잔여 취소·수수료·원장·재요청을 실행했습니다. 월별 파티션 생성과 실제 저장 위치도 확인합니다. 모든 주문 유형·관리자 조작·입출금 권한을 검증한 것은 아닙니다. 현재 첫 프로세스는 앱을 이용한 migration 실험이며 독립 운영 배포 도구를 제공한 것은 아닙니다. 앱이 스키마 변경 계정으로 전환할 수 없음을 확인했어도 비밀 관리·운영 배포 설정 검토가 없어지는 것은 아닙니다.

DB 역할 분리와 TLS를 결합했습니다. [JWT HTTPS 거래 통합](role-jwt-http-guide.md)을 추가했습니다. [키 교체·JWKS 503 장애](jwks-rotation-guide.md)도 검증했습니다. 최초 키 조회 장애·응답 지연은 후속입니다. 실제 운영 인증 공급자·외부 수신처 연결은 별도입니다.

## 최종 검증 기록

실행 `roles-8a6927e99b554a4e83d36a35e93b076b`는 전체 PASS, 컨테이너 REMOVED입니다. 소스 HEAD c83c96e에서 도구·SQL 작업 중 실행하여 working_tree_dirty=true로 기록했습니다. 도구와 두 SQL의 기록 해시가 최종 파일과 일치합니다. 스테이징 도구 테스트 21개와 기존 배포 검토 테스트 14개, 총 35개가 통과했습니다. 새 판정 테스트 3개는 기존 CI의 staging 테스트 검색에 포함됩니다. 전체 역할 리허설은 수동 실행이며 운영 DB에 적용하지 않았습니다.

## 월별 파티션과 실제 거래 검증 추가

기존 빈 엔진 시작 검증 후 앱을 종료합니다. 앱 계정이 실제 `create_partitions.sql`을 실행하면 SQLSTATE 42501로 거절돼야 합니다. 이어 migrator 계정이 같은 SQL로 UTC 현재 월과 다음 월을 생성합니다. 6개 부모 테이블에 총 12개 파티션이 생기고, 소유자는 migrator이며 앱의 SELECT·INSERT 권한이 기본 권한 설정으로 부여되는지 확인합니다. DEFAULT 파티션은 만들지 않습니다.

`dev/staging/fixtures/role_trading_seed.sql`은 격리 DB에 합성 고객·자산·시장과 초기 잔고를 준비합니다. 이어 기존 `dev/opening-ledger.sql`로 초기 자금의 반대 원장도 기록합니다. 따라서 잔고와 원장의 비교에 초기 자금까지 포함됩니다. 두 준비 작업은 migrator 계정만 사용합니다. 원래 운영 SQL과 초기 자금 SQL은 변경하지 않았습니다.

테스트 진입점 `DatabaseRoleTradingProcess`는 보관한 JAR을 풀어 운영 클래스·의존성과 테스트 클래스 하나로 실행합니다. 일반 테스트 클래스 전체를 클래스패스에 넣지 않습니다. 이 프로세스에는 앱 계정만 전달하고 Flyway를 끕니다. 실제 Spring 거래 엔진에 내부 명령을 제출하며 인증된 HTTP 주문 API 시험은 아닙니다.

| 순서 | 입력·기대 결과 |
|---|---|
| 매수 | 가격 100, 수량 1. 대금과 수수료를 예약 |
| 매도 | 가격 90, 수량 0.4. 기존 매수 주문 가격 100에 체결 |
| 잔여 취소 | 매수 잔여 0.6을 취소하고 예약 해제 |
| 수수료 | 양쪽 0.1%. 체결 대금 40에서 매수·매도 각 0.04, 수수료 계정 총 0.08 |
| 재요청 | 같은 매수·매도·취소 요청을 반복해 기존 결과와 동일한지 확인 |
| 재시작 | 첫 거래 프로세스 종료 후 새 프로세스에서 같은 요청을 재제출. 식별자·결과·금액 보존과 새 엔진 epoch 확인 |

최종 매수자의 TQUOTE는 999959.96, TBASE는 0.4입니다. 매도자의 TBASE는 9999.6, TQUOTE는 39.96입니다. 예약은 모두 0이며 개시 원장을 포함한 명령 4개·주문 2개·체결 1개·Outbox 3개가 유지돼야 합니다. 거래별·자산별 원장 합계가 0이고 계정별 잔고가 원장 누계와 일치하는지 확인합니다.

trades·account_trades·ledger_transactions·ledger_entries의 실제 tableoid로 각 행이 기록 시각의 UTC 월별 파티션에 저장됐는지 검사합니다. transaction_events·admin_audit_logs도 월별 파티션을 생성하지만 이번 거래 검증에서 해당 두 테이블의 업무 행 생성까지 확인하지는 않습니다. 다음 월 파티션의 존재·권한은 확인하되 시간을 이동해 미래 월 거래를 실행하지는 않습니다.

결과에는 추가 SQL·테스트 진입점 해시와 trade/restart-replay 실행별 로그·결과를 남깁니다. 이번 시나리오는 권한 분리 계정의 지정가 거래 사례이며 전체 DB 회귀를 대체하지 않습니다.

후속 실행 `roles-92548d96b0f3469aa7db430f9b41d917`은 전체 PASS, 컨테이너 REMOVED입니다. 12개 월별 파티션 권한과 실제 저장 위치가 확인됐습니다. 거래 실행 epoch 2에서 재시작 epoch 3으로 증가했고 명령 4개·주문 2개·체결 1개·Outbox 3개와 기존 요청 식별자가 유지됐습니다. 실행 시 HEAD는 3f05f63이며 도구·진입점·fixture 작업 중이므로 working_tree_dirty=true입니다. 기록된 도구·진입점·SQL 해시를 최종 파일과 대조했습니다.

Java 단위 테스트 51개와 Python 도구 테스트 35개가 실패·오류·건너뜀 없이 통과했습니다. 전체 DB 회귀는 이번에 다시 실행하지 않았습니다. 새 Java 클래스는 리허설 진입점이며 일반 JUnit 테스트 개수에 포함되지 않습니다.

## 역할 분리·TLS 통합 검증 (2026-10-25)

현재 `role_rehearsal.py`는 하루 유효한 localhost 테스트 인증서를 생성하고 PostgreSQL TLS와 앱 HTTPS를 함께 켭니다. JDBC URL은 sslmode=verify-full과 이번 인증서를 사용합니다. OS나 JDK의 전역 신뢰 저장소는 바꾸지 않습니다. 개인키와 PKCS12는 0600, 실행 폴더는 소유자 전용으로 생성합니다.

migration용과 runtime용 환경 변수 각각에 기존 설정 검사를 적용합니다. migration용 JVM에만 별도 Flyway 계정을 전달하며, 이후 앱·거래·재시작 프로세스에는 앱 계정만 전달합니다. 기존 역할 생성·권한 부여·초기 데이터 준비 SQL은 변경하지 않았습니다. 관리 SQL은 여전히 컨테이너의 Unix socket으로 실행하며 해당 관리 연결의 TLS를 검증한 것은 아닙니다.

실제 앱의 HTTPS readiness 200을 확인하고, 신뢰하지 않는 인증서와 잘못된 호스트명은 거절되는지 검사합니다. DB의 pg_stat_activity·pg_roles·pg_stat_ssl을 함께 조회해 앱 TCP 세션이 하나 이상이고 모두 비슈퍼유저 titan_app이며 ssl=true인지 확인합니다.

실제 거래 테스트 진입점도 현재 JDBC 연결의 pg_stat_ssl을 조회해 TLS 사용을 확인합니다. 거래와 재시작 결과에 tls=true를 남깁니다. 기존 부분 체결·잔여 취소·수수료·원장 대사·파티션 저장 위치·동일 요청 재처리 검증을 같은 구성에서 모두 수행합니다. 결과 scope는 ISOLATED_DATABASE_ROLES_TLS입니다.

이 시험은 앱 HTTPS와 JDBC TLS·역할 분리를 결합한 로컬 증거입니다. 고객 주문은 아직 내부 엔진 호출이고, HTTPS 호출은 상태 점검에 한정됩니다. 실제 인증 공급자·프록시·인증서 갱신·운영 비밀 공급·클라이언트 인증서(mTLS) 검증은 아닙니다. PostgreSQL이 모든 비TLS 접속을 거절하는 서버 정책도 이번에는 설정하지 않았습니다. 잘못된 DB CA·호스트명에 대한 JDBC 시작 거절은 별도 연결 리허설의 검증 범위입니다.

통합 실행 `roles-686d0d48d3ab4061af490bb57670a2d0`은 전체 PASS, 컨테이너 REMOVED입니다. migration/runtime 환경 검사, HTTPS 정상·거절, 비슈퍼유저 앱 TLS 세션, 파티션·거래·재시작이 모두 통과했습니다. 거래와 재시작 결과 모두 tls=true이며 명령 4개·주문 2개·체결 1개·Outbox 3개가 유지됐습니다. 실행 HEAD는 03afee1, 도구 변경 중이어서 working_tree_dirty=true입니다. 도구·Java 진입점 해시는 최종 파일과 대조했습니다. Java 단위 51개와 Python 도구 35개가 통과했습니다. 전체 DB 회귀는 다시 실행하지 않았습니다.

## JWT HTTP 후속 검증

[JWT HTTPS 거래 통합](role-jwt-http-guide.md)부터는 거래 진입점이 직접 엔진을 호출하지 않고 실제 고객 HTTPS 주문·취소 API를 사용합니다. 앞선 실행 기록의 내부 엔진 호출 제한은 해당 과거 실행에 대한 설명입니다. 현재는 테스트 HTTPS JWKS에서 공개키를 조회하는 실제 JWT 검증, 8개 인증 거절·업무 행 불변, 주문 조회 소유권까지 함께 확인합니다.
