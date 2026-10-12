# 관리자 취소와 감사 기록 읽기

관리자는 고객 주문의 **남은 수량만 취소**합니다. 체결된 거래를 되돌리거나 잔고를 덮어쓰지 않습니다. 고객 취소와 같은 거래 큐·예약 해제·원장 저장 코드를 사용합니다.

## 화면에서 시작하는 흐름

1. 운영 관리자(OPERATOR 또는 SUPERADMIN)가 주문 상세를 조회합니다.
2. 활성 주문에만 취소 양식이 나타납니다. 사유는 필수이며 1~1000자입니다. 서버가 생성한 요청 ID가 양식에 함께 들어갑니다.
3. POST 요청에서 세션·ORDER_CANCEL 권한·CSRF 토큰을 검사합니다.
4. `AdminOperationController`가 로그인한 관리자의 인증 주체를 찾아 `AdminCancelOrder`를 거래 큐에 넣습니다. 고객 ID로 가장하지 않습니다.
5. 거래 스레드가 엔진 소유권과 순번을 확인한 뒤 관리자 활성 상태와 취소 권한을 다시 읽습니다. 큐 대기 중 회수된 권한으로는 취소할 수 없습니다.
6. 기존 취소 코드가 주문을 잠그고 잔여 예약을 해제합니다. 주문·잔고·원장·명령 결과·Outbox·성공 감사 기록을 같은 DB 트랜잭션에 저장합니다.
7. DB 커밋이 끝난 후에만 메모리 주문장에서 제거합니다.

예: 2개를 매수하는 주문이 0.5개 체결됐다면, 관리자 취소 후 체결 수량은 0.5개, 취소 수량은 1.5개입니다. 이미 종료된 주문은 ORDER_ALREADY_CLOSED로 응답하고 자금을 다시 움직이지 않습니다.

## 읽을 파일

| 파일 | 역할 |
|---|---|
| `trading/AdminCancelOrder.java` | 관리자·요청 ID·주문·사유·접속 IP |
| `admin/AdminOperationController.java` | 취소 양식, 확정 결과와 감사 검색 화면 |
| `trading/TradingEngine.java` | 기존 단일 큐에서 관리자 취소 실행 |
| `trading/OrderTransactionService.java` | 고객·관리자 취소가 공유하는 거래 처리 |
| `admin/AdminAuditService.java` | 거래에 참여하는 감사 기록과 별도 실패 기록 |
| `admin/AdminAuditMapper.java`, `mappers/AdminAuditMapper.xml` | 권한·변경 전후·감사 조회 SQL |
| `admin/AdminDeniedAudit.java` | HTTP 단계에서 거절된 등록 관리자의 취소 시도 |
| `V3__admin_cancel_permissions.sql` | 운영·최고 관리자에게 취소와 감사 조회 권한 부여 |

추상 취소 전략이나 별도 이벤트 프레임워크를 만들지 않았습니다. 관리자 전용 요청을 구분하고 실제 예약 해제는 기존 코드를 공유합니다. 명령 종류는 기존 CANCEL_ORDER이며 actor_id는 관리자 principal ID입니다.

## 중복 요청과 결과 확인

중복 기준은 `관리자 principal ID + requestId`입니다. 동일 키·동일 주문·동일 사유는 저장한 결과를 돌려줍니다. 사유를 포함한 내용이 달라지면 충돌로 거절합니다. 재전송 때 접속 IP가 바뀌어도 같은 업무로 봅니다.

응답 대기 시간을 넘으면 202 화면을 반환하지만 큐 작업은 계속됩니다. 새 요청 ID를 만들지 말고 결과 확인 링크를 사용합니다. `/admin/cancel-result?requestId=...`는 로그인한 관리자 본인의 확정 결과만 읽습니다. 결과 없음(404)은 미접수의 증명이 아닙니다. 아직 처리 중일 수 있습니다.

- POST `/admin/orders/{orderId}/cancel`: 폼 필드 requestId, reason, CSRF 토큰.
- GET `/admin/cancel-result`: 본인의 확정 결과.
- GET `/admin/audit`: AUDIT_READ 권한으로 감사 조회.

JSON `/admin/api` 경로는 아직 제공하지 않습니다. 고객 API 인증과 본인 주문 제한은 유지됩니다. 등록된 권한이 없는 최고 관리자도 우회할 수 없습니다.

