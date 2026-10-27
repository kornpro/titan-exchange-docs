# 운영 배포 준비 점검

2026-10-24까지의 후속 검증을 반영한 저장소 기준 점검입니다. 로컬 거래·장애·성능 검증과 실제 운영 출시 승인은 다릅니다. 실제 운영 대상, 자격 정보, 외부 시스템은 이번에 연결하거나 변경하지 않았습니다.

후속 작업 순서와 완료 조건은 [실제 환경 연결 계획](production-integration-plan.md), 대상 기록은 [스테이징 환경 준비 양식](staging-environment-template.txt)을 사용합니다. 종료·스키마 호환성·복귀 시험은 [배포 검증 묶음](deployment-suite-guide.md)까지 추가됐습니다. 실제 환경 연결과 운영 승인은 아직 수행하지 않았습니다.

## 현재 판단

| 영역 | 확인한 구현·증거 | 운영 전에 필요한 것 |
|---|---|---|
| 거래 정확성 | 체결·취소·예약·원장, 재시도·중복·재시작 시험 | 운영 규모·시장·수수료 조건과 장애 시나리오 확정 |
| 고객 인증 | JWT 서명·issuer·audience·만료·subject·scope, 고객 소유권 검사 | 실제 발급자·키 교체·차단·만료·네트워크 장애 검증 |
| 관리자 인증 | OIDC 세션·DB 권한·CSRF·감사, secure 쿠키 기본 설정 | 실제 OIDC 클라이언트·redirect URI·관리자 등록·권한 회수 검증 |
| 외부 알림 | HTTPS·연결/응답 제한·리다이렉트 금지·Outbox 재시도 | 실제 수신처 인증과 중복 제거 계약, 테스트 전용 목적지로 왕복 검증 |
| 입출금 | 모의 입금 원천·모의 지갑 전송·불명확 결과 복구 | 실제 지갑/노드 어댑터·키 관리·네트워크 확인 정책·전송 계약 |
| DB | Flyway·트랜잭션·엔진 소유권·정합성 검사 | 운영 DB 권한·TLS·파티션 생성·용량·마이그레이션 절차 |
| 백업 복구 | 쓰기 중지 후 격리 DB pg_dump/restore·데이터 비교·거래 재개 | WAL/PITR·지속 쓰기 중 복구·암호화·외부 보관·RPO/RTO 측정 |
| 상태 점검 | 거래 readiness·liveness와 운영 점검·로그 추적 구현 | 실제 배포 probe 연결·경보 수신·대응 연습 |
| 성능·자원 | HTTP 과부하·재시도, 엔진 2분·10분 관측 | 실제 HTTP·TLS·시장 분포·장시간 규모에서 목표와 측정 |

실제 입출금 연결과 운영 백업 복구는 준비 완료로 표시할 수 없습니다. 시작 환경을 먼저 정하고 운영 값을 검토해야 합니다. 저장소에 실제 비밀값을 넣지 않습니다.

## 설정을 읽는 순서

기준 파일은 소스의 `src/main/resources/application.yml`입니다. 아래는 환경 변수의 역할이며 운영 값을 자동 생성하는 템플릿은 아닙니다.

