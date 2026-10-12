# 관리자 실패 알림 재시도

관리자는 실패한 알림을 찾아 사유를 남기고 **한 번 더 발송하도록 예약**할 수 있습니다. 주문·체결·잔고·원장을 다시 처리하지 않습니다. 예약 성공과 실제 발송 성공은 다릅니다.

## 업무 흐름과 코드

1. `/admin/outbox`에서 생성 기간으로 실패 알림을 검색하거나 알림 ID로 상세를 엽니다.
2. 상세에서 상태·중복 방지 키·원래 거래의 추적 UUID·발송 시도 이력을 확인합니다. 본문과 인증 비밀은 노출하지 않습니다.
3. 관리자가 사유를 입력합니다. `AdminOutboxController`가 폼을 받고 `AdminOutboxService`가 권한을 다시 검사합니다.
4. `admin_outbox_retries`에 관리자별 요청 ID를 등록합니다. 이미 처리한 동일 요청이면 저장된 결과만 반환합니다.
5. `AdminOutboxMapper`가 대상 outbox 행을 잠급니다. FAILED만 RETRY_WAIT으로 변경하고 `max_attempts=attempt_count+1`로 설정합니다. 기존 시도 횟수·본문·delivery_key는 유지합니다.
6. 예약 결과와 `admin_audit_logs`를 같은 DB 트랜잭션에서 저장합니다. 감사 저장 실패 시 예약도 롤백됩니다.
7. 기존 Outbox 작업자가 별도 트랜잭션으로 가져가 RestClient로 전송합니다. 이번 추가 기회가 실패하면 다시 FAILED가 됩니다. 운영자가 새 요청 ID로 다시 예약할 수 있습니다.

거래 큐와 commands에는 넣지 않습니다. HTTP 요청 안에서 외부 서버에 전송하지 않으므로 DB 행 잠금을 잡은 채 네트워크를 기다리지 않습니다. 추가 프레임워크 없이 기존 MyBatis와 Outbox 작업자를 사용합니다.

## 중복과 동시성

`(admin_id,request_id)`가 중복 방지 키입니다. 같은 키와 같은 대상·사유는 이전 결과를 반환합니다. 그 이후 실제 발송이 다시 실패해도 과거 요청을 재전송해서 발송 기회가 추가되지는 않습니다. 같은 키에 다른 대상 또는 사유는 409입니다.

서로 다른 요청이 같은 FAILED 행을 동시에 예약하면 행 잠금으로 순서를 정합니다. 먼저 예약된 행을 읽은 후속 요청은 OUTBOX_NOT_FAILED입니다. 중간에 작업자가 실제 추가 발송을 마쳐 다시 FAILED가 됐다면 새 요청은 새 기회를 예약할 수 있습니다.

PENDING·RETRY_WAIT·PROCESSING·SUCCEEDED는 재예약하지 않습니다. 만료된 PROCESSING도 관리자가 강제로 빼앗지 않고 기존 만료 복구 절차를 따릅니다. 시도 번호가 정수 한도에 도달하면 ATTEMPT_LIMIT_REACHED로 거절합니다.

FAILED는 상대 서버가 처리하지 않았다는 보장이 아닙니다. 재발송에도 동일한 delivery_key를 Idempotency-Key로 보내므로 수신 서버의 영속적인 중복 처리 방지가 필수입니다.

## 경로와 권한

| 경로 | 권한 | 용도 |
|---|---|---|
| GET `/admin/outbox` | OUTBOX_READ | 실패 목록 |
| GET `/admin/outbox/detail?id=...&after=0` | OUTBOX_READ | 상세와 시도 이력 |
| POST `/admin/outbox/{id}/retry` | OUTBOX_RETRY | 재예약 폼 |
| GET `/admin/outbox/result?requestId=...` | OUTBOX_READ | 로그인 관리자 본인의 확정 결과 |

VIEWER는 조회만, OPERATOR와 SUPERADMIN은 조회·재예약을 할 수 있습니다. POST는 CSRF 토큰·requestId(1~128자)·reason(공백 제외 내용 필수, 최대 1000자)가 필요합니다. JSON `/admin/api`는 아직 제공하지 않습니다.

RETRY_SCHEDULED는 200, OUTBOX_NOT_FOUND는 404, OUTBOX_NOT_FAILED·ATTEMPT_LIMIT_REACHED·요청 내용 충돌은 409입니다. DB 응답을 확인하지 못하면 503과 결과 조회 링크를 제공합니다. 이때 새 키를 발급하지 말고 같은 요청의 결과를 먼저 조회합니다. 조회 404도 다른 요청이 아직 처리 중일 가능성이 있어 미접수의 증명은 아닙니다.

## 대용량 조회와 UUID

실패 목록은 알림 **생성 시각** 기준 `[from,to)` 최대 31일, 기본 최근 24시간입니다. 오래전에 생성되어 오늘 실패한 알림은 생성 기간을 바꾸거나 ID로 조회합니다. FAILED 부분 인덱스 `(created_at,id)`를 사용하고 51건을 읽어 50건과 다음 커서를 제공합니다. OFFSET과 전체 COUNT를 사용하지 않습니다. 상태가 바뀌는 실시간 목록이므로 고정 스냅샷은 아닙니다.

발송 시도는 `(outbox_id,attempt_number)`의 기존 유일 인덱스로 50건씩 조회합니다. 시도 번호 순서가 발송 이력의 순서입니다.

관리자 요청에는 별도 root_uuid와 실행 uuid가 있습니다. 감사의 action=OUTBOX_RETRY, target_type=OUTBOX, target_id=알림 ID로 연결합니다. 실제 재발송은 원래 거래의 root_uuid/parent_uuid를 유지하고 매 시도마다 새 실행 uuid를 생성합니다. 관리자 요청 UUID와 원래 거래 UUID는 상세·결과 화면에서 구분합니다. Kibana에서는 실행 uuid별 sequence, 거래 흐름은 root_uuid와 parent_uuid를 함께 사용합니다.

## 운영과 검증

Flyway V5가 결과 테이블·권한·부분 인덱스를 추가합니다. 감사 테이블의 월별 파티션을 미리 생성해야 합니다. 실제 OIDC 공급자와 알림 수신 서버는 아직 연결하지 않았으며 `ADMIN_ENABLED=false`, `OUTBOX_ENABLED=false`가 기본입니다. 예약만으로 작업자를 활성화하지 않습니다.

통합 테스트는 추가 1회 제한, 거래 불변, 원래 전달 키·UUID 보존, 과거 요청 재전송, 성공·처리 중 알림 차단, 오래된 작업자 완료 거절, 권한·CSRF·사유, 감사 실패 롤백, 동시 요청, 조회 화면과 커서를 검사합니다.

소스 `b8cd37c`에서 총 137개(단위 44개, DB·HTTP·화면 통합 93개) 테스트를 제공합니다. 로컬 PostgreSQL 16.14에서 전체 검증 136개 통과 후 마지막 51건 페이징 사례를 추가해 관리자 통합 29개를 재검증했습니다. [GitHub PostgreSQL 18.1 전체 자동 검증](https://github.com/kornpro/titan-exchange/actions/runs/38196023771)에서 같은 커밋의 전체 결과를 확인할 수 있습니다. 실제 생성된 스키마 27개 테이블·193개 컬럼도 확인했습니다.
