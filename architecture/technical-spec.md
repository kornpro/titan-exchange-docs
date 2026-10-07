# 통합 기술 스펙

## 목표 구성

| 항목 | 결정 |
|---|---|
| 언어/JDK | Java 25 / Eclipse Temurin |
| 빌드 | Gradle 9.x 최소 9.1, Groovy DSL, Wrapper, Java Toolchain |
| 서버 | Spring Boot 4.1.x, Spring MVC, 내장 Tomcat |
| DB | PostgreSQL 18.x |
| DB 접근 | MyBatis Mapper 인터페이스 + XML |
| 트랜잭션 | TransactionTemplate와 동일 DataSource |
| DB 운영 | HikariCP, Flyway SQL |
| 외부 HTTP | RestClient |
| 비동기 | ArrayBlockingQueue + 단일 거래 스레드, Outbox + 제한된 작업 풀 |
| 화면 | Thymeleaf, Bootstrap 5, 필요한 범위의 jQuery |
| 로그 | SLF4J, Logback, MDC, ECS 기반 JSON, Elasticsearch/Kibana |
| 검증 | JUnit Jupiter, AssertJ, Testcontainers PostgreSQL, MockMvc, ArchUnit |
| 형식/상태 | Spotless 및 Google Java Format, Actuator, Micrometer |
| 실행 | 단일 JAR, 로컬 Docker Compose, JVM Docker 이미지 |

이는 목표 조합입니다. 정확한 패치 버전과 MyBatis Starter의 Boot 4.1 호환성은 프로젝트 초기화 때 빌드로 검증해 고정합니다. 현재 Java 프로젝트나 의존성 잠금 파일은 생성되지 않았습니다. latest와 동적 버전은 사용하지 않습니다.

## 구조

api / admin / trading / matching / account / storage / integration / notification / logging / config로 책임을 구분합니다. 단일 Gradle 프로젝트이며 체결·정산 계산은 HTTP·Spring·DB에 의존하지 않습니다.

## 처리

모든 시장의 자산 변경은 단일 거래 스레드가 담당합니다. 조회와 HTTP 수신, 외부 발송은 별도 실행합니다. 메모리 주문장은 거래 스레드만 접근하며 TreeMap, LinkedHashMap, HashMap을 사용합니다. CompletableFuture는 결과 전달용입니다.

계산 결과를 DB에 확정한 뒤 주문장을 갱신합니다. 거래 스레드에서 TransactionTemplate을 시작하며 HTTP 트랜잭션이 작업 큐로 전파된다고 가정하지 않습니다. 외부 HTTP 호출 중 DB 트랜잭션을 유지하지 않습니다.

## 제외 기술

JdbcClient 선택은 MyBatis로 대체되었습니다. JPA, Lombok, WebClient/리액티브, Kafka, Redis, Rust, Disruptor, 자체 Lock-Free, Kubernetes, Preview 기능은 첫 버전에서 사용하지 않습니다. 측정된 필요가 생길 때 재검토합니다.
