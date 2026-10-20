# 관리자 API 명세 초안

> 2026-10-12 현재: OIDC 관리자 로그인 기반·역할별 권한 검사·시장 목록·주문 ID 상세 화면을 구현했습니다. 관리자 잔여 취소 폼·확정 결과 조회·감사 로그도 추가했습니다. [취소와 감사 구현](../development/admin-cancel-guide.md). [시장 중지·재개](../development/market-control-guide.md)도 같은 거래 큐와 감사 기록에 연결했습니다. [실패 알림 조회·수동 재시도](../development/outbox-retry-guide.md)도 구현했습니다. 아래의 나머지 메뉴와 JSON 변경 API는 목표 명세이며, `/admin/api`는 아직 전부 차단합니다. [현재 구현과 설정](../development/admin-guide.md).

화면 /admin, 작업 API /admin/api를 사용합니다. Spring Security 세션 인증, 변경 요청 CSRF, 서버 기능 권한을 적용합니다. 메뉴 비노출만으로 접근을 통제하지 않습니다.

| 메서드 | /admin/api 하위 경로 | 기능 |
|---|---|---|
| GET | /dashboard | 지표 |
| GET | /orders 및 /orders/{id} | 주문 검색·상세 |
| POST | /orders/{id}/cancel | 관리자 취소 |
| GET | /trades | 체결 |
| GET | /accounts/{id}/balances | 계정 잔고 |
| GET | /ledger | 원장 |
| GET | /transactions/{id} | 명령·업무 이력 |
| GET | /traces/{rootUuid} | 저장 이력 및 Kibana 링크 |
| GET | /markets | 거래쌍 |
| POST | /markets/{id}/pause 및 /resume | 신규 주문 제어 |
| GET | /outbox | 발송 상태 |
| POST | /outbox/{id}/retry | 허용된 실패 작업 재시도 |
| GET | /audit-logs | 감사 조회 |

변경 본문은 requestId와 reason을 받습니다. 주문/시장 변경은 전용 거래 명령 경로로 전달하고 성공 감사 이력을 같은 tx에 저장합니다. Outbox 재시도는 전송만 재시도하며 거래를 재실행하지 않습니다.

관리자·역할 관리의 세부 CRUD API는 로그인 공급자와 권한 운영 규칙을 정한 후 확정합니다. 로그 전체는 DB 조회 API가 아니라 Kibana에서 확인합니다.

## 주문 대사 조회

`GET /admin/reconciliation?orderId={UUID}`는 `RECONCILIATION_READ` 권한이 필요합니다. ID 생략 시 입력 화면, 잘못된 형식은 400, 없는 주문은 404, DB 오류·시간 초과는 503입니다. 조회 성공은 200이며 불일치 여부는 항목별 결과에 표시합니다. 거래 데이터를 수정하지 않습니다. [검사 범위와 한계](../development/reconciliation-guide.md)를 확인하세요.

## 계정·자산별 잔고 대사

`GET /admin/reconciliation/balance?accountId={UUID}&asset=TQUOTE`는 `RECONCILIATION_READ` 권한으로 조회합니다. 두 값 모두 생략하면 입력 화면, 하나만 입력하거나 형식 오류면 400, 없는 잔고는 404, DB 오류·시간 초과는 503입니다. 조회 성공은 200이며 불일치는 화면 결과에 표시합니다. [개시 원장·보관 전제](../development/balance-reconciliation-guide.md)를 확인하세요.


## 잔고 대사 저장 이력

- `POST /admin/reconciliation/balance/runs`: 폼 `accountId`, `asset`, `requestId`(모두 필수). OIDC 세션·CSRF와 `RECONCILIATION_RUN` 권한이 필요합니다. 서버가 다시 점검 후 저장하고 상세 화면으로 리다이렉트합니다. 동일 실행자·요청 ID는 최초 결과를 반환하며 대상이 다르면 409입니다.
- `GET /admin/reconciliation/balance/run?id=UUID`: 저장된 과거 결과 상세. 없으면 404입니다.
- `GET /admin/reconciliation/balance/runs?accountId=UUID&asset=TQUOTE`: 저장 이력. 선택 파라미터 `from`, `to`(UTC ISO 시각, 소수 6자리 이하), `afterTime`, `afterId`. 기본 최근 24시간, 최대 31일 `[from,to)`, 계정·자산 필수, 저장 시각·ID 오름차순 50건입니다. 커서는 두 값을 함께 전달합니다.

GET은 `RECONCILIATION_READ` 권한으로 조회합니다. 잘못된 값 400, 권한 없음 403, DB 장애 503입니다. 저장 여부가 불명확하면 같은 요청 ID로 재시도하거나 이력을 조회합니다. 저장 보고서는 현재 상태를 보장하지 않습니다.


## 정기 잔고 점검

`RECONCILIATION_READ` 권한의 OIDC 관리자만 조회합니다. 화면에서 실행 설정·금액·진행 상태를 변경하는 API는 제공하지 않습니다.