| 설정 | 역할과 확인할 점 |
|---|---|
| DB_URL / DB_USER / DB_PASSWORD | 실제 대상·DB 이름·역할·TLS·비밀 저장 경로 확인. 로그나 문서에 비밀번호를 출력하지 않음 |
| SERVER_ADDRESS / SERVER_PORT | 바인딩 대상. 프록시 경유 구성과 직접 접근 차단을 함께 검증 |
| CUSTOMER_API_ENABLED | 기본 false. false이면 보호된 고객 경로가 거절되며 인증이 생략되는 구조가 아님 |
| JWT_ISSUER / JWT_JWK_SET_URI / JWT_AUDIENCE | 실제 토큰 계약과 일치. HTTPS 주소라는 것만으로 올바른 발급자나 네트워크 연결을 보증하지 않음 |
| ADMIN_ENABLED / ADMIN_OIDC_* | 기본 관리자 비활성. 활성화 전에 클라이언트·redirect URI·DB 관리자 권한을 준비 |
| TRADING_ENGINE_ENABLED / TITAN_TRADING_FEE_ACCOUNT_ID | 거래 엔진 시작과 수수료 계정. DB에 준비된 계정과 권한을 확인 |
| TRADING_QUEUE_CAPACITY / TRADING_RESPONSE_WAIT_MILLIS | 운영 목표에 맞게 검증. 포화 시험의 큐 2를 운영 권장값으로 사용하지 않음 |
| OUTBOX_ENABLED / OUTBOX_ORDER_RESULT_URL / OUTBOX_BEARER_TOKEN | 발송은 기본 비활성. 실제 목적지·인증·중복 계약 확인 후 활성화 |
| OPERATIONAL_ALERTS_ENABLED / OPERATIONAL_ALERTS_URL / OPERATIONAL_ALERTS_BEARER_TOKEN | 경보 수신처·인증·재전달·대응 담당 확인. 기본 비활성 |
| DEPOSIT_SIMULATOR_ENABLED / WITHDRAWAL_SIMULATOR_ENABLED | 모의 구현 스위치. 운영에 실제 입출금 기능을 제공하는 스위치로 오해하지 않음 |
| RECONCILIATION_ENABLED / TRANSFER_RECONCILIATION_ENABLED | 정기·기간별 검사 작업자. 실행 주기·대상·DB 부하·경보를 함께 확인 |

기본 Flyway가 활성화돼 있으므로 앱 재기동이 스키마 변경을 수행할 수 있습니다. 운영에서는 마이그레이션 승인·실행 계정과 앱 실행 계정의 권한, 되돌릴 수 없는 변경의 복구 계획을 먼저 정합니다. 현재 코드의 기본 연결 설정만으로 그 운영 절차가 확립되는 것은 아닙니다.

## 이번에 보완한 주소 검사

이전 관리자 OIDC 설정은 HTTPS scheme 중심으로만 검사했고, 외부 주소마다 조건이 달랐습니다. `HttpsEndpoint`로 고객 issuer·JWKS, 관리자 issuer, Outbox와 경보 주소 검사를 통일했습니다.

HTTPS scheme·호스트·유효 포트를 요구하고 사용자 정보와 fragment를 거절합니다. issuer에는 query도 허용하지 않습니다. JWKS·발송 주소의 query는 허용합니다. 로컬 HTTPS 실습도 유지하며 주소 문자열을 정규화해 issuer 식별값을 바꾸지 않습니다.

잘못된 URI를 파싱할 때 파서 예외에는 입력 주소가 포함될 수 있습니다. 공통 검사는 주소 원문과 파서 cause를 붙이지 않은 고정 메시지로 실패합니다. 실제 인증 실패나 외부 라이브러리의 모든 로그까지 비밀값 제거를 보장하는 변경은 아닙니다. 비밀값을 URL에 넣는 방식은 피합니다.

이 검사는 DNS·인증서·실제 수신 권한·발송 성공·신뢰할 도메인 여부를 확인하지 않습니다. 네트워크 허용 범위와 운영 목적지 검토는 별도로 수행해야 합니다.

## 배포 전 검증 순서

1. 별도 스테이징 DB·인증 주체·알림 수신처와 합성 데이터를 준비하고 실제 고객 자금과 분리합니다.
2. 배포 버전·스키마 버전·환경 변수 이름·비밀 관리 경로·포트·신뢰할 프록시 경계를 기록합니다. 실제 비밀값은 기록하지 않습니다.
3. 마이그레이션과 파티션 준비, DB 역할·TLS·접근 범위를 검증합니다.
4. 실제 HTTPS 경로에서 JWT 정상/실패, 관리자 로그인·권한 거절·CSRF·로그아웃·쿠키와 redirect URI를 확인합니다. 프록시의 전달 헤더를 임의 클라이언트가 위조하지 못하게 구성합니다.
5. 거래 엔진이 접수 가능한지 확인한 후 소량의 합성 주문·체결·취소·재시도·대사를 수행합니다.
6. 테스트 수신처로 Outbox와 경보를 확인하고 재전송 중복 제거·장애·해소 대응을 연습합니다. 실제 외부 발송은 대상과 범위를 정한 뒤 수행합니다.
7. 백업을 새 환경에 복원하고 데이터 대조·거래 재개·걸린 시간과 복구 시점을 확인합니다. 운영 WAL/PITR은 별도로 설계·검증합니다.
8. 승인된 배포·되돌리기 절차와 담당자, 중지 조건을 갖춘 뒤 운영 연결을 진행합니다.

