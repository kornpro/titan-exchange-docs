# Titan Exchange 문서

사람이 읽고 유지보수할 수 있는 Java 현물 거래 시스템의 업무·요구사항·설계를 정리한 문서 저장소입니다. 대화 원문을 복사하지 않고 마지막으로 합의한 결정을 기준으로 정리했습니다.

## 현재 상태

2026년 10월 7일 기준: DB 스키마 초안 26개 테이블·185개 컬럼과 검증 SQL이 작성되었습니다. Java 애플리케이션, MyBatis Mapper, 어드민, 실제 입출금, Kibana 연동은 아직 구현하지 않았습니다. PostgreSQL 16.14에서 스키마 검증을 수행했으며 목표 PostgreSQL 18 검증과 성능 검증은 남아 있습니다.

## 읽는 순서

1. [거래소 업무 입문](business/exchange-process.md)
2. [용어 사전](business/glossary.md)
3. [개발 범위와 거래 규칙](requirements/scope.md)
4. [기술 스펙](architecture/technical-spec.md)
5. [서비스 흐름과 DB](architecture/service-flow.md)
6. [DB 설계](database/overview.md), [컬럼 사전](database/columns.md), [관계도](database/erd.md)
7. [고객 API](api/customer-api.md), [관리자 API](api/admin-api.md)
8. [UUID와 MDC 로그](logging/uuid-mdc.md)
9. [어드민 기능과 권한](admin/spec.md)
10. [코드와 MyBatis 검색 규칙](development/conventions.md)
11. [운영과 복구](operations/runbook.md)
12. [결정 이력과 미확정 사항](decisions/decision-log.md)

## 소스와 문서의 경계

소스 저장소는 [titan-exchange](https://github.com/kornpro/titan-exchange)입니다. 실행 SQL, 테스트, Java, Mapper XML과 실행 설정은 소스 저장소가 기준입니다. 이 저장소는 설명과 설계를 관리하며 실행 SQL을 중복 복사하지 않습니다. DB 설명과 컬럼 사전은 소스 migration이 바뀔 때 같은 변경 작업에서 갱신합니다.

소스와 문서 저장소는 모두 비공개로 운영합니다. 구현·검증 완료 여부는 이 문서의 현재 상태를 기준으로 확인합니다.
