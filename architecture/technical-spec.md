# 통합 기술 스펙

Java는 업무 규칙을 쓰는 언어, Spring은 요청과 보안을 연결하는 틀, PostgreSQL은 기록 보관소, MyBatis는 SQL 실행 연결 도구입니다. Gradle은 빌드·테스트를 실행하고 Thymeleaf는 화면을 만듭니다. 도구 이름보다 역할부터 기억하세요. [도구별 쉬운 설명](../learning/start-here.txt)의 17번에 정리했습니다.


## 목표 구성

| 항목 | 결정 |
|---|---|
| 언어/JDK | Java 25 / Eclipse Temurin |
| 빌드 | Gradle 9.1.0, Groovy DSL, Wrapper, Java Toolchain |
| 서버 | Spring Boot 4.1.1, Spring MVC, 내장 Tomcat |
| DB | PostgreSQL 18.x |
| DB 접근 | MyBatis Starter 4.1.0, Mapper 인터페이스 + XML |
| 트랜잭션 | TransactionTemplate와 동일 DataSource |
| DB 운영 | HikariCP, Flyway SQL |
| 외부 HTTP | RestClient |
| 비동기 | ArrayBlockingQueue + 단일 거래 스레드, Outbox + 제한된 작업 풀 |
| 화면 | Thymeleaf, Bootstrap 5, 필요한 범위의 jQuery |
| 로그 | SLF4J, Logback, MDC, ECS 기반 JSON, Elasticsearch/Kibana |
| 검증 | JUnit Jupiter, AssertJ, Testcontainers PostgreSQL, MockMvc, ArchUnit |
| 형식/상태 | Spotless 및 Google Java Format, Actuator, Micrometer |
| 실행 | 단일 JAR, 로컬 Docker Compose, JVM Docker 이미지 |

Java 25, Gradle 9.1.0, Spring Boot 4.1.1, MyBatis Starter 4.1.0 조합의 빌드와 PostgreSQL 16.14 통합 테스트를 통과했습니다. Gradle Wrapper에 배포 체크섬을 지정했고, 의존성 잠금 파일을 추가했습니다. PostgreSQL 18.1은 Compose와 CI 대상으로 지정했으며 CI에서도 동일한 검증을 통과했습니다.

표는 구현과 목표가 섞인 전체 설계입니다. 현재 구현 범위는 시장 조회, Flyway, HTTP 보안 기본 차단, MDC 추적, 순수 Java 지정가 체결 계획 계산, 내부 주문 트랜잭션과 원장·Outbox 저장입니다. 거래 큐, 단일 스레드, IndexedOrderBook과 재시작 복구를 추가했습니다. 계산용 OrderBookSnapshot은 참고·검증 모델로 유지합니다. RestClient 기반 Outbox 발송기와 재시도·소유권 만료 복구를 추가했습니다. 관리자 화면, Testcontainers, ArchUnit, Spotless 자동화 및 수집기는 아직 추가하지 않았습니다. 초기 테스트는 명시적인 전용 PostgreSQL URL을 사용하는 별도 databaseTest 작업으로 제공합니다.

호환성 근거: [Spring Boot 요구사항](https://docs.spring.io/spring-boot/system-requirements.html), [MyBatis 릴리스](https://github.com/mybatis/spring-boot-starter/releases). 실제 검증 버전은 소스의 build.gradle 및 gradle.lockfile을 기준으로 합니다.

## 구조

market(현재 공개 조회) / api / admin / trading / matching / account / storage / integration / notification / logging / config로 책임을 구분합니다. 단일 Gradle 프로젝트이며 체결·정산 계산은 HTTP·Spring·DB에 의존하지 않습니다.

## 처리

모든 시장의 자산 변경은 단일 거래 스레드가 담당합니다. 조회와 HTTP 수신, 외부 발송은 별도 실행합니다. 메모리 주문장은 거래 스레드만 접근하며 가격과 접수 순번의 TreeMap, 주문 ID의 HashMap을 사용합니다. CompletableFuture는 OrderTicket 내부의 결과 전달에만 사용하며 외부 콜백은 노출하지 않습니다.

계산 결과를 DB에 확정한 뒤 주문장을 갱신합니다. 거래 스레드에서 TransactionTemplate을 시작하며 HTTP 트랜잭션이 작업 큐로 전파된다고 가정하지 않습니다. 외부 HTTP 호출 중 DB 트랜잭션을 유지하지 않습니다.

## 제외 기술

JdbcClient 선택은 MyBatis로 대체되었습니다. JPA, Lombok, WebClient/리액티브, Kafka, Redis, Rust, Disruptor, 자체 Lock-Free, Kubernetes, Preview 기능은 첫 버전에서 사용하지 않습니다. 측정된 필요가 생길 때 재검토합니다.

현재 내부 TradingEngine은 큐, 메모리 주문장, advisory lock/epoch 소유권을 구현했습니다. OrderTransactionService는 DB 트랜잭션을 담당하며 엔진 소유권과 명령 순번을 대조합니다. [엔진 읽기](../development/engine-guide.md). [현재 저장 흐름](../development/settlement-guide.md).

## 고객 인증과 취소 구현

Spring Security OAuth2 Resource Server로 JWT 서명·issuer·audience·시간 조건을 검증합니다. 발급 서버 주소를 고객 요청에서 받지 않습니다. 검증된 issuer/subject를 principals와 accounts에 연결한 뒤 거래 큐에 제출합니다. 고객 API는 세션 없이 Bearer 헤더만 사용하며 기본 비활성입니다. 관리자 로그인은 별도 후속 작업입니다. [설정과 코드 흐름](../development/order-api-guide.md).

## 고객 목록 조회 구현

주문·체결 목록은 기간을 최대 31일로 제한하고 고객별 시각+ID 인덱스를 이용하는 커서 페이징입니다. MyBatis XML에서 고객·기간·선택 필터·커서·정렬·개수 제한을 직접 확인할 수 있습니다. 추가 공통 검색 프레임워크는 도입하지 않았습니다. [코드 읽기](../development/history-guide.md).