[거래 readiness](trading-readiness-guide.md)는 Spring 요청 수락 상태·DB 정상·엔진 RUNNING을 함께 확인합니다. 엔진은 기본 비활성이므로 이 상태에서는 readiness와 전체 health가 실패합니다. 생존 확인은 liveness를 사용합니다. [SIGTERM 정상 종료 시 HTTP 요청 마무리](process-shutdown-guide.md)를 검증했습니다. [HTTP 제한 초과](shutdown-timeout-guide.md)와 [엔진 제한 초과](engine-shutdown-timeout-guide.md)도 검증했습니다. [배포·롤백 실행 안내](deployment-rollback-runbook.md)를 추가했으며 실제 배포 도구 연결은 후속입니다. 준비 상태 성공이 다음 주문의 접수·체결을 보증하지는 않습니다.

## 관련 증거

- [인증과 로컬 전체 흐름](local-integration-guide.md)
- [HTTP 부하](http-trading-load-guide.md), [혼합 부하](mixed-http-load-guide.md), [지속 관측](soak-trading-guide.md)
- [격리 백업·복원](backup-restore-guide.md), [DB 중단·재시작](database-server-restart-guide.md)
- [입금 모의 수집](deposit-collection-guide.md), [출금 모의 전송](withdrawal-transfer-guide.md)

이 점검은 코드와 로컬 검증 증거를 정리한 것이며 외부 서비스의 운영 설정을 조회하거나 실제 배포를 수행한 결과는 아닙니다.

## 최초 주소 검사 변경의 검증 결과

Java 25·격리 PostgreSQL 18.1에서 기존 DB 회귀 224개와 최종 단위 50개, 총 274개가 실패·오류·건너뜀 없이 통과했습니다. 일반 빌드도 성공했습니다. 새 테스트는 정상 HTTPS·로컬 HTTPS·query를 가진 JWKS 허용, 잘못된 주소·포트·사용자 정보·fragment 거절, issuer query 거절, 오류 원문·cause 비노출과 고객·관리자 설정에서 외부 조회 전에 거절하는 흐름을 확인합니다. 부하·10분 관측 시험을 이번 변경에서 다시 실행하지는 않았습니다.

[스테이징 설정 검사](staging-settings-guide.md)를 추가했습니다. 환경 변수 계약만 검사하며 실제 연결·최종 Spring 설정 검증은 별도입니다.

[격리 DB·HTTPS 연결 리허설](staging-connection-guide.md)에서 JDBC TLS, HTTPS 인증서·호스트명 거절, DB 중단 중 readiness/liveness와 재시작 준비 상태를 확인했습니다. 운영 DB 역할 분리·실제 프록시·외부 인증 연결은 남아 있습니다.

2026-10-25: 격리 리허설에 JDBC 신뢰 인증서·호스트명 불일치의 실제 앱 시작 거절과 정상 설정 복구를 추가했습니다. 실제 운영 DB 역할·권한 검증은 남아 있습니다.

[DB 역할 분리](database-role-guide.md): 새 격리 DB에서 migrator 소유권, 앱 DML, DDL·역할 전환 거절과 실제 앱 세션을 검증했습니다. 테이블별 세부 권한·실제 운영 DB 적용·분리 계정 전체 거래 검증은 남아 있습니다.

