# 운영 경보: 발견 → 보관 → 전송 → 재시도

거래 금액을 고치는 기능이 아니라 운영자가 확인할 문제를 전달하는 기능입니다. 주문 결과 Outbox와 별도인 `operational_alerts` 테이블을 사용합니다. 경보 수신 서버 장애가 주문 결과 발송의 대기열을 차지하지 않습니다.

## 어떤 문제를 알리나

| 종류 | 감지 조건 | 중복을 구분하는 원인 ID |
|---|---|---|
| BALANCE_MISMATCH | 정기 잔고 점검에서 불일치 건수 > 0 | 점검 회차 ID |
| BALANCE_CHECK_ERROR | 정기 잔고 점검에서 검사 오류 건수 > 0 | 점검 회차 ID |
| BALANCE_CHECK_STALLED | 실행 중인 점검의 마지막 진행 이후 기본 300초 경과 | 점검 회차 ID |
| OUTBOX_FAILED | 주문 결과 알림이 최종 FAILED 상태 | Outbox ID |

수동 대사 결과는 이번 감지 대상이 아닙니다. 점검 오류는 잔고 불일치가 확인되었다는 뜻이 아닙니다. 회차가 아직 실행 중이어도 발견된 불일치·오류를 알립니다. 최근 회차 하나만 읽지 않으므로 경보 작업이 중단된 동안 쌓인 과거 문제도 대상입니다. 활성화 전에 누적 실패 건을 확인합니다.

## 코드 읽는 순서

1. `OperationalAlertMapper.xml`: 네 원인을 조회하고 종류+원인 ID의 UNIQUE로 중복 등록을 막습니다. 한 번에 최대 100건 등록합니다.
2. `OperationalAlertSchedule.runOnce()`: 등록을 커밋하고 전송할 경보 한 건을 확보·커밋합니다.
3. `OperationalAlertDelivery.send()`: DB 트랜잭션 밖에서 RestClient로 HTTP를 보냅니다.
4. 2xx이면 현재 시도 번호와 유효한 확보 시간을 확인한 뒤 sent_at을 기록합니다. 나머지 응답·연결 오류는 미전송 상태로 남습니다.

기본값은 꺼짐입니다. 활성화하면 작업 종료 후 10초 간격으로 실행하며 한 번에 한 건을 발송합니다. 확보 시 next_attempt_at을 60초 뒤로 미룹니다. 프로세스 중단이나 실패 뒤에는 이 시간이 지난 경보를 다시 확보할 수 있습니다. 성공 기록에 실패한 경우도 재전송 가능하므로 수신 측 중복 방지가 필수입니다. 거래·잔고·원장을 수정하지 않습니다.

## 설정과 수신 계약

- OPERATIONAL_ALERTS_ENABLED=true
- OPERATIONAL_ALERTS_URL: 수신 서버의 HTTPS 주소
- OPERATIONAL_ALERTS_BEARER_TOKEN: 필요할 때만 지정하는 수신 서버 인증 토큰
- RECONCILIATION_STALE_SECONDS: 정체 판단 시간, 기본 300초, 최소 60초

연결 제한 3초, 응답 제한 5초이며 리다이렉트는 따라가지 않습니다. 토큰·응답 본문·예외 원문을 로그로 남기지 않습니다. 특정 메신저의 전용 본문 형식은 구현하지 않았습니다. 다음 계약을 받는 웹훅 수신기가 필요합니다.

```json
{"alertId":"경보 UUID","kind":"BALANCE_MISMATCH","sourceId":"점검 회차 UUID"}
```

Idempotency-Key는 alertId입니다. 같은 경보 재전송에서는 ID와 본문이 같습니다. 수신 서버는 키 저장과 알림 접수를 원자적으로 처리하고 같은 키의 재요청에도 성공 응답을 돌려줘야 합니다. 2xx는 수신 접수 완료이며 사람이 읽었다는 뜻이 아닙니다. HTTP 전송 자체가 정확히 한 번이라는 보장은 없습니다.

## Kibana

경보 UUID를 root_uuid로 사용합니다. 매 전송 시도는 새로운 uuid를 가지며 parent_uuid는 경보 UUID입니다. root_uuid로 전체 재시도를 찾고 uuid 안에서 sequence 오름차순으로 봅니다. 원래 주문의 root_uuid와는 별개이며 source_id로 원본 점검·Outbox를 찾습니다.

OPERATIONAL_ALERT_STARTED → OPERATIONAL_ALERT_FINISHED 또는 OPERATIONAL_ALERT_DELIVERY_UNKNOWN 순으로 읽습니다. DB 접근 실패는 OPERATIONAL_ALERT_CHECK_FAILED로 기록합니다. DB나 애플리케이션 자체가 멈추면 이 경보 기능도 동작하지 않으므로 외부 가용성 감시가 별도로 필요합니다.

## 검증

`OperationalAlertDatabaseTest`는 전용 titan_test DB와 테스트가 만든 loopback HTTP 수신기로 감지, 동일 원인의 중복 등록 방지, 최근 진행의 정체 제외, 확보 만료 후 재시도, 이전 시도의 완료 기록 차단을 확인합니다. 503 후 204 응답을 재현하여 같은 ID·본문, 새로운 실행 UUID, 확보 상태의 사전 커밋, 성공 후 추가 전송 없음도 확인합니다. 테스트 HTTP는 로컬 검증 전용이며 실제 활성화 설정은 HTTPS만 허용합니다.

## 이번 범위와 후속

동일 종류+동일 원인에는 영구적으로 한 경보만 보냅니다. 같은 점검 회차의 정체가 해소되었다 재발하거나 같은 Outbox가 수동 재처리 후 다시 실패해도 새 경보를 만들지 않습니다. 회복 알림·주기적 재알림·담당자 확인·관리자 경보 화면은 후속입니다. 경보 이력을 삭제하면 과거 원인이 다시 감지되므로 임의 삭제하지 않습니다.

미전송 경보는 60초 이상 간격으로 횟수 제한 없이 재시도합니다. 잘못된 인증·주소도 자동 복구되지 않으므로 로그와 미전송 목록을 확인해야 합니다. 큰 장애 때 개별 경보가 많이 발생하면 전달이 지연될 수 있습니다. 원인 조회의 대량 이력 비용, 경보 묶음 전송·전송량 제한·보존 정책은 추가 측정과 설계가 필요합니다. 실제 외부 수신처 전송과 운영 HTTPS 인증서 연결은 아직 검증하지 않았습니다.

2026-10-16 로컬 Java 25 / PostgreSQL 16 전용 DB에서 build + databaseTest 검증: 일반 45개, DB 148개(경보 3개 포함), 실패·오류·건너뜀 0개. 목표 PostgreSQL 18 검증은 저장소 CI 결과를 별도로 확인합니다.

출금 경보 3종을 V16으로 추가했습니다. [출금 점검 기준과 중복 방지 정책](withdrawal-monitor-guide.md)을 확인합니다.

입출금 점검 회차의 TRANSFER_MISMATCH, TRANSFER_CHECK_ERROR, TRANSFER_CHECK_STALLED도 같은 경로로 전달합니다. sourceId는 회차 ID입니다. [조건·진행 시각·중복 방지 안내](transfer-batch-alert-guide.md)를 참고하세요.
