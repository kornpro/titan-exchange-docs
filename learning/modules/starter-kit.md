# 프리랜서용 Spring Boot 스타터

## 어떤 일을 하나요?

고객 포털에서 작업 메모를 저장하고, 목록 화면에서는 20건씩, 내보내기에서는 ID 순으로 계속 읽습니다. 계약에 따라 결과를 외부 REST, 메시지 큐, 이메일 등으로 전달하는 실습을 제공합니다. Phase 1 코드는 `starter-kit/backend-spring` 폴더 단독으로 열고 실행할 수 있습니다.

## 용어를 쉽게 풀면

- 엔티티와 Repository는 JPA가 객체를 테이블로 연결하는 방식입니다. DAO와 Mapper는 SQL과 값을 직접 연결합니다.
- 읽기 풀은 조회 연결을 관리합니다. 쓰기 풀은 저장, 스키마 변경, 최신 쓰기 결과가 필요한 읽기에 사용합니다.
- 요청 ID는 한 번의 HTTP 요청이나 사건을 로그에서 찾는 표식입니다. 처리 키는 같은 사건으로 업무 쓰기를 두 번 시작하지 않게 하는 DB 키입니다.
- 커서는 다음 페이지가 시작하는 위치입니다. 예를 들어 마지막 ID가 11인 경우 다음 요청에서 11보다 큰 ID부터 읽습니다.

## 실제 처리 순서

1. 요청 ID 필터 → Spring Security 세션·CSRF 검사 → 컨트롤러의 `@Valid` 검증 → 공통 응답. 서블릿 컨테이너가 오류를 다시 전달하면 `ApiErrorController`가 같은 응답 형식과 원래 HTTP 상태를 반환합니다.
2. JPA 또는 MyBatis → 트랜잭션의 읽기 전용 상태에 따라 첫 SQL에서 커넥션 선택. Flyway는 쓰기 연결 사용.
3. 업무 서비스에서 필요할 때 연동 Bean 호출. 메시지를 소비하면 처리 키와 업무 쓰기를 함께 확정한 후 브로커에 확인.
4. 파일은 UUID로 저장합니다. 이미지 요청은 PNG/JPEG 및 픽셀 수를 검사한 뒤 PNG 썸네일을 생성합니다.

## 주요 클래스는 무엇을 맡나요?

| 코드 | 맡은 일 |
| --- | --- |
| `ApiResponse`, `GlobalExceptionHandler`, `ApiErrorController`, `BaseTimeEntity` | HTTP 응답 모양·검증 오류·서블릿 오류 디스패치·JPA 시각 |
| `PageRequestDto`, `PageResponseDto`, `CursorRequestDto`, `CursorResponseDto` | 0 기반 페이지와 커서 경계 |
| `DataSourceConfiguration`, `JpaPersistenceConfiguration`, `BaseJpaRepository`, `JpaPages` | 읽기·쓰기 풀, JPA와 MyBatis가 참여하는 트랜잭션, JPA Repository와 페이지 변환 |
| `BaseDao`, `CrudMapper`, `AbstractMyBatisDao`, `WorkNoteMapper` | MyBatis 공통 CRUD·카운트·페이지와 도메인 SQL |
| `SessionSecurityConfiguration`, `SessionAuthController`, `SampleAccounts` | 세션, CSRF, CORS, 로그인 계정 확장 위치 |
| `LocalUploadStore`, `UploadController`, `ImageUtils` | 멀티파트 파일 기록과 PNG 썸네일 |
| `RequestTraceFilter`, `PartnerRequestTrace`, `BoundedWorkConfiguration`, `ProcessedEventStore` | 요청 ID, 외부 HTTP 기록, 작업 대기열, 중복 메시지 방지 |
| `integration-support` | Redis, Kafka, RabbitMQ, SMTP, RestClient/웹훅, OAuth2, S3, SQS, SNS, MongoDB, Elasticsearch, SFTP |

