# 인증된 주문 API와 취소를 읽는 방법

## 이번에 추가한 흐름

```text
Authorization: Bearer JWT
  → 서명·발급자·대상·만료 확인
  → scope로 쓰기/읽기 권한 확인
  → issuer + subject로 DB 고객 확인
  → 주문 본문 검증
  → 신규 주문 또는 취소를 같은 거래 큐에 제출
  → DB 커밋 → 메모리 반영 → 응답
```

JWT는 인증 공급자가 발급합니다. 이 서비스는 토큰을 검증하며 비밀번호 로그인이나 토큰 발급 기능을 제공하지 않습니다. 고객의 actorId/accountId를 요청 본문으로 받지 않습니다. 인증 서버가 발급한 subject도 곧바로 DB UUID로 간주하지 않고 issuer와 함께 principals를 조회합니다.

## 먼저 읽을 파일

| 파일 | 책임 |
|---|---|
| config/CustomerJwtConfiguration | 신뢰하는 발급자·공개키 주소·audience와 JWT 검증 |
| config/SecurityConfiguration | 공개/고객 경로, 읽기·쓰기 scope, 기본 차단 |
| api/OrderController | 요청 검증 → 고객 확인 → 큐 제출 → 응답 |
| api/CustomerOrderMapper 및 XML | 인증 주체 연결과 본인 주문·결과 조회 |
| trading/TradingRequest | 큐에 들어오는 PlaceOrder / CancelOrder 두 종류 |
| trading/OrderTransactionService.cancelOnEngine | 취소 DB 트랜잭션 |
| matching/IndexedOrderBook.cancel | 커밋 후 메모리에서 주문 제거 |

새로운 이벤트 처리 프레임워크 없이 if 분기로 신규와 취소를 구분합니다. DB 코드에서는 취소의 확인·예약 해제·저장 순서를 번호 주석으로 읽을 수 있습니다.

## 취소 예제

1 BTC를 100 USDT에 매수하고 이미 0.4 BTC가 100에 체결되었다고 가정합니다. 수수료는 0입니다.

| 항목 | 취소 전 | 취소 후 |
|---|---:|---:|
| 누적 체결 | 0.4 BTC | 0.4 BTC |
| 취소 수량 | 0 BTC | 0.6 BTC |
| 남은 수량 | 0.6 BTC | 0 BTC |
| 주문 예약 | 60 USDT | 0 USDT |
| 사용 가능 잔고 증가 | — | 60 USDT |

취소는 이미 체결한 거래를 되돌리지 않습니다. 남아 있는 예약을 RESERVED에서 AVAILABLE로 이동하고 ORDER_CANCEL_RELEASE 원장을 기록합니다. 매수 수수료 예약도 남아 있으면 함께 반환합니다. 주문·원장·잔고·명령 결과·Outbox가 같은 트랜잭션에 저장됩니다.

DB 커밋이 확인된 다음 메모리 주문장에서 제거합니다. 커밋 후 응답이 유실되어도 동일 요청 키로 재시도하면 예약금을 다시 돌려주지 않습니다. 오류로 엔진이 중지되면 재시작 복구를 먼저 수행합니다.

## 취소 규칙

- 본인 주문만 취소합니다. 다른 고객 주문과 없는 주문은 모두 ORDER_NOT_FOUND입니다.
- 시장 PAUSED, 계정 TRADING_BLOCKED 상태에서도 취소할 수 있습니다. 비활성 principal은 인증 주체로 사용할 수 없습니다.
- 이미 FILLED 또는 CANCELED인 주문에 새 취소 요청을 하면 ORDER_ALREADY_CLOSED와 현재 수량을 반환합니다. 원장·잔고는 변경하지 않습니다.
- 동일 키·동일 내용은 이전 결과입니다. 같은 키를 신규 주문과 취소에 공유하면 IDEMPOTENCY_KEY_CONFLICT입니다.
- 주문과 취소 모두 같은 큐에 들어갑니다. 그 사이 먼저 체결된 수량은 취소할 수 없습니다.

## 환경 설정

| 환경 변수 | 기본값 / 의미 |
|---|---|
| CUSTOMER_API_ENABLED | false. JWT 고객 API 활성화 |
| JWT_ISSUER | 신뢰하는 HTTPS 발급자 주소 |
| JWT_JWK_SET_URI | 해당 발급자의 HTTPS 공개키 목록 주소 |
| JWT_AUDIENCE | 이 API용 토큰의 대상 값 |
| TRADING_ENGINE_ENABLED | false. 거래 엔진 자동 시작 |
| TITAN_TRADING_FEE_ACCOUNT_ID | 사전에 등록한 활성 FEE 계정 UUID |
| TRADING_RESPONSE_WAIT_MILLIS | 2000. 결과 대기 시간, 1~10000ms |

고객 API와 거래 엔진은 별도 설정입니다. 고객 API가 켜져 있어도 엔진이 준비되지 않으면 신규·취소는 503입니다. 조회는 주 DB에서 읽습니다. HTTP health가 엔진 준비 여부를 뜻하지는 않습니다.

첫 구현은 RS256 서명, 정확한 issuer, 필수 exp와 sub, audience 포함 여부를 확인하고 nbf가 있으면 시간 조건을 검증합니다. Spring Security의 기본 시간 오차 허용 범위를 사용합니다. 신뢰하는 키 주소는 서버 설정으로만 지정합니다. 단위 테스트의 인증 우회가 아니라 실제 RSA로 서명한 HTTP 토큰을 검증합니다. 공개키 조회 서버 자체의 장애·회전 연동은 실제 인증 공급자 연결 때 추가 검증해야 합니다.