## 감사 로그가 의미하는 것

성공 기록에는 관리자 ID·명령 ID·주문 ID·사유·변경 전후 상태와 수량/예약액·root_uuid/uuid/parent_uuid·접속 IP를 저장합니다. IP는 서버가 직접 확인한 remote address이며 임의의 전달 헤더를 신뢰하지 않습니다.

| 상황 | 감사 기록 |
|---|---|
| 취소 확정, 이미 종료된 주문 확인 | 거래와 같은 트랜잭션의 SUCCEEDED |
| 대상 주문 없음 | 거절 명령과 같은 트랜잭션의 REJECTED |
| 실행 시 권한 없음, 요청 키 충돌, 큐 거절 | 별도 트랜잭션의 REJECTED |
| 등록 관리자의 HTTP 권한/CSRF 거절 | 별도 REJECTED, HTTP_ACCESS_DENIED |
| 실행 중 DB/메모리 오류 등 확정 여부를 단정할 수 없음 | 별도 UNKNOWN, COMMIT_RESULT_UNKNOWN |

성공 감사 저장이 실패하면 취소·잔고·원장·Outbox까지 롤백되고 거래 엔진은 복구를 위해 중지합니다. 성공 커밋 후 메모리 반영 실패처럼 이미 확정된 거래에도 UNKNOWN 시도 기록이 추가될 수 있습니다. 성공 기록과 명령 결과를 함께 확인해야 합니다.

DB 자체가 접근 불가능하면 별도 실패 기록도 저장하지 못할 수 있습니다. 이때 ADMIN_AUDIT_WRITE_FAILED 운영 로그를 남깁니다. 익명·비활성/미등록 관리자와 잘못된 입력은 성공 거래 감사로 기록하지 않으며 HTTP 로그를 확인합니다. 운영자가 입력한 사유를 HTML로 실행하지 않고 텍스트로 표시합니다.

동일 요청의 성공 재조회/재전송은 기존 성공 감사 기록을 복제하지 않습니다. 요청별 HTTP UUID와 기존 확정 결과의 UUID는 다를 수 있습니다. 화면은 이번 시도 UUID와 확정 결과 UUID를 구분합니다.

## 대용량 조회와 파티션

root UUID와 최대 31일의 `[from,to)` 기간을 사용합니다. 시각은 UTC이며 기본 기간은 최근 24시간입니다. 과거 요청은 기간을 변경해야 합니다. 기존 root_uuid·occurred_at·id 인덱스와 시간 파티션을 사용합니다.

한 번에 51개를 읽어 50개만 표시하고 다음 페이지 존재를 확인합니다. 다음 위치는 `(occurred_at,id)`입니다. 동일 시각의 행도 ID로 구분합니다. 전체 COUNT/OFFSET은 없습니다. 검색 조건을 바꾸면 처음부터 조회합니다. 조회 중 새 기록이 추가되는 것은 고정 스냅샷으로 묶지 않습니다.

운영 전 `db/operations/create_partitions.sql`로 admin_audit_logs를 포함한 월별 파티션을 미리 생성해야 합니다. 해당 월 파티션이 없으면 성공 감사 저장과 취소가 함께 실패합니다. 테스트에만 기본 파티션을 생성합니다.

## 검증

소스 `9760bee` 기준 로컬 PostgreSQL 16.14에서 총 122개(단위 43개, DB·HTTP·화면 통합 79개)가 통과했습니다. [GitHub PostgreSQL 18.1 검증](https://github.com/kornpro/titan-exchange/actions/runs/38193250326)에서 동일 커밋의 자동 검증 결과를 확인할 수 있습니다. 관리자 통합 테스트는 기존 6개에 취소·감사 관련 9개를 더한 15개입니다.

관리자 취소·중복 방지·부분 체결 보존·이미 종료된 주문·권한 회수·사유 충돌·CSRF·접근 거절 감사·감사 저장 장애 롤백·없는 주문·엔진 미실행·응답 시간 초과 후 결과 확인·같은 시각의 커서 경계를 실제 PostgreSQL에서 검사합니다. 기존 고객·원장·Outbox 테스트도 함께 실행합니다. 실제 OIDC 공급자 연결 및 운영 부하 검증은 별도입니다.