- `GET /admin/reconciliation/batches`: 선택 `from`, `to`, `afterTime`, `afterId`. 기본 최근 24시간, 최대 31일 `[from,to)`. 시각 소수 6자리 이하, 커서 두 값 함께. 시작 시각·ID 순 50건.
- `GET /admin/reconciliation/batch?id=UUID`: 회차 상세와 불일치·실패 항목. 선택 `afterAccount`, `afterAsset` 두 값 함께. 계정·자산 순 50건.

잘못된 값 400, 권한 없음 403, 없는 회차 404, DB 조회 실패 503. 진행 중·실패 존재·0건 처리와 단순 빈 목록을 구분합니다.


## 운영 홈의 점검 요약

GET /admin 및 /admin/에서 RECONCILIATION_READ 권한을 가진 관리자에게만 요약을 표시합니다. 같은 읽기 스냅샷의 DB 시각으로 진행 정체를 판단합니다. 조회 실패는 HTTP 503이며 정상으로 표시하지 않습니다. 이력 없음·진행 회차 없음도 정상 판정이 아닙니다. 상태나 금액을 변경하는 API는 추가하지 않습니다.


## 점검 문제 확인·조치 이력

- GET /admin/reconciliation/issue: batchId, accountId, asset 필수. afterId는 선택, 기본 0이며 음수 불가. RECONCILIATION_READ 권한. 원래 항목과 기록 50건을 조회합니다.
- POST /admin/reconciliation/issue/notes: batchId, accountId, asset, requestId(UUID), kind(ACKNOWLEDGED/ACTION_NOTE), memo(1~2000자) 필수. RECONCILIATION_NOTE 권한과 CSRF. 성공 시 저장한 기록 위치의 상세로 리다이렉트합니다.

잘못된 입력 400, 권한 없음 403, 없는 문제 404, 같은 요청 ID의 다른 내용 409, DB 조회·저장 실패 503입니다. 실행자는 로그인 정보에서 얻으며 클라이언트가 지정하지 않습니다. 같은 요청은 원래 기록을 반환합니다. 원래 점검 결과는 바뀌지 않습니다.

## 입출금 한 건 대사

`GET /admin/reconciliation/transfer`: `kind`는 DEPOSIT(기본) 또는 WITHDRAWAL, `id`는 입출금 UUID이다. ID를 생략하면 입력 화면을 표시한다. OIDC 관리자 세션과 `RECONCILIATION_READ` 권한이 필요하다. 입력 오류 400, 권한 없음 403, 대상 없음 404, DB·트랜잭션 오류 503이다.

현재 상태와 내부 원장, 출금의 주문+출금 예약 합계를 읽기 전용으로 비교한다. 결과를 저장하거나 금액을 변경하지 않는다. [비교 범위](../development/transfer-reconciliation-guide.md)를 참고한다.

## 기간별 입출금 일괄 점검

- `GET /admin/reconciliation/transfer-batches`: 요청 생성 시각 기준 from/to, 선택 afterTime/afterId. 기본 최근 24시간, 최대 31일, 50+1건 조회. RECONCILIATION_READ.
- `POST /admin/reconciliation/transfer-batches`: requestId(UUID), kind(DEPOSIT/WITHDRAWAL), from/to(입출금 생성 시각 범위). 최대 31일, 종료는 현재 이하. RECONCILIATION_RUN, OIDC 세션과 CSRF 필요. 요청 저장 후 상세로 리다이렉트. 같은 관리자·요청 ID·내용은 최초 회차 반환, 다른 내용은 409.
- `GET /admin/reconciliation/transfer-batch?id=UUID`: 선택 afterTime/afterId(대상 생성 시각·UUID를 함께), issuesOnly(false 기본). 50+1건 조회, RECONCILIATION_READ.

시각은 UTC ISO·소수 최대 6자리, 시작 포함·종료 제외. 입력 오류 400, 권한 없음 403, 없는 회차 404, 요청 충돌 409, DB·트랜잭션 오류 503. 실제 실행은 별도 작업자가 필요하며 자동 금액 보정은 없다. [설계와 운영 한계](../development/transfer-batch-guide.md).

## 입출금 점검 결과의 확인·조치 기록

- GET /admin/reconciliation/transfer-result: batchId, transferId 필수 UUID. afterId는 기본 0, 음수 불가. RECONCILIATION_READ. 기록 번호 순 50건 조회.
- POST /admin/reconciliation/transfer-result/notes: batchId, transferId, requestId(UUID), kind(ACKNOWLEDGED/ACTION_NOTE), memo(1~2000자) 필수. RECONCILIATION_NOTE와 CSRF. 작성자는 세션에서 결정한다. 저장된 기록 위치로 리다이렉트한다.

같은 관리자·요청 ID의 같은 내용은 최초 기록 반환, 다른 내용은 409. 입력 오류 400, 권한 없음 403, 없는 저장 결과 404, DB·트랜잭션 오류 503. 원래 검사 결과와 금액을 변경하지 않는다. [설계 안내](../development/transfer-result-notes-guide.md).
