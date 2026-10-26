# 제한된 DB 계정·TLS·JWT HTTPS 거래 통합

기존 `python3 dev/staging/role_rehearsal.py`에 고객 인증을 거친 실제 HTTPS 주문·취소를 연결했습니다. 새 격리 DB·합성 고객·테스트 인증서만 사용하며 기존 개발 서버나 운영 인증 공급자를 변경하지 않습니다.

## 실제 요청 경로

테스트가 RS256 JWT를 발급하고 HTTPS 고객 API에 전달합니다. 앱은 운영 코드인 CustomerJwtConfiguration으로 로컬 HTTPS JWKS 서버에서 공개키를 가져옵니다. 서명·issuer·audience·만료와 scope를 검증하고, DB에 등록된 고객을 조회한 뒤 거래 엔진에 명령을 전달합니다. DB 연결은 비슈퍼유저 titan_app 및 verify-full TLS입니다.

이전 진입점의 직접 engine.submit 호출을 고객 HTTP 호출로 바꿨습니다. 테스트 JwtDecoder나 인증 우회 Bean은 등록하지 않습니다. JVM마다 새 RSA 키와 임시 포트의 HTTPS 공개키 서버를 만들고, 공개키 조회 요청이 실제 발생했는지도 확인합니다. JWKS 서버는 시험용 구현이며 실제 인증 공급자·로그인·토큰 발급 API를 검증한 것은 아닙니다.

issuer 문자열은 기존 합성 고객의 식별값인 https://localhost:18444/realms/titan-demo를 유지합니다. 이 주소의 Keycloak에 접속하지 않습니다. JWT 검증에서 비교할 issuer와 실제 공개키 조회 URL은 구분하며, JWKS URL은 이번 JVM의 임시 HTTPS 서버입니다.

## 인증 거절 사례

| 조건 | 기대 HTTP 상태 |
|---|---|
| 토큰 없음 | 401 |
| JWT 형식 오류 | 401 |
| 다른 키로 서명 | 401 |
| 만료 | 401 |
| issuer 불일치 | 401 |
| audience 불일치 | 401 |
| 주문 쓰기 scope 없음 | 403 |
| 유효한 JWT지만 미등록 고객 | 403 |

각 앱 실행에서 8개 요청을 보낸 전후의 commands·command_results·orders·trades·account_trades·balances·ledger_transactions·ledger_entries·outbox·outbox_payloads 행 전체를 정렬·직렬화하여 비교합니다. 업무 데이터가 그대로여야 합니다. 로그나 인증 관측 데이터까지 불변이라고 주장하지 않습니다. 정상 매수 뒤 소유자의 주문 상세 조회는 200, 다른 고객의 같은 주문 조회는 404인지 확인합니다. 다른 고객의 주문 취소 시험은 이번 범위에 포함하지 않습니다.

## 정상 거래와 재시작

HTTPS로 매수 1개, 매도 0.4개, 매수 잔여 0.6개 취소를 수행합니다. 앞선 역할 리허설의 수수료·잔고·개시 원장 포함 대사·월별 파티션 저장 검증은 유지합니다. 동일 요청을 반복해 저장된 결과와 일치하는지 확인합니다.

응답이 202이면 새 요청 키를 만들지 않고 본인의 `/v1/commands/by-request-id/{requestId}`를 제한된 횟수로 조회합니다. 리다이렉트를 따라가지 않으며 요청 타임아웃을 둡니다. 이 시험은 부하 시험이 아니어서 202 발생을 강제로 만들거나 보장하지 않습니다.

첫 프로세스를 종료한 뒤 새 JVM에서 JWT 검증·HTTPS 요청을 다시 수행합니다. 새 엔진 epoch를 확인하고 기존 명령·주문 식별자, 체결 1개·Outbox 3개·수수료 결과가 유지돼야 합니다. 결과에 https=true, jwks=true, authRejected=8, tls=true를 남깁니다. JWT 원문·서명 개인키를 결과 파일에 저장하지 않습니다.

## 실행 구성과 한계

JAR의 운영 클래스·의존성에 DatabaseRoleTradingProcess와 RoleHttpsClient 두 테스트 클래스만 더합니다. HTTP/JWKS 테스트 코드는 운영 JAR에 들어가지 않습니다. 기존 빌드·역할·파티션 SQL은 그대로 사용하며 테스트 도구가 필요한 설정을 JVM에 명시합니다.

서버 개인키가 든 server.p12와 공개 인증서만 담는 trust.p12를 분리합니다. 신뢰 저장소는 해당 자식 JVM에만 적용하고 OS/JDK 전역 설정은 변경하지 않습니다. 인증서·호스트 검증을 끄지 않습니다. 처음 실행은 개인키 저장소를 신뢰 저장소로 재사용하여 Tomcat trustAnchors 오류가 발생했고 공개 인증서 전용 저장소로 수정했습니다.

실제 운영 인증 공급자, OIDC 관리자 로그인, 키 교체 중 캐시 갱신, JWKS 장애, 토큰 폐기 정책과 프록시 검증은 남아 있습니다. JVM마다 새 키를 쓰는 것은 실행 중 키 교체 검증과 다릅니다. [실행 중 키 교체·JWKS 503 장애 검증](jwks-rotation-guide.md)을 추가했습니다. 최초 키 조회 장애·지연 및 키 제거·캐시 만료는 별도입니다.

## 검증 결과

2026-10-25 최종 실행 `roles-d9258fdfed49406ea55f4f90b5a3af20`은 전체 PASS, 컨테이너 REMOVED입니다. 거래·재시작 모두 https=true, jwks=true, authRejected=8, tls=true입니다. 명령 4개·주문 2개·체결 1개·Outbox 3개와 기존 요청 식별자가 유지되고 epoch만 2에서 3으로 증가했습니다.

실행 HEAD는 6490266이며 도구·테스트 클래스 수정 중이라 working_tree_dirty=true입니다. 기록된 도구·진입점·HTTPS 도우미 해시가 최종 파일과 일치합니다. Java 단위 테스트 51개와 Python 도구 테스트 35개가 통과했습니다. 새 HTTP/JWKS 흐름은 격리 리허설에서 실행했으며 전체 DB 회귀는 이번에 다시 실행하지 않았습니다.

## 키 교체·장애 후속

[키 교체와 JWKS 장애](jwks-rotation-guide.md)는 같은 앱 실행 중 기존 키 캐시·새 kid 조회·503 거절·복구 후 갱신을 확인합니다. 앞선 검증 결과는 키 교체 추가 전 실행이며, 최신 결과에는 keyRotation·cachedKeyDuringOutage·unknownKeyOutageStatus가 추가됩니다.

2026-10-26 후속: [캐시가 없는 최초 조회의 503·응답 지연·복구](jwks-cold-start-guide.md)를 검증하고 공개키 연결·응답 대기 제한을 각각 3초로 명시했습니다.