분리 앱 계정의 지정가 주문·부분 체결·잔여 취소·수수료·원장 대사와 재시작 동일 요청 검증을 추가했습니다. migrator가 만든 실제 월별 파티션 저장 위치도 확인합니다. 역할 분리와 TLS를 결합한 내부 거래·재시작 실행도 검증했습니다. 같은 구성의 JWT HTTP 거래와 나머지 업무 권한은 후속입니다.

[JWT HTTPS 거래 통합](role-jwt-http-guide.md)으로 실제 운영 JWT 검증 코드와 로컬 HTTPS JWKS·주문·취소·재시작을 연결했습니다. 실제 공급자·키 교체·JWKS 장애 검증은 남아 있습니다.

[실행 중 JWT 키 교체·JWKS 503 장애](jwks-rotation-guide.md)에서 캐시된 키 인증, 새 키 조회 실패 거절·업무 데이터 보존, 복구 후 새 키 인증·거래를 확인했습니다. [최초 키 조회 장애·지연·복구](jwks-cold-start-guide.md)를 검증했습니다. [키 제거와 재조회 후 인증 거절](jwks-key-removal-guide.md)을 검증했습니다. [시간 경과에 따른 캐시 만료·장애·복구](jwks-cache-expiry-guide.md)를 검증했습니다. 실제 공급자 정책·다중 앱 만료·운영 관측 연결은 남아 있습니다.

[공개키 조회 관측 로그](jwks-observability-guide.md): HTTP 실패·통신 실패·HTTP 성공 구분과 UUID·sequence 연결을 격리 환경에서 확인했습니다. 실제 로그 수집·Kibana 재검증 및 경보 연결은 후속입니다.

2026-10-26 후속: [로컬 Filebeat 수집과 Kibana 화면 검색](jwks-kibana-guide.md)을 확인했습니다. 오류 재디스패치의 중간 500과 최종 401은 같은 UUID에서 구분해야 합니다. 운영 수집·경보 연결은 별도입니다.

[공개키 반복 실패 경보](jwks-alert-guide.md): 60초 내 3회 실패와 JVM별 5분 제한, 기존 DB 경보 큐 연결을 추가했습니다. 메모리 감지 상태의 재시작 유실·다중 앱 개별 감지 한계가 있습니다. 운영 수신처 활성화는 별도입니다.

후속: [실제 경보 스케줄러와 HTTPS 시험 수신처 통합 검증](jwks-alert-integration-guide.md)을 추가했습니다. 운영 외부 수신처와 수신 실패 후 재전송은 별도 범위입니다.

후속: [수신처 첫 503 뒤 자동 재전송](jwks-alert-retry-guide.md)을 선택 옵션으로 추가했습니다. 즉시 성공과 재전송 검증을 구분합니다.

후속: [수신처 처리 후 첫 응답 미전달](jwks-alert-response-loss-guide.md) 시험을 추가했습니다. 메모리 처리 기록 기반의 멱등 재수신이며 수신처 재시작 내구성은 별도입니다.

후속: [별도 수신처 프로세스의 디스크 기록과 재시작](jwks-alert-receiver-restart-guide.md)을 검증하는 선택 옵션을 추가했습니다. 호스트 전원 장애·다중 수신처 원자성은 별도입니다.

후속으로 [같은 멱등 키의 다른 본문 거절·정상 재전송](jwks-alert-body-conflict-guide.md) 검증을 추가했습니다.

후속으로 [단일 수신처의 같은 키 동시 요청](jwks-alert-concurrency-guide.md)을 추가했습니다. 현재 확장 실행의 최종 증거는 수신처별 effects 3개·receipts 9개이며, 이전 검증 수치는 당시 범위의 결과입니다.

후속으로 [DB 수신 기록과 업무 변경의 원자성](alert-inbox-transaction-guide.md)을 검증했습니다. 실제 PostgreSQL의 여러 연결을 사용하며 HTTP·별도 프로세스 검증은 다음 단계입니다.

후속으로 [DB 커밋 뒤 HTTPS 응답 유실·수신 프로세스 재시작](alert-db-receiver-restart-guide.md) 검증을 추가했습니다.
