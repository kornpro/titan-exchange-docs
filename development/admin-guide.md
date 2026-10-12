# 관리자 화면과 권한 읽기

초기 1차 구현 범위는 **관리자 로그인 기반, 운영 홈, 시장 목록, 주문 ID 상세 조회**입니다. 실제 인증 서버는 연결 전입니다. 후속 단계에서 [관리자 잔여 주문 취소와 감사 기록](admin-cancel-guide.md)을 추가했습니다. [시장 중지·재개](market-control-guide.md)도 구현했습니다. Outbox 재시도·관리자 CRUD는 아직 제공하지 않습니다.

## 요청 하나를 따라 읽기

1. `/admin`에 세션 없이 접근하면 `/admin/login`으로 이동합니다.
2. 로그인 버튼은 설정한 OIDC 인증 서버로 이동합니다. 비밀번호는 이 애플리케이션이 받지 않습니다.
3. Spring Security가 인증 응답을 검증하고 서버 세션을 만듭니다.
4. `AdminAuthorization`은 요청마다 검증된 `issuer + subject`로 `principals`와 `admins`를 찾습니다. 두 행 모두 활성이고 `kind=ADMIN`이어야 합니다.
5. `admin_role_members → admin_role_permissions`에서 현재 권한을 읽습니다. 메뉴와 서버 주소가 같은 권한을 사용합니다. 고객 Bearer JWT와 다른 OIDC 등록은 관리자 인증으로 인정하지 않습니다.
6. `AdminController → MyBatis Mapper → Thymeleaf` 순서로 조회하고 HTML을 만듭니다. 로그인 계정과 권한을 세션에 별도 복제하지 않습니다.

권한 회수·계정 비활성은 다음 요청부터 반영합니다. 이미 권한 검사를 통과해 실행 중인 요청까지 취소하지는 않습니다. 권한 없는 주소는 403, 없는 주문은 404, 입력 오류는 400입니다. 로그인 성공만으로 관리자 계정을 자동 생성하지 않습니다.

## 파일 읽는 순서

| 소스 파일 | 역할 |
|---|---|
| `admin/AdminSecurityConfiguration.java` | 관리자 경로·OIDC·세션·CSRF |
| `admin/AdminAuthorization.java` | 현재 관리자와 기능 권한 확인 |
| `admin/AdminMapper.java`, `mappers/AdminMapper.xml` | 관리자·권한·주문 SQL |
| `admin/AdminController.java` | 조회 입력을 받아 화면에 전달 |
| `templates/admin/layout.html` | 공통 메뉴·헤더·로그아웃 |
| `templates/admin/markets.html`, `orders.html` | 목록과 상세 화면 |
| `V2__admin_read_permissions.sql` | 역할 3개와 읽기 권한 2개 |

기존 agent `heimdall-master`의 공통 템플릿·권한별 메뉴 구성을 참고했습니다. 업무 코드나 계정별 예외는 가져오지 않았습니다. Bootstrap 5.3.8 CSS와 MIT 라이선스를 소스에 포함하여 CDN 접속 없이 표시합니다. 현재 화면은 자바스크립트가 필요 없어 jQuery를 추가하지 않았습니다.

## 조회와 대용량 처리

- `/admin/markets`: 기존 시장 조회 서비스를 재사용합니다. 심볼 오름차순, 기본 50·최대 200, `size + 1`과 커서로 다음 페이지를 찾습니다. 전체 COUNT/OFFSET은 없습니다.
- `/admin/orders?orderId=UUID`: 기본키로 한 주문만 읽습니다. 전체 고객 주문을 볼 수 있어 `ORDER_READ`가 필요합니다. 생성/마지막 명령의 `root_uuid`를 함께 읽어 화면에서 복사할 수 있습니다.
- 주문 시각은 UTC, 금액과 수량은 DB의 정확한 십진 문자열입니다. 주문 상태는 알림 발송 성공을 의미하지 않습니다.
- 주문 생성과 마지막 변경 사이의 모든 요청을 보여주는 타임라인은 아직 없습니다. 전체 주문 기간 검색도 후속 구현입니다.
- Kibana 수집·직접 링크는 미연결입니다. 수집 후 `root_uuid`로 흐름을 찾고 `uuid`별 `sequence`로 순서를 확인합니다. 서로 병렬인 작업에는 단일 실행 순서가 없습니다.

