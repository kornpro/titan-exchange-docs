# 실제 환경 연결 작업 순서

2026-10-24 저장소 점검 기준입니다. **스테이징 설정 계약과 실행 전 설정 검사**를 구현했습니다. [격리 DB·HTTPS 연결 리허설](staging-connection-guide.md)을 추가했습니다. JDBC TLS 부정 사례를 검증했습니다. 앱 실행·마이그레이션 DB 역할을 분리하고 기본 허용·거절을 검증했습니다. 분리 계정의 실제 거래·월별 파티션·재시작 재요청도 검증했습니다. DB 역할 분리와 TLS의 통합 실행도 검증했습니다. 같은 구성에서 JWT 고객 인증을 거친 HTTPS 주문·취소 검증도 추가했습니다. 실행 중 키 교체·JWKS 503 장애도 검증했습니다. [최초 키 조회 장애·응답 지연](jwks-cold-start-guide.md)을 검증했습니다. [기존 키 제거와 캐시 갱신](jwks-key-removal-guide.md)을 검증했습니다. [실제 305초 경과 후 캐시 만료·조회 장애·복구](jwks-cache-expiry-guide.md)를 검증했습니다. [공개키 조회 장애 로그와 UUID 순서](jwks-observability-guide.md)를 앱 JSON에서 검증했습니다. [Filebeat 수집·Kibana UUID 검색](jwks-kibana-guide.md)에서 14개 UUID·60개 로그를 확인했습니다. [공개키 실패 경보 감지·JVM별 중복 제한](jwks-alert-guide.md)을 구현했습니다. [활성 스케줄러→DB→HTTPS 시험 수신처 통합 검증](jwks-alert-integration-guide.md)을 추가했습니다. [수신처 503 뒤 실제 재전송](jwks-alert-retry-guide.md) 검증을 추가했습니다. [처리 후 응답 유실·멱등 재수신](jwks-alert-response-loss-guide.md) 검증을 추가했습니다. [별도 수신처 JVM의 디스크 기록·재시작 멱등성](jwks-alert-receiver-restart-guide.md) 검증을 추가했습니다. [같은 멱등 키의 다른 본문 거절·정상 재전송](jwks-alert-body-conflict-guide.md) 검증을 추가했습니다. [단일 수신처의 같은 키 동시 요청](jwks-alert-concurrency-guide.md) 검증을 추가했습니다. [DB 수신 기록·업무 변경의 원자성과 동시 연결](alert-inbox-transaction-guide.md)을 검증했습니다. [DB 기반 HTTPS 수신처의 커밋 후 응답 유실·재시작](alert-db-receiver-restart-guide.md) 검증을 추가했습니다. 다음은 수신처 DB 커밋 전 프로세스 종료·롤백·재전송 검증입니다. 실제 외부 환경 연결과 DB 역할 분리는 남아 있습니다. 스테이징은 실제 배포 구성을 시험하되 고객 자금 없이 합성 계정과 데이터만 사용하는 별도 환경입니다.

## 완료한 범위와 남은 범위

거래·대사·모의 입출금, JWT/OIDC, Outbox, 로그 추적은 구현돼 있습니다. 로컬에서 HTTP 재시도·혼합 부하, 2분/10분 관측, JVM·DB 장애, 종료 제한 초과, 별도 DB 복원, 세 가지 배포 리허설도 검증했습니다. 상세 증거와 제한은 각 안내 문서를 기준으로 합니다. 이번 점검에서 해당 시험을 다시 실행하지 않았습니다.

실제 인증 공급자, 프록시, 알림 수신처, 운영 DB와 지갑은 아직 검증하지 않았습니다. 특히 모의 지갑 스위치를 켜는 것으로 실제 입출금을 제공할 수 없습니다. 배포 검증 묶음의 PASS도 운영 승인이 아닙니다.

## 우선순위와 완료 조건

