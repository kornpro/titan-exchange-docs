# 시장 중지·재개 읽기

시장 목록에서 거래쌍을 누르면 현재 상태와 중지/재개 양식이 표시됩니다. 기존 스키마의 OPEN과 PAUSED 두 상태를 사용합니다. 상장 폐지나 강제 청산 기능은 포함하지 않습니다.

## 중지하면 무엇이 바뀌나요?

| 항목 | PAUSED 상태 |
|---|---|
| 신규 주문 | 거래 큐에서 MARKET_PAUSED로 거절 |
| 기존 미체결 주문 | 주문장에 유지 |
| 기존 예약 잔고 | 유지 |
| 고객·관리자 취소 | 허용 |
| 이미 체결된 거래 | 유지 |
| 서버 재시작 | DB의 PAUSED 상태와 미체결 주문장을 복구 |

시장 변경도 주문과 같은 큐에 들어갑니다. 중지 명령보다 먼저 접수된 주문은 먼저 처리될 수 있습니다. 따라서 버튼을 누른 순간까지의 모든 주문을 소급 취소하지 않습니다. 중지 결과가 확정되면 이후 실행되는 신규 주문부터 차단합니다.

재개는 PAUSED → OPEN입니다. 기존 주문장의 가격·접수 순서를 유지합니다. 자산이 비활성이거나 DB 규칙과 메모리 주문장이 다르면 MARKET_NOT_READY로 거절하고 중지 상태를 유지합니다. 점검과 필요한 엔진 복구를 마친 뒤 새 요청 ID로 재개해야 합니다.

## 코드 읽는 순서

1. `AdminOperationController.market/changeMarket`: 시장 상세 화면, 필수 사유와 요청 ID를 받습니다.
2. `AdminMarketChange`: 관리자 주체, 시장 ID, PAUSE/RESUME, 사유를 명시합니다.
3. `TradingEngine`: 기존 제한된 큐에서 실행 순서를 정합니다.
4. `OrderTransactionService.changeMarketOnEngine`: 소유권·순번·현재 권한·중복 키를 확인합니다. 시장 행을 잠그고 변경합니다.
5. `AdminMarketMapper.xml`: 현재 상태와 권한 SQL, status와 updated_at 변경 SQL을 확인합니다.
6. `AdminAuditService.marketCommitted`: 변경 전후 상태와 사유를 같은 거래 트랜잭션에 저장합니다.

상태·명령·결과·감사 기록·엔진 순번이 함께 확정됩니다. 감사 저장 실패 시 모두 롤백하고 엔진을 중지합니다. 시장 상태는 신규 주문 처리 시 DB에서 확인하므로 별도 상태 캐시를 만들지 않았습니다.

시장 상태 변경은 주문 결과 알림과 다른 업무입니다. 현재 MARKET 전용 외부 수신 계약이 없으므로 ORDER_RESULT Outbox 알림을 만들지 않습니다. 시장 변경 이력은 명령 결과와 관리자 감사 로그에서 확인합니다.

## 권한과 재요청

V4 migration은 OPERATOR와 SUPERADMIN에 MARKET_PAUSE, MARKET_RESUME 권한을 명시적으로 부여합니다. VIEWER는 조회만 가능합니다. HTTP와 거래 실행 시 권한을 각각 검사하며 CSRF 보호를 유지합니다.

중복 기준은 관리자 principal ID + requestId이고, 작업 종류·시장 ID·사유를 해시에 포함합니다. 같은 요청의 재전송은 기존 결과만 반환합니다.

예: 중지 요청 A가 확정되고 재개 요청 B로 다시 OPEN이 됐을 때, A를 재전송해도 시장을 다시 중지하지 않습니다. A의 당시 결과(PAUSED)만 반환합니다. 화면도 **처리 당시 상태**라고 표시하며 현재 상태는 시장 목록에서 확인합니다.

다른 요청 ID로 이미 같은 상태를 요청하면 MARKET_ALREADY_PAUSED 또는 MARKET_ALREADY_OPEN을 반환하고 별도 감사 기록을 남깁니다. 시장 상태와 updated_at은 다시 변경하지 않습니다. 같은 키에 다른 내용은 충돌(409)입니다.

## 화면 경로와 결과

| 경로 | 동작 |
|---|---|
| GET `/admin/market?symbol=...` | 시장 상세, MARKET_READ |
| POST `/admin/markets/{marketId}/pause` | 중지, MARKET_PAUSE |
| POST `/admin/markets/{marketId}/resume` | 재개, MARKET_RESUME |
| GET `/admin/market-result?requestId=...` | 본인 시장 변경의 확정 결과, MARKET_READ |

POST는 requestId, reason, CSRF 토큰을 포함한 폼입니다. JSON `/admin/api`는 아직 제공하지 않습니다. 사유는 1~1000자입니다. 결과 코드는 MARKET_PAUSED, MARKET_RESUMED, MARKET_ALREADY_*, MARKET_NOT_FOUND, MARKET_NOT_READY입니다.

응답 대기 시간이 지나면 202를 반환하지만 작업은 계속됩니다. 새 요청 ID로 바꾸지 말고 결과 조회 링크를 사용합니다. 결과 조회의 404는 아직 처리 중일 수도 있으므로 미접수의 증명이 아닙니다. 취소 결과 조회와 시장 결과 조회는 서로 다른 명령 종류를 읽습니다.

기존 OrderOutcome 결과 레코드에 nullable marketId를 추가했습니다. 시장 결과의 orderId/주문 수량은 null이고, 주문 결과의 marketId는 null입니다. 기존 저장 결과도 읽을 수 있도록 주문용 생성자를 유지합니다.

## 감사와 운영

감사 로그는 action=MARKET_PAUSE/MARKET_RESUME, target_type=MARKET으로 구분합니다. 관리자 ID·시장 ID·명령 ID·사유·변경 전후 상태·UUID·직접 확인한 접속 IP를 기록합니다. 조회 화면에서 취소 작업과 구분할 수 있습니다.

등록 관리자의 HTTP 권한/CSRF 거절, 큐 거절, 실행 시 권한 회수와 중복 키 충돌은 별도 REJECTED 기록입니다. 실행 중 확정 여부를 단정할 수 없는 실패는 UNKNOWN으로 기록합니다. DB 장애로 별도 감사 기록도 실패하면 운영 로그에 남깁니다. [취소·감사 복구 원칙](admin-cancel-guide.md)을 동일하게 적용합니다.

운영 전 감사 테이블 월별 파티션, OIDC 연동과 관리자 등록이 필요합니다. 실제 금융 운영 환경 연결과 부하 검증은 아직 별도입니다.

## 검증

소스 `4c9525d` 기준 로컬 PostgreSQL 16.14에서 130개(단위 44개, DB·HTTP·화면 통합 86개)가 통과했습니다. [GitHub PostgreSQL 18.1 자동 검증](https://github.com/kornpro/titan-exchange/actions/runs/38195327014)에서 같은 커밋의 결과를 확인할 수 있습니다. 관리자 통합 테스트에 시장 제어 시나리오 7개를 추가했습니다.

중지 후 신규 주문 거절·기존 예약 유지·취소 허용·재시작 복구·재개 후 기존 주문 체결, 과거 중지 재전송, 중복 키/사유 충돌, 자산 비활성·규칙 불일치 재개 차단, 권한/CSRF/사유 검사, 감사 저장 실패 롤백, 큐 거절과 감사 조회를 검사합니다.