## 역할과 로그인 설정

V2에서 VIEWER, OPERATOR, SUPERADMIN과 MARKET_READ, ORDER_READ를 부여했습니다. V3는 OPERATOR/SUPERADMIN에 ORDER_CANCEL, AUDIT_READ를 추가합니다. SUPERADMIN이라는 이름만으로 모든 기능을 허용하지 않습니다. 사용자와 역할 연결은 자동으로 만들지 않습니다.

기본은 `ADMIN_ENABLED=false`입니다. 활성화하려면:

| 환경 변수 | 내용 |
|---|---|
| `ADMIN_ENABLED` | `true` |
| `ADMIN_OIDC_ISSUER` | 인증 서버의 HTTPS issuer |
| `ADMIN_OIDC_CLIENT_ID` | 등록한 관리자 전용 클라이언트 ID |
| `ADMIN_OIDC_CLIENT_SECRET` | 비밀 저장소에서 주입할 클라이언트 비밀값 |

인증 서버의 리디렉션 주소에 `https://서비스주소/login/oauth2/code/admin`을 등록합니다. scope는 `openid`입니다. 시작 시 issuer 메타데이터를 조회하므로 인증 서버에 연결할 수 있어야 합니다. 서버 세션은 20분 미사용 시 만료하며 쿠키는 Secure/HttpOnly/SameSite=Lax입니다. 운영은 HTTPS로 사용하고, 로컬 HTTP에서만 `SERVER_SERVLET_SESSION_COOKIE_SECURE=false`로 테스트할 수 있습니다.

운영자가 확인한 issuer/subject를 `principals(kind=ADMIN)`에, 그 주체를 `admins`에 등록한 뒤 `admin_role_members`를 연결해야 합니다. 이메일을 subject로 추측하지 않습니다. 비밀값이나 실제 계정 SQL을 저장소에 넣지 않습니다. 기존 데이터 이관·역할 변경 화면은 후속 단계입니다.

세션은 현재 단일 서버 메모리입니다. 재시작하면 다시 로그인해야 합니다. 여러 웹 서버를 운영하기 전에는 공유 세션 저장소 또는 확정한 세션 라우팅 방안이 필요합니다. 프록시 배포에서는 신뢰할 프록시의 외부 HTTPS/호스트 전달 설정을 따로 검증해야 합니다.

로그아웃은 POST+CSRF 토큰으로 로컬 세션을 종료합니다. 인증 서버의 세션까지 종료하지 않으므로 다음 로그인 때 인증 서버 정책에 따라 자동 로그인될 수 있습니다. 고객 API는 기존의 무상태 Bearer 인증을 유지합니다.

## 검증 범위

소스 커밋 `e1bbf6e` 기준 테스트는 총 113개(단위 43개, DB·HTTP·화면 통합 70개)입니다. 로컬 PostgreSQL 16.14에서 전체 검증을 통과하고 템플릿 정리 후 관리자 6개를 다시 통과했습니다. [해당 커밋의 GitHub 검증 결과](https://github.com/kornpro/titan-exchange/actions/runs/38192546320)에서 PostgreSQL 18.1 결과를 확인할 수 있습니다.

실제 PostgreSQL과 Spring Security 필터·Thymeleaf를 통과하는 MockMvc 테스트로 메뉴, 조회, 권한 회수, 계정 비활성, 고객 JWT 차단, 잘못된 입력, 없는 주문, 출력 이스케이프, CSRF 로그아웃을 검사합니다. 테스트는 검증된 OIDC 사용자를 모사하며 실제 인증 서버와의 코드 교환·서명 검증 왕복은 포함하지 않습니다. 실제 공급자 연결 후 별도로 확인해야 합니다.

참고: [Spring Security OIDC 구성](https://docs.spring.io/spring-security/reference/servlet/oauth2/login/core.html), [Bootstrap 공식 안내](https://getbootstrap.com/docs/5.3/getting-started/introduction/).