쓰기 scope는 `orders:write`, 읽기는 `orders:read`입니다. 토큰이 유효해도 DB에 등록되지 않은 고객은 403입니다. 고객 자동 가입·계정 생성은 구현하지 않았습니다. 활성화 전 principal의 issuer/subject와 CUSTOMER account 연결, 시장·자산·파티션·초기 원장을 준비해야 합니다.

JWT 검증 구성은 [Spring Security 공식 문서](https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html)를 바탕으로 했습니다.

## 현재 API

| 경로 | 기능 |
|---|---|
| POST /v1/orders | 지정가 GTC 주문 |
| POST /v1/orders/{orderId}/cancel | 잔여 주문 취소 |
| GET /v1/orders/{orderId} | 본인 주문 현재 상태 |
| GET /v1/commands/by-request-id/{requestId} | 본인 요청의 확정 결과 |

이후 주문·체결 목록을 추가했습니다. GET /v1/orders와 GET /v1/trades는 기간 필수·최대 31일·복합 커서를 사용합니다. [목록 안내](history-guide.md). GET /v1/balances도 추가했으며 balances:read 권한을 요구합니다. [잔고 안내](balance-guide.md). 관리자 API는 후속 구현입니다.

주문 본문:

```json
{"requestId":"buy-0001","market":"BTC-USDT","side":"BUY","type":"LIMIT","timeInForce":"GTC","price":"60000.00","quantity":"0.01000000"}
```

취소 본문:

```json
{"requestId":"cancel-0001"}
```

실제로 등록된 시장과 유효한 고객 토큰이 필요합니다. requestId는 1~128자이며 결과 조회 URL에서 사용하기 쉽게 영문·숫자·하이픈을 권장합니다. 가격·수량은 지수 표기 없이 보냅니다. 응답의 수량은 문자열입니다.

## 결과와 다시 요청하기

성공·거절의 확정 응답은 OrderOutcome입니다. commandId, code, orderId, status, filledQuantity, canceledQuantity, remainingQuantity, rootUuid, uuid가 포함됩니다. 응답은 처리 당시 스냅샷이며 현재 상태는 주문 상세로 조회합니다.

- 200: 접수·취소·이미 종료된 주문, 또는 확정 결과 조회 성공.
- 202 RESULT_PENDING: 큐 또는 실행 중입니다. 응답의 uuid는 작업 UUID이며 작업을 취소하지 않습니다.
- 400: 형식 오류, 지정가 GTC 외 주문, 잘못된 숫자 등.
- 401/403: JWT 인증 실패 / scope 또는 등록 고객 권한 부족.
- 404: 접근 가능한 주문·시장·확정 결과 없음.
- 409: 같은 요청 키에 다른 내용.
- 422: 잔고 부족·시장 정지 등 확정 업무 거절.
- 503: 큐 포화·엔진 미준비 또는 COMMIT_RESULT_UNKNOWN.

주문·취소의 업무 거절은 OrderOutcome으로 반환합니다. 컨트롤러 단계 오류는 ProblemDetail을 사용하며 인증 필터의 401/403은 Spring Security 기본 응답입니다. 전체 오류 형식 통일은 후속 작업입니다. X-Header-Token으로 HTTP 요청 UUID를 확인할 수 있습니다.

결과 조회가 404여도 이미 접수된 작업이 실행 중일 수 있습니다. 실행 중 명령을 별도 저장하지 않으므로 조회 API는 확정 결과만 반환합니다. 새 키로 바꾸지 말고 같은 키와 내용으로 재시도합니다. 결과 조회의 200은 조회 성공이며 원래 거래의 성공·거절은 body.code를 확인합니다.

신규 주문에서 존재하지 않는 시장은 큐에 넣기 전에 404로 거절합니다. 이 경우 명령을 저장하지 않습니다. 시장 정지나 잔고 부족처럼 큐 안에서 판단한 거절은 DB에 확정합니다.

## 검증과 남은 작업

실제 PostgreSQL에 대한 취소 테스트는 전체·부분 체결 후 취소, 이미 종료된 주문, 재요청, 소유권, 거래 정지, 예약 수수료, 저장 실패 롤백과 커밋 후 응답 유실을 확인합니다. HTTP 테스트는 실제 RSA 서명, 잘못된 서명·발급자·대상·만료, scope, 등록 고객, 본인 데이터 접근, 202와 재요청을 확인합니다.

실제 인증 공급자 연결과 로그인 화면은 별도로 필요합니다. 운영용 요청 제한·엔진 readiness·부하 성능·키 서버 장애·관리자 인증은 완료로 간주하지 않습니다. 인증 비밀·실제 고객 토큰을 저장소에 넣지 않습니다.

검증 완료: 단위 37개 + DB·HTTP 통합 45개 = 총 82개, 실패·건너뜀 0개. 로컬 PostgreSQL 16.14에서 전체 검증 후 JWT 누락 필드 차단을 추가 확인했고, 최종 소스 `acf654e`는 PostgreSQL 18.1 GitHub Actions 전체 빌드·검증을 통과했습니다. [CI 결과](https://github.com/kornpro/titan-exchange/actions/runs/37874379694).
