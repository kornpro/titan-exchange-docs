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