## 공통 처리와 업무별 처리

SQL 조건, 이벤트 키, 의료·결제 등 고객사의 권한과 업무 규칙은 도메인 코드에서 정의합니다. 공통 모듈은 데이터 접근 경계와 입력·출력, 전송 클라이언트를 제공합니다. 인터페이스 프로젝트에서 재사용 가치가 있는 흐름을 검토해 반영한 내용을 사용 가이드에서 확인합니다. [인터페이스 적용 패턴](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/docs/INTERFACE_PATTERNS.md)

## 고장 나거나 중복 요청이 오면

- 잘못된 요청은 오류 코드를 반환합니다. 서블릿의 `/error`는 원래 상태를 보존하며 공개 오류 메시지를 사용합니다. 세션은 해당 프로세스의 `HttpSession`에서 관리합니다.
- 읽기 엔드포인트를 켠 경우 복제 지연이 허용되는 조회에 사용합니다. 쓰기 트랜잭션 안의 조회는 쓰기 풀을 유지합니다.
- MyBatis 배치가 두 번째 청크에서 실패하면 첫 청크와 같은 트랜잭션의 JPA 쓰기도 롤백됩니다. 사건 키는 업무 트랜잭션이 롤백될 때 함께 지워집니다.
- 대기열이 차면 새 작업 요청을 거절합니다. 외부 서비스의 처리 여부가 모호하면 업무 식별자로 이전 상태를 조회한 뒤 재시도합니다.

## 어디를 고치고 어떻게 활용하나요?

Gradle Wrapper, 모듈 빌드 설정, `.env.example`, `compose.yml`을 함께 복사합니다. `SampleAccounts`와 Flyway 샘플 스키마를 업무에 맞게 교체합니다. 패키지 변경 시 Mapper XML의 위치와 namespace를 같이 갱신합니다. [독립 실행 안내](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/README.md) · [페이징·파일·유틸리티 실습](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/docs/USAGE_GUIDE.md) · [외부 연동 안내](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/docs/INTEGRATIONS.md)

오류 처리 클래스와 보안 설정을 복사하는 순서, 오류의 재현 방법, 후속 레퍼런스 네 가지를 확인할 수 있습니다. [서블릿 오류 응답 복사 가이드](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/docs/ERROR_HANDLING.md) · [후속 레퍼런스 우선순위](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/docs/NEXT_REFERENCES.md)

## 검증 범위

실행과 애플리케이션 통합 테스트는 실제 PostgreSQL을 사용합니다. Redis도 전용 컨테이너로 TTL, 조회, 삭제를 확인합니다. `ApiErrorHttpTest`는 실제 Tomcat 포트에서 `sendError`와 미처리 서블릿 예외를 재현하고 원래 HTTP 상태와 오류 코드를 확인합니다. Kafka, RabbitMQ, SMTP, AWS, MongoDB, Elasticsearch, SFTP 등 나머지 외부 서비스는 단위 테스트와 호출 계약 범위에서 확인합니다. 검증용 PostgreSQL 인스턴스 사이의 복제 설정은 별도 배포 작업입니다.

## Java 소스 범위

- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/ApiResponse.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/ApiResponse.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/BusinessException.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/BusinessException.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/ErrorCode.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/ErrorCode.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/GlobalExceptionHandler.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/api/GlobalExceptionHandler.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/CursorRequestDto.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/CursorRequestDto.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/CursorResponseDto.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/CursorResponseDto.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/PageRequestDto.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/PageRequestDto.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/PageResponseDto.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/page/PageResponseDto.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/persistence/BaseTimeEntity.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/persistence/BaseTimeEntity.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/runtime/BoundedWorkConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/runtime/BoundedWorkConfiguration.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/runtime/RequestIds.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/runtime/RequestIds.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/runtime/RequestTraceFilter.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/runtime/RequestTraceFilter.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/CollectionUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/CollectionUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/CryptoUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/CryptoUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/DateTimeUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/DateTimeUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/FileUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/FileUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/IdUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/IdUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/ImageUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/ImageUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/JsonUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/JsonUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/MapBuilder.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/MapBuilder.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/MaskingUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/MaskingUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/MoneyUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/MoneyUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/NumberUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/NumberUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/RegexUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/RegexUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/RetryUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/RetryUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/StopWatchUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/StopWatchUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/StringUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/StringUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/ValidationUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/ValidationUtils.java)
- [starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/ZipUtils.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/common-core/src/main/java/dev/starterkit/core/util/ZipUtils.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/KafkaPublisher.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/KafkaPublisher.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/MongoDocuments.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/MongoDocuments.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/MongoDocumentsConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/MongoDocumentsConfiguration.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/OAuthPartnerAuth.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/OAuthPartnerAuth.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/PartnerHttpClient.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/PartnerHttpClient.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/PartnerHttpConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/PartnerHttpConfiguration.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/PartnerRequestTrace.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/PartnerRequestTrace.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/RabbitPublisher.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/RabbitPublisher.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/RedisCache.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/RedisCache.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/S3Objects.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/S3Objects.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/S3ObjectsConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/S3ObjectsConfiguration.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SearchIndex.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SearchIndex.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SearchIndexConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SearchIndexConfiguration.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SftpConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SftpConfiguration.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SftpFiles.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SftpFiles.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SmtpNotifier.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SmtpNotifier.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SnsConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SnsConfiguration.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SnsPublisher.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SnsPublisher.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SqsConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SqsConfiguration.java)
- [starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SqsQueue.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/integration-support/src/main/java/dev/starterkit/integration/SqsQueue.java)
- [starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/BaseJpaRepository.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/BaseJpaRepository.java)
- [starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/JpaPages.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/JpaPages.java)
- [starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/JpaPersistenceConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/JpaPersistenceConfiguration.java)
- [starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/ProcessedEventStore.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/persistence-jpa/src/main/java/dev/starterkit/jpa/ProcessedEventStore.java)
- [starter-kit/backend-spring/persistence-mybatis/src/main/java/dev/starterkit/mybatis/AbstractMyBatisDao.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/persistence-mybatis/src/main/java/dev/starterkit/mybatis/AbstractMyBatisDao.java)
- [starter-kit/backend-spring/persistence-mybatis/src/main/java/dev/starterkit/mybatis/BaseDao.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/persistence-mybatis/src/main/java/dev/starterkit/mybatis/BaseDao.java)
- [starter-kit/backend-spring/persistence-mybatis/src/main/java/dev/starterkit/mybatis/CrudMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/persistence-mybatis/src/main/java/dev/starterkit/mybatis/CrudMapper.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/StarterApplication.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/StarterApplication.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/ApiErrorController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/ApiErrorController.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/ApiPages.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/ApiPages.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/DataSourceConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/DataSourceConfiguration.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/SampleAccounts.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/SampleAccounts.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/UuidTypeHandler.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/UuidTypeHandler.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNote.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNote.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNoteController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNoteController.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNoteDao.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNoteDao.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNoteMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/note/WorkNoteMapper.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/project/Project.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/project/Project.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/project/ProjectController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/project/ProjectController.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/project/ProjectRepository.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/project/ProjectRepository.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/upload/LocalUploadStore.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/upload/LocalUploadStore.java)
- [starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/upload/UploadController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/sample-app/src/main/java/dev/starterkit/sample/upload/UploadController.java)
- [starter-kit/backend-spring/security-session/src/main/java/dev/starterkit/security/SessionAuthController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/security-session/src/main/java/dev/starterkit/security/SessionAuthController.java)
- [starter-kit/backend-spring/security-session/src/main/java/dev/starterkit/security/SessionSecurityConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/starter-kit/backend-spring/security-session/src/main/java/dev/starterkit/security/SessionSecurityConfiguration.java)
