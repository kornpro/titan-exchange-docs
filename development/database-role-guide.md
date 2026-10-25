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

Java 25 JAVA_HOME, Docker, Python 3.9 이상, 준비된 Gradle 의존성과 PostgreSQL 이미지가 필요합니다.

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

이 시험은 권한 분리를 독립적으로 확인하기 위해 localhost HTTP와 일반 JDBC를 사용합니다. TLS를 검증한 리허설과 별개이며 스테이징 설정 검사 PASS나 운영 TLS 구성으로 표시하지 않습니다. 운영에서는 역할 분리와 TLS를 함께 적용해야 합니다.

실제 주문·체결·정산 전체를 이번 앱 계정으로 실행한 것은 아닙니다. 새 일반 테이블의 기본 권한은 확인했지만 실제 월별 파티션 생성과 해당 파티션으로의 거래 저장도 다음 검증입니다. 현재 첫 프로세스는 앱을 이용한 migration 실험이며 독립 운영 배포 도구를 제공한 것은 아닙니다. 앱이 스키마 변경 계정으로 전환할 수 없음을 확인했어도 비밀 관리·운영 배포 설정 검토가 없어지는 것은 아닙니다.

다음은 분리한 계정으로 실제 주문·정산과 파티션 준비를 검증하는 작업입니다. 이후 실제 인증·외부 수신처 연결로 이어갑니다.

## 최종 검증 기록

실행 `roles-8a6927e99b554a4e83d36a35e93b076b`는 전체 PASS, 컨테이너 REMOVED입니다. 소스 HEAD c83c96e에서 도구·SQL 작업 중 실행하여 working_tree_dirty=true로 기록했습니다. 도구와 두 SQL의 기록 해시가 최종 파일과 일치합니다. 스테이징 도구 테스트 21개와 기존 배포 검토 테스트 14개, 총 35개가 통과했습니다. 새 판정 테스트 3개는 기존 CI의 staging 테스트 검색에 포함됩니다. 전체 역할 리허설은 수동 실행이며 운영 DB에 적용하지 않았습니다.
