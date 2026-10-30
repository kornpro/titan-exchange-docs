# 첫 Java 구현을 읽는 순서

설치·실행은 [IntelliJ 개발 환경 안내](environment/README.md)를 따릅니다. 이 문서는 시장 목록부터 코드를 읽는 자료이며 전체 최신 기능 목록은 [v1 안내](v1-overview.md)입니다.

## 지금 실행되는 기능

첫 기능은 `GET /v1/markets?size=50` 시장 목록입니다. 기본 설정에서는 공개 조회만 허용합니다. JWT 설정과 엔진을 활성화하면 주문·취소 API도 사용할 수 있습니다. [고객 API 설정](order-api-guide.md). 먼저 빌드·DB·로그·조회가 연결되는 작은 흐름을 검증했습니다.

1. `TitanExchangeApplication`: 서버 시작.
2. `Slf4jMDCFilter`: 요청별 서버 UUID를 발급하고 응답의 X-Header-Token에 넣습니다.
3. `SecurityConfiguration`: 기본값은 공개 조회만 허용합니다. 고객 API 활성화 시 JWT와 작업 권한을 검증합니다.
4. `MarketController`: cursor와 size를 받습니다.
5. `MarketQueryService`: 입력을 검사하고 요청 수보다 한 행 더 읽습니다.
6. `MarketMapper`와 `MarketMapper.xml`: 실제 SQL을 실행합니다.
7. `MarketPage`: items, nextCursor, hasNext를 반환합니다.

## 시장 목록 페이징

시장은 UNIQUE인 symbol을 오름차순으로 읽습니다. 2건 요청에 A/B/C가 조회되면 A/B만 반환하고 nextCursor는 B입니다. 다음 요청은 `symbol > B`에서 시작합니다. 마지막 페이지의 nextCursor는 null입니다. COUNT나 OFFSET은 사용하지 않습니다. 기존 symbol UNIQUE 인덱스를 사용합니다.

시장 목록에는 사용자·기간·상태 검색 조건이 없어 symbol 자체를 커서로 사용합니다. 커서는 권한 증명이 아닙니다. 주문·체결 조회는 시간+ID 복합 커서와 검색 조건 검증을 별도로 구현했습니다. 이 시장용 커서를 모든 목록에 그대로 적용하지 않습니다. 조회 중 시장 추가·이름 변경이 있으면 고정 스냅샷이 아닙니다.

## 로그

동기 호출은 같은 uuid, 작업 분기는 새 uuid를 사용합니다. TracedTask.child는 제출하는 스레드에서 호출하고, 반환된 Runnable을 실행기에 제출합니다. 같은 Runnable을 재실행하면 거절하며 재시도는 새 래퍼를 생성합니다. 이 클래스는 추적 래퍼이며 실행기·거래 큐·재시도 정책 자체는 아닙니다.

MdcScope는 종료 시 이전 MDC를 복원합니다. TraceSequenceFilter는 해당 실행에서 발생하는 로그에 증가 순번을 넣습니다. 로그 활성화 확인이나 필터링 때문에 번호가 건너뛸 수 있지만 역순으로 감소하지 않습니다. 서버 시작 등 요청 밖의 로그에는 UUID가 없습니다. 외부에서 전달한 UUID와 사용자 헤더를 내부 식별자로 신뢰하지 않습니다.

ECS JSON은 표준 출력으로 나갑니다. `ops/logging/index-template.json`은 수집기 구축 시 사용할 매핑 초안입니다. sequence를 long으로 지정해야 1, 2, 10 순으로 정렬합니다. 로컬 Kibana·Elasticsearch·Filebeat 연결은 구현했습니다. [실행 안내](kibana-guide.md)를 따르며 모든 장애 상황에서 무손실 수집을 보장하는 것은 아닙니다.

## 실행과 테스트

소스 README의 빠른 실행을 따릅니다. JDK 25, Gradle Wrapper, PostgreSQL이 필요합니다. 최소 API 실행의 빈 DB에는 시장이 없습니다. 통합 실행 `dev/start.sh`는 로컬 예제 시장·계정을 준비합니다. 두 실행 방식을 구분합니다.

`./gradlew build`는 DB 없이 단위 테스트와 JAR 빌드를 수행합니다. `./gradlew databaseTest`는 TEST_DB_URL/USER/PASSWORD로 지정한 전용 DB를 사용하며 Flyway, MyBatis XML, 실제 HTTP 응답과 JSON 추적 로그를 검증합니다. 거래 테스트는 테이블을 비우고 fixture를 다시 만드므로 반드시 전용 titan_test DB를 사용합니다. 스키마 마이그레이션은 남습니다.

첫 기본 구현은 로컬 PostgreSQL 16.14 및 GitHub Actions PostgreSQL 18.1에서 테스트 11개를 통과했습니다. 이후 정산·엔진 장애 복구 검증을 추가했습니다. 최신 검증 범위는 [엔진 안내](engine-guide.md)를 참고하세요. 서비스 처리량 검증은 남아 있습니다.

## 다음 구현 순서

1. **완료:** Spring·DB에 의존하지 않는 지정가 체결 계산과 업무 규칙 테스트. [구현 설명](matching-guide.md)
2. **완료:** 명령 중복 방지와 TransactionTemplate 기반 잔고·원장 확정. [구현 설명](settlement-guide.md).
3. **완료:** 제한된 거래 큐, 커밋 후 주문장 반영, 재시작 복구와 장애 검증. [구현 설명](engine-guide.md).
4. **완료:** JWT 인증·본인 주문 상세·요청 결과·잔여 주문 취소. [구현 설명](order-api-guide.md). 주문·체결 목록 검색도 [커서 페이징](history-guide.md)으로 구현했습니다. [본인 잔고 조회](balance-guide.md)도 구현했습니다. [Outbox 발송·재시도](outbox-guide.md)도 제한된 작업자와 RestClient로 구현했습니다. 로컬 Python HTTPS 수신기 연결은 구현했으며 운영 파트너 연결은 별도입니다.
5. 관리자 화면, Elasticsearch 수집과 Kibana 검색 화면.

검증 기록: [첫 PostgreSQL 18.1 CI 성공](https://github.com/kornpro/titan-exchange/actions/runs/37719167418).

## 실제 인증을 포함한 로컬 실습

[개발 환경 통합 안내](local-integration-guide.md)에 따라 별도 DB, Keycloak, HTTPS 알림 수신기를 시작하고 주문부터 관리자 재시도까지 확인할 수 있습니다.