| 순서 | 작업 | 남길 결과와 완료 조건 |
|---|---|---|
| 1 | 스테이징 설정 계약·실행 전 검사 | 아래 준비 양식으로 대상·기능·설정 이름을 확정. 누락·잘못된 조합을 명확히 보고하는 검사 도구와 테스트. 비밀값을 출력하지 않음 |
| 2 | DB·HTTPS·실행 환경 연결 | 전용 DB와 실행/마이그레이션 역할, TLS·프록시 신뢰 경계, 종료 제한과 probe 설정. 외부 HTTPS에서 접수·차단·종료 확인 |
| 3 | 실제 공급자의 테스트용 고객 JWT·관리자 OIDC | 정상/만료/잘못된 issuer·audience·서명, 키 교체, 공급자 장애, 관리자 권한 회수·CSRF·로그아웃 증거 |
| 4 | 거래·Outbox·경보 왕복 | 합성 주문→체결→원장 대사→테스트 수신 확인. 수신 뒤 응답 유실·동일 키 재전달에서 업무 중복 없음. 경보 발생·해소와 담당자 대응 기록 |
| 5 | 운영 방식의 백업·복구 | WAL/PITR 설계, 지속 쓰기 중 백업과 별도 환경 복원, 데이터 대조·거래 재개. 허용 데이터 손실 시간(RPO)과 복구 시간(RTO)을 목표와 비교 |
| 6 | 실제 구성의 부하·배포 연습 | HTTPS·외부 인증·실제 시장 분포와 목표 부하에서 측정. 새 스키마와 이전 앱의 호환성, 접수 차단·복귀·중지 조건을 실행 기록에 남김 |
| 별도 | 실제 입출금 어댑터 | 대상 체인·지갑 계약부터 확정. 키 관리, 중복 감지, 확인 수와 재조직, 전송 결과 불명확 복구를 테스트 네트워크에서 검증한 뒤 범위를 확대 |

순서는 의존 관계를 나타냅니다. 백업 설계는 환경 결정과 함께 시작할 수 있지만 복원 시험은 대상 구성이 있어야 합니다. 실제 자산을 받는 서비스의 출시는 입출금 단계까지 필요합니다. 거래 기능만 시험하는 스테이징과 범위를 구분합니다.

## 바로 다음 개발 범위

1. [환경 준비 양식](staging-environment-template.txt)의 항목을 입력 계약으로 정리합니다. 미정 값은 준비 완료로 취급하지 않습니다.
2. 필수 설정과 활성화된 기능의 의존 설정을 검사합니다. 예를 들어 관리자 기능을 켰다면 issuer·client ID·secret 공급 여부를 확인합니다.
3. 스테이징 연결 검사에서는 모의 입출금 활성화를 거절합니다. 모의 실습은 기존 로컬 환경에서 수행합니다.
4. 누락 설정 이름·실패 이유만 보고하고 토큰·비밀번호·전체 환경 변수를 출력하지 않습니다. 실제 비밀 관리 시스템의 값을 읽거나 존재를 증명하는 것은 별도 연결 작업입니다.
5. 검사 성공을 DNS·인증서·권한·업무 성공으로 표시하지 않습니다. 네트워크 요청이나 외부 발송은 이 검사에 포함하지 않습니다.

[스테이징 설정 검사 도구](staging-settings-guide.md)를 구현했습니다. 독립 Python 도구이며 필수값·활성 기능 의존값·모의 기능·지원 설정 소스를 검사합니다. 현재 Java 설정 검사는 HTTPS 주소와 일부 필수값을 검사합니다. 이를 실제 운영 계약·연결 검증 전체로 해석하지 않습니다.

## 현재 코드와 연결할 지점

소스 저장소의 `src/main/resources/application.yml`이 환경 변수의 기준입니다. 고객 인증은 `CustomerJwtConfiguration`, 관리자 인증은 `AdminSecurityConfiguration`, 외부 발송은 `OutboxConfiguration`·`OperationalAlertConfiguration`에서 연결합니다. 관리자 callback 경로는 `/login/oauth2/code/admin`이며 실제 외부 HTTPS 주소를 기준으로 공급자에 등록해야 합니다.

거래 엔진을 끈 상태에서 readiness 성공을 기대하면 안 됩니다. liveness는 프로세스 생존 확인이고 readiness는 요청 수락 상태·DB·거래 엔진을 함께 확인합니다. Flyway는 기본 활성 상태이므로 앱 시작 전에 누가 스키마를 변경하는지 결정해야 합니다. `dev/start.sh`와 로컬 합성 데이터 준비 도구는 운영 실행 절차로 사용하지 않습니다.

## 참고 증거

- [운영 준비 점검](production-readiness-guide.md): 기능별 남은 위험과 설정
- [재시도 회복](http-retry-recovery-guide.md), [혼합 부하](mixed-http-load-guide.md), [지속 관측](soak-trading-guide.md)
- [프로세스 종료](process-shutdown-guide.md), [엔진 종료 제한](engine-shutdown-timeout-guide.md)
- [백업·복원](backup-restore-guide.md): 쓰기 중지 후 논리 복원 범위
- [배포 검증 묶음](deployment-suite-guide.md), [배포 실행 기록](deployment-record-template.txt)

## 2026-10-28 — 기능 개발 우선 전환

경보 수신처의 추가 세부 장애 검증은 후순위로 전환했습니다. [고객 거래 화면](customer-trading-screen-guide.md)의 로그인·2초 시세 조회·지정가 주문·취소·잔고·커서 주문 내역을 구현했습니다. 다음은 고객 로그인 갱신과 시세 전달 구조의 확장입니다.
