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

## 첫 구현 상태 — 2026-10-08

`GET /v1/markets`만 공개 조회로 구현했습니다. 현재 필드는 symbol/baseAsset/quoteAsset/status이며 시장별 거래 규칙 조회는 후속 구현입니다. cursor는 마지막 시장 symbol이고 오름차순으로 정렬합니다. size 기본 50, 최대 200입니다. UUID는 X-Header-Token 응답 헤더로 확인합니다. 나머지 API와 JWT 인증, 업무 오류 확장 필드는 아직 구현하지 않았습니다.
