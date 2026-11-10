# 출금 주소 보안 모듈

## 어떤 일을 하나요?
고객이 주소를 새로 등록해도 기본24시간 동안 출금을 허용하지 않습니다. 주소 등록·삭제에는 인증 앱 OTP가 필요합니다. 고객 화면뿐 아니라 실제 출금 잔고 예약 직전에도 검사합니다.

## 용어를 쉽게 풀면
허용 주소는 고객·자산·네트워크·주소·메모 한 묶음입니다. OTP 설정 키는 앱과 서버가 같은 숫자를 계산하기 위한 비밀입니다. 암호화 키는 DB의 설정 키를 보호하는 별도 비밀이며 DB 밖에 둡니다. 두 키를 혼동하지 않습니다.

## 실제 처리 순서
1. 고객이 5분 이내 OIDC 재인증 후 설정 키를 받습니다. DB에는 암호문만 저장합니다.
2. 앱의6자리 숫자를 확인하여 등록을 마칩니다. 사용한 시간 구간을 기록합니다.
3. 다음 OTP로 주소를 추가합니다. OTP 소비를 먼저 확정하고 주소·알림을 다른 짧은 트랜잭션으로 저장합니다.
4. 대기 시간이 지나면 출금 처리기가 허용 주소를 잠그고 확인한 뒤 기존 원장 처리를 진행합니다.
5. 주소 삭제와 출금이 겹치면 DB 잠금으로 금융 커밋과 삭제 순서를 맞춥니다.

## 주요 클래스는
| 클래스 | 맡은 일 |
|---|---|
| Totp | SHA-1/30초/6자리 계산과 시간 구간 비교. DB를 모르며 RFC 벡터로 검증 |
| OtpSecretCipher | AES-GCM 암복호화, 고객 UUID를 암호문에 결합. 활성화 시 키 검증 |
| CustomerOtpService | 키 발급·확인, OTP1회 소비·실패 제한, OTP 감사 |
| WithdrawalAddressService | 주소 등록·삭제·한도·알림 조회, 금융 접수의 허용 주소 검사 |
| WithdrawalSecurityMapper | 네 테이블 SQL, 고객별/주소별 잠금, 고객 알림100건 커서 |
| WithdrawalSecurityController | 세션 고객 식별, 최근 인증 확인, 고객 화면과 POST 연결 |

## 공통 처리와 업무별 처리
OTP 계산/암호화는 기술 처리, 주소와 고객의 소유권·대기 시간은 업무 규칙입니다. 새 금액 계산·원장 처리는 만들지 않고 WithdrawalProcessor에 관문을 연결합니다. CustomerWebIdentity가 기존 고객 토큰/권한을 확인하고 세션 CSRF도 유지합니다. 다른 고객 ID를 요청 본문으로 받지 않습니다.

## 고장 나거나 중복 요청
잘못된 OTP5회는15분 구간 동안 제한됩니다. 실패와 소비 기록은 주소 작업 롤백과 분리합니다. 주소가 중복되거나 한도20개를 넘으면 거절하며 이미 사용한 OTP는 다음 번호를 기다립니다. 주소 삭제 후 같은 목적지를 등록하면24시간 대기가 새로 시작됩니다. 이미 접수된 금융 요청 재전송은 기존 결과를 반환합니다. 주소 삭제가 출금 취소를 대신하지 않습니다. DB 감사 실패 시 주소 변경도 취소됩니다.

## 어디를 고치고
OTP 알고리즘은 Totp, 비밀 보호는 OtpSecretCipher, 인증 시도 정책은 CustomerOtpService, 주소 정책은 WithdrawalAddressService입니다. 테이블 변경은 새 Flyway migration으로, 화면은 customer/withdrawal-security.html과 otp-setup.html에서 수정합니다. 외부 은행/Ramp 목적지는 이 목록의 범위가 아닙니다. [실행·업무·제한](../../development/performance-ha/withdrawal-address-security.md)을 먼저 읽으세요.

## 검증 범위
표준 OTP벡터·암호문 결합은 단위 검증, 실패 횟수 유지·동시 사용·주소 대기·삭제·금융 중복 방지는 WithdrawalSecurityDatabaseTest, 실제 인증 체인·CSRF·화면·출금 HTTP는 WithdrawalSecurityWebDatabaseTest에서 확인합니다. 실제 휴대전화 조작·운영 자산·KMS·기기 분실 복구는 별도입니다.

## 소스 범위
- `src/main/java/com/titanexchange/withdrawalsecurity/CustomerOtpService.java`
- `src/main/java/com/titanexchange/withdrawalsecurity/OtpSecretCipher.java`
- `src/main/java/com/titanexchange/withdrawalsecurity/Totp.java`
- `src/main/java/com/titanexchange/withdrawalsecurity/WithdrawalAddressService.java`
- `src/main/java/com/titanexchange/withdrawalsecurity/WithdrawalSecurityController.java`
- `src/main/java/com/titanexchange/withdrawalsecurity/WithdrawalSecurityMapper.java`

## 실행 앱에서 OTP 확인하기 (2026-11-10)

OTP 등록은 집 현관의 새 열쇠를 만드는 일과 비슷합니다. 로그인했다는 사실만으로는 부족해서, 방금 비밀번호를 확인한 사람인지도 검사합니다. 이때 인증 서버가 보내는 `auth_time`이 “비밀번호를 확인한 시각”입니다. 토큰을 새로 만든 시각인 `iat`과는 다릅니다.

기존 로컬 인증 서버는 이 시각을 전달하지 않아 최초 등록이 거절됐습니다. `dev/prepare.py`의 고객 클라이언트에 Keycloak의 AUTH_TIME 세션 정보를 ID 토큰으로 보내는 매퍼를 추가했습니다. 앱의 5분 이내 인증 조건은 유지합니다. 정보가 없으면 등록을 거절하고, 진단 로그에는 시각 정보의 유무와 경과 초만 남깁니다. OTP나 토큰은 로그에 넣지 않습니다.

기존 환경은 소스 루트에서 `python3 dev/customer_web_setup.py`를 실행한 뒤 다시 로그인하세요. 이 과정에서 로컬 인증 서버가 잠깐 재시작됩니다. 기존 고객과 거래 DB를 지우지 않습니다. 새로 만드는 환경에는 설정이 이미 들어 있습니다.

실행 중인 앱을 검사하려면 `python3 dev/withdrawal-security/live_smoke.py`를 실행합니다. seller 모의 계정으로 실제 HTTPS와 Keycloak을 거쳐 OTP를 등록하고, 잘못된 여섯 자리 번호 거절 → 올바른 번호로 주소 등록 → 같은 번호 재사용 거절 → 24시간 대기 중 출금 거절 → 다음 번호로 시험 주소 삭제 → 고객 보안 알림 표시를 확인합니다. 번호가 바뀌기를 기다리므로 약1분 걸립니다.

seller의 OTP 등록은 유지합니다. 검증용 설정 키는 Git에서 제외된 `dev/runtime/seller-otp-smoke-secret.json`에 권한600으로 보관하며 출력하지 않습니다. 기존 등록을 강제로 초기화하지 않습니다. 결과 보고서 `dev/runtime/withdrawal-security-live-smoke.json`에는 비밀값을 넣지 않습니다. 직접 체험은 buyer 모의 계정으로 `/trade/security`에 로그인해 본인의 인증 앱을 등록하세요.

검사 중 대기 시간을 줄이거나 자산을 실제 전송하지 않습니다. 휴대전화 인증 앱을 직접 누르는 검증, 운영 지갑 송금, 보안 침투 검증은 별도입니다.
