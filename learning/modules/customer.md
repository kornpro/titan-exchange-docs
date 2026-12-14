# 고객 거래·입출금 화면

## 어떤 일을 하나요? 작은 예시부터

고객이 브라우저에서 로그인하고 매수 버튼을 누릅니다. 화면 전용으로 돈 계산을 다시 만들지 않고 기존 고객 API의 검증과 접수 흐름을 사용합니다.

## 용어를 쉽게 풀면

Thymeleaf는 서버에서 HTML을 만드는 도구입니다. 화면 Controller는 입력과 화면 데이터를 연결하고, 실제 금융 규칙은 거래 엔진에 있습니다.

## 실제 처리 순서

```text
OIDC 로그인 → CustomerWebIdentity에서 검증된 고객 토큰/권한 확인
→ 화면 Controller → 기존 주문·잔고·입출금 API 처리 → HTML/화면 응답
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [CustomerWebConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerWebConfiguration.java) | 고객 브라우저 로그인과 화면 보안 구성. |
| [CustomerWebIdentity](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerWebIdentity.java) | 서버 측 토큰 조회·검증·갱신과 권한 확인. |
| [CustomerTradeController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerTradeController.java) | 거래 화면과 기존 주문/잔고 기능 연결. |
| [CustomerTransferController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerTransferController.java) | 입출금 화면과 기존 입출금 기능 연결. |
| [CustomerBitcoinController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerBitcoinController.java) | 고객의 regtest 주소/관련 기능 연결. |

## 공통 처리와 업무별 처리

고객 신원 처리를 CustomerWebIdentity에 모읍니다. 주문과 입출금의 화면 흐름은 분리하고 금융 계산은 API/엔진을 재사용합니다. 프론트는 현재 Thymeleaf 기반입니다.

## 고장 나거나 중복 요청이 오면?

인증 서버의 일시 장애를 무조건 로그아웃과 같은 상황으로 처리하지 않습니다. 같은 고객의 병렬 토큰 갱신을 조정합니다. 주문 응답 유실 시 새 요청 번호로 다시 주문하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

화면 필드 변경은 API 계약·권한·CSRF와 함께 확인합니다. 토큰이나 API 비밀값을 HTML/로그에 노출하지 않습니다. CUSTOMER_WEB_ENABLED와 로그인 설정이 필요합니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [03-services](../../development/environment/03-services.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [CustomerBitcoinController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerBitcoinController.java)
- [CustomerTradeController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerTradeController.java)
- [CustomerTransferController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerTransferController.java)
- [CustomerWebConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerWebConfiguration.java)
- [CustomerWebIdentity.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/customer/CustomerWebIdentity.java)


## 출금 주소 보안 연결
[주소 보안 모듈](withdrawalsecurity.md)은 OTP로 등록하고 대기 시간이 지난 목적지만 신규 출금에 허용합니다. 고객 화면과 공개 API 모두 WithdrawalProcessor의 금융 관문을 거칩니다. 기존 요청 결과 재조회·취소는 유지합니다. 고객 보안 화면은 `/trade/security`이며 최초 OTP 등록에 최근 OIDC 인증을 요구합니다.

## 보안 화면이 빈 화면으로 보일 때 (2026-11-11 수정)

거래 화면 `/trade`는 로그인 없이도 볼 수 있지만 주소 보안 화면은 고객 로그인이 필요합니다. 예전에는 로그인하지 않고 `/trade/security`를 열면 설명 없이401만 반환했습니다. 이제 이 화면을 열면 고객 로그인으로 이동하고, 비밀번호 확인 후 보안 화면으로 돌아옵니다. 이것은 로그인에 OTP를 추가한 기능이 아닙니다. OTP는 보안 화면에서 등록하고 출금 주소를 변경할 때 사용합니다.

CustomerWebConfiguration은 GET /trade/security만 세션에 돌아올 주소로 저장합니다. 주문·출금 요청을 저장하거나 자동 재실행하지 않으며 JSON API는 계속401을 반환합니다. 인증서 경고는 이 처리보다 앞에서 발생하는 브라우저 문제이므로 별도입니다. 로그인과 보안 화면을 같은 브라우저에서 이용하세요.

`python3 dev/withdrawal-security/login_smoke.py`는 실행 앱에서 미인증 API401 → 보안 화면의 로그인 안내 → buyer 로그인 → 보안 화면 복귀와 인증 세션을 확인합니다. OTP 등록이나 자산 변경은 하지 않습니다.


분석을 활성화하면 거래·입출금·보안 화면에서 허용된 화면 이름만 전송합니다. 로그인 세션과 CSRF를 확인하고 실제 고객 ID는 서버에서 결정합니다. OTP·주소·입력값은 수집하지 않습니다. 거래 업무 성공 여부는 이 웹 데이터로 판단하지 않습니다. [분석 모듈](analytics.md).


## 고객 로그인 복귀 주소 분리 (2026-12-14)

관리자 페이지를 먼저 열고 고객으로 로그인하면 고객도 관리자 페이지로 돌아가 접근 거절을 받았습니다. 로그인 전에 가려던 주소를 적어 두는 메모를 고객과 관리자가 함께 썼기 때문입니다.

이제 CustomerWebConfiguration은 고객 전용 세션 키 TITAN_CUSTOMER_SAVED_REQUEST를 사용합니다. 고객 로그인은 /trade로 이동합니다. /trade/security를 먼저 열었다면 로그인 후 그 보안 화면으로 돌아옵니다. 관리자 페이지 주소는 고객 메모에서 읽지 않습니다. JSON API나 POST 변경 요청은 복귀 대상으로 저장하지 않습니다.

예: 관리자 홈 열기 → 고객 로그인 → 고객 거래 화면. 고객 계정으로 /admin에 직접 들어가면 계속403입니다. 이동 문제를 고치려고 관리자 권한을 고객에게 주지 않습니다.

확인: 실행 중인 로컬 환경에서 `python3 dev/withdrawal-security/login_smoke.py`를 실행합니다. 고객 로그인 후 거래 화면과 보안 화면 복귀, 고객의 관리자 접근 거절, 미로그인 API401을 확인합니다. 주문·출금·OTP 설정을 변경하지 않습니다. 관리자 로그인은 별도 확인합니다.

고객과 관리자는 로그인 인증 세션 자체는 공유하므로 동시에 서로 다른 계정으로 사용하려면 다른 브라우저 프로필을 사용합니다. 이 변경은 로그인 복귀 주소만 분리합니다. 이미 잘못 이동한 탭에서는 고객 로그인 주소 https://localhost:18443/oauth2/authorization/customer 를 다시 엽니다.


## 고객과 관리자 로그인 시작하기 (2026-12-14)

### 무엇이 달라졌나요?
거래하러 온 고객이 운영자 로그인과 헷갈리지 않도록 시작 화면과 비밀번호 입력 화면을 구분했습니다. 고객은 파란색 고객 전용 화면, 관리자는 운영자 전용 안내와 짙은 색 입력 화면을 사용합니다.

### 작은 예시와 용어
고객은 https://localhost:18443/trade/login 에서 “고객 계정으로 로그인”을 누릅니다. 인증 서버가 아이디·비밀번호를 확인하고 거래 화면으로 돌려보냅니다. 관리자는 https://localhost:18443/admin/login 에서 시작합니다. 인증 서버는 비밀번호를 확인하는 담당자이며, 거래소 화면이 비밀번호를 대신 수집하지 않습니다.

브라우저가 이전 계정을 기억하면 계정 이름과 비밀번호 칸만 보일 수 있습니다. 다른 계정을 쓰려면 이름 옆 “계정 변경”을 누르세요. 동시에 두 계정을 쓰려면 다른 브라우저 프로필을 사용하세요. 로그인 중 긴 주소는 일회성 인증 정보가 붙는 정상 흐름이며, 북마크는 짧은 시작 주소로 만드세요.

### 실제 동작과 코드
CustomerTradeController의 /trade/login은 안내 HTML만 반환합니다. 고객 화면의 버튼은 /oauth2/authorization/customer로 이동합니다. 관리자는 AdminController의 /admin/login과 /oauth2/authorization/admin을 사용합니다. 관리자도 prompt=login을 보내 기존 고객 SSO만으로 자동 로그인하지 않습니다. 권한은 기존 관리자 등록·메뉴 권한 검사로 판단합니다. 테마나 버튼 이름은 권한을 부여하지 않습니다.

dev/keycloak/themes/titan-customer와 titan-admin은 Keycloak 기본 로그인 폼을 상속하고 메시지·CSS만 변경합니다. 인증 폼 처리, CSRF, OIDC state/nonce/PKCE, 기존 OTP 동작을 대체하지 않습니다. 새 Java 클래스나 공통 인증 프레임워크는 추가하지 않았습니다.

### 실행과 실패 처리
새 로컬 환경은 기존 dev/env.sh up --profile base 실행으로 테마 마운트와 초기 클라이언트 설정이 준비됩니다. 기존 인증 DB에는 아래 작업을 한 번 실행합니다.

```sh
./dev/services.sh up -d --wait keycloak
python3 dev/customer_web_setup.py --login-theme-only
```

이 도구는 Titan 인증 서버를 잠시 중지하고 임시 설정 관리자를 만든 뒤 제거합니다. 기존 계정·비밀번호·클라이언트 권한은 변경하지 않고 login_theme 속성만 갱신합니다. 실패 시 오류를 확인하고 다시 실행하세요. DB나 볼륨을 삭제해 초기화하지 마세요. 테마 파일을 변경했는데 반영되지 않으면 Titan keycloak만 재시작합니다.

고객 로그인 실패는 /trade/login?error에서 다시 시작하도록 안내합니다. 고객이 관리자 주소에 들어가면403을 유지하며 고객 화면 및 관리자 재로그인 링크를 제공합니다. 운영 인증 서버에는 테마 배포와 클라이언트별 테마 설정을 별도로 적용해야 하며, 로컬 설정 스크립트를 운영용으로 사용하지 않습니다.

### 확인 방법
python3 dev/login_navigation_smoke.py는 안내 화면·계정별 테마·고객→관리자→고객 전환을 확인합니다. python3 dev/withdrawal-security/login_smoke.py는 보안 화면 복귀와 관리자 접근403을 확인합니다. 두 검사 모두 주문·출금·OTP 설정을 변경하지 않습니다.

테마 방식 참고: https://www.keycloak.org/ui-customization/themes


## 공통 화면·메뉴 정리 (2026-12-14)
고객 공통 메뉴와 영역 바로가기, 관리자 업무별 접기 메뉴와 조회 카드를 제공합니다. 메뉴 표시는 권한 검사를 대체하지 않습니다. 기존 폼/요소 ID와 금융 계산은 유지합니다. 사용 순서·코드 경계·검증은 [화면 읽기 안내](../customer-admin-screens.txt)를 참고하세요.
