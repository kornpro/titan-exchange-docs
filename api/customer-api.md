# 고객 API 명세 초안

기본 경로는 /v1이며 인증 계정은 JWT Resource Server가 검증합니다. 인증 공급자는 미확정입니다. 가격·수량은 문자열, 시각은 UTC ISO 8601입니다. 경로·필드는 구현 전 계약 테스트로 고정할 초안입니다.

| 메서드 | 경로 | 기능 |
|---|---|---|
| POST | /v1/orders | 지정가 GTC 주문 |
| POST | /v1/orders/{orderId}/cancel | 잔여 주문 취소 |
| GET | /v1/orders/{orderId} | 본인 주문 현재 상태 |
| GET | /v1/orders | 본인 주문 목록 |
| GET | /v1/trades | 본인 체결 목록 |
| GET | /v1/balances | 사용 가능·예약 잔고 |
| GET | /v1/markets | 시장·규칙 |
| GET | /v1/commands/by-request-id/{requestId} | 본인 요청 결과 |

```json
{"requestId":"client-order-0001","market":"BTC-USDT","side":"BUY","type":"LIMIT","timeInForce":"GTC","price":"60000.00","quantity":"0.01000000"}
```

취소 본문은 requestId를 받습니다. 사용자 ID를 본문으로 지정하지 않습니다. 명령 응답에는 commandId, requestId, result, 주문 결과, trace(rootUuid, uuid)를 포함합니다. 명령 응답은 처리 당시 스냅샷이며 이후 상태는 주문 상세로 조회합니다.

## 중복과 조회

같은 actor/requestId/내용은 기존 결과, 다른 내용은 409입니다. 정규화한 내용의 해시를 비교합니다. 실행 UUID는 재요청마다 달라도 기존 commandId로 연결합니다.

결과 조회는 확정 200, 확인된 실행 중 202, 찾지 못함 404입니다. 404가 과거 실행 실패의 증명은 아닙니다. 결과가 불명확하면 동일 키와 내용으로 재요청합니다.

## 목록

기본 50, 최대 200건, items/hasNext/nextCursor를 반환합니다. 시각과 ID로 고정 정렬하며 1건 더 읽어 hasNext를 계산합니다. 기간·시장·상태 변경 시 커서를 초기화합니다. 정확한 전체 count는 기본 제공하지 않습니다.

## 오류

ProblemDetail에 code, requestId, 식별 가능한 commandId, rootUuid, uuid를 추가합니다. 400 형식, 401 인증, 403 권한, 404 접근 가능한 대상 없음, 409 중복 키 충돌, 422 업무 거절, 429 빈도 제한, 503 엔진/큐/DB 장애를 구분합니다. 결과 대기만 초과하고 실행이 계속될 수 있으면 202를 사용합니다.

코드: INSUFFICIENT_BALANCE, INVALID_PRICE_INCREMENT, INVALID_QUANTITY_INCREMENT, ORDER_AMOUNT_TOO_SMALL, ORDER_LIMIT_EXCEEDED, MARKET_PAUSED, ACCOUNT_TRADING_BLOCKED, IDEMPOTENCY_KEY_CONFLICT, QUEUE_FULL, ENGINE_NOT_READY, COMMIT_RESULT_UNKNOWN.

## 현재 구현 상태 — 2026-10-09

이 문서 상단은 전체 목표 계약입니다. 실제 구현은 다음과 같습니다.

- 공개 GET /v1/markets: symbol/baseAsset/quoteAsset/status, symbol 커서, 기본 50·최대 200건.
- JWT 고객 POST /v1/orders, POST /v1/orders/{orderId}/cancel.
- JWT 고객 GET /v1/orders/{orderId}, GET /v1/commands/by-request-id/{requestId}.
- JWT 고객 GET /v1/orders, GET /v1/trades: 기간 필수·최대 31일, 기본 50·최대 200건, 시각+ID 내림차순 커서. [검색 조건과 응답](../development/history-guide.md).
- JWT 고객 GET /v1/balances: balances:read 권한, 사용 가능·예약·합계, 자산 코드 커서. [잔고 설명](../development/balance-guide.md).
- 시장 규칙 응답은 후속 구현입니다.

현재 명령 응답은 OrderOutcome의 commandId/code/orderId/status/filledQuantity/canceledQuantity/remainingQuantity/rootUuid/uuid 구조입니다. requestId와 중첩 trace 객체는 확정 응답에 포함하지 않습니다. 202 응답에는 code/requestId/rootUuid/uuid를 포함합니다. API 오류 형식과 정확한 상태별 동작은 [구현 안내](../development/order-api-guide.md)를 기준으로 합니다.

명령 조회는 확정 결과 200 또는 미발견 404이며, 실행 중 조회 202는 아직 구현하지 않았습니다. 제출 후 대기가 길어지면 POST 응답만 202가 됩니다. 미발견은 실패 증명이 아니므로 같은 키·본문으로 재시도합니다.

JWT 발급자·공개키 주소·audience 설정과 고객 DB 등록이 필요합니다. 기본값은 고객 API와 거래 엔진 모두 비활성입니다. 인증 공급자와 실제 로그인·가입 기능은 포함하지 않았습니다. 주문 쓰기는 orders:write, 주문·체결 조회는 orders:read, 잔고 조회는 balances:read scope를 요구합니다.

출금 전용 withdrawals:read/write scope와 신청·조회·취소·결과 API를 추가했습니다. [전체 계약](../development/withdrawal-web-guide.md)을 참고하세요. 기존 주문 결과 조회는 PLACE_ORDER/CANCEL_ORDER만 반환합니다.

GET /v1/deposits와 /v1/deposits/{id}를 deposits:read scope로 제공합니다. 본인 입금만 조회하며 목록은 from/to 필수·최대 31일·50+1 커서 페이징입니다. 입금 생성/반영 API는 없습니다. [수집·조회 계약](../development/deposit-collection-guide.md)을 참고합니다.
