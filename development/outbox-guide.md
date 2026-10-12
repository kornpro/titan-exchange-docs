# Outbox 발송과 재시도

## 처리 순서

```text
거래 DB 커밋: 주문·잔고·원장·Outbox 저장
  → 발송 작업자가 준비된 작업 1개 확보
  → PROCESSING + 시도 기록을 DB에 커밋
  → DB 트랜잭션 밖에서 RestClient로 POST
  → 짧은 DB 트랜잭션으로 결과 저장
```

발송 실패로 주문이나 잔고를 되돌리지 않습니다. 거래 스레드가 외부 서버의 응답을 기다리지도 않습니다.

## 읽는 순서

| 파일 | 역할 |
|---|---|
| OutboxWorker.runOnce | 만료 작업 복구 → 작업 확보 → 호출 → 결과 저장 |
| OutboxStore | 작업 확보·완료·만료 복구의 짧은 트랜잭션 |
| OutboxMapper.xml | 행 잠금과 소유권 조건, 실제 SQL |
| OutboxSender | 고정된 수신 주소로 RestClient 호출 |
| DeliveryResult | HTTP 응답의 성공·재시도·최종 실패 구분 |
| OutboxConfiguration | 활성화, HTTPS 주소, 제한 시간, 작업자 수 |

기본 2개 플랫폼 스레드가 직접 한 건씩 처리합니다. 무제한 메모리 큐를 추가하지 않았습니다. 작업이 없거나 처리 오류가 나면 1초 후 다시 확인합니다. 작업자 수는 1~8개이며, 여러 서버가 실행되면 전체 동시 발송 수는 서버별 설정의 합입니다.

## 작업 확보와 중단 복구

준비된 행을 `FOR UPDATE SKIP LOCKED`로 읽습니다. 같은 짧은 트랜잭션에서 시도 번호를 증가시키고, 새 lease_owner와 60초 lease_until, RUNNING 시도 기록을 저장합니다. 다른 작업자는 잠긴 행을 기다리지 않고 다음 행을 찾습니다.

완료 UPDATE는 작업 ID·소유권·시도 번호·미만료 조건을 모두 확인합니다. 예전 작업자가 늦게 결과를 보내면 현재 시도를 덮어쓰지 못합니다. 작업 상태와 시도 기록은 함께 커밋합니다.

프로세스가 중단되거나 완료 저장에 실패하면 PROCESSING 상태가 남습니다. 다음 작업자가 만료된 시도를 UNKNOWN/LEASE_EXPIRED로 기록하고 재시도를 예약합니다. 한 번의 실행에서는 만료 작업도 최대 한 건씩 복구합니다. 소유권은 자동 연장하지 않습니다.

## 상태와 재시도

| 상황 | 시도 결과 | 작업 상태 |
|---|---|---|
| HTTP 2xx | SUCCEEDED | SUCCEEDED |
| HTTP 408, 429, 5xx | FAILED | RETRY_WAIT 또는 한도 도달 시 FAILED |
| 그 외 비정상 HTTP 응답 | FAILED | FAILED |
| 연결 오류·시간 초과 | UNKNOWN | RETRY_WAIT 또는 한도 도달 시 FAILED |
| 작업자 중단·소유권 만료 | UNKNOWN | RETRY_WAIT 또는 한도 도달 시 FAILED |
| 미지원 목적지·본문 누락 | FAILED | FAILED, 외부 호출 없음 |

첫 시도 후 기본 대기 시간은 5초, 이후 10·20·40초이며 증가 상한은 300초입니다. 실제 시도는 DB next_attempt_at 이후에 작업자가 확보할 때 시작합니다. 기존 스키마의 max_attempts 기본값은 5입니다. Retry-After와 임의 지연 분산은 이번 구현에 포함하지 않았습니다.

2xx는 수신 서버의 접수 성공으로 간주합니다. 수신 서버의 후속 업무까지 완료됐다는 의미는 아닙니다. 작업 FAILED는 자동 시도가 종료됐다는 뜻이며, 마지막 결과가 UNKNOWN이면 실제 수신 처리 여부를 확인해야 합니다.

## 중복 발송과 순서

수신 서버가 성공적으로 처리했지만 응답이 유실되거나 우리 DB의 결과 저장이 실패할 수 있습니다. 따라서 같은 알림이 다시 전송될 수 있습니다.

모든 시도에 같은 `Idempotency-Key: delivery_key`를 보냅니다. 수신 서버는 이 키를 업무 처리 결과와 함께 보존하고 중복 시도에 원래 성공 결과를 반환해야 합니다. 이 계약 없이 정확히 한 번만 처리되는 것을 보장하지 않습니다. 중복 키라는 이유로 409를 주면 현재 발송기는 최종 실패로 처리하므로 수신 계약을 맞춰야 합니다.

여러 작업자가 병렬로 발송하므로 서로 다른 알림의 도착 순서는 보장하지 않습니다. 주문 상태를 전달받는 시스템은 명령 ID·업무 조회 등을 활용해 오래된 접수 스냅샷을 최신 주문 상태로 오해하지 않아야 합니다.

## UUID 로그

거래에서 저장한 root_uuid와 parent_uuid를 이어받고 시도마다 새 uuid를 생성합니다. 이 UUID를 outbox_attempts에 저장하고 HTTP 호출과 결과 기록의 MDC에 사용합니다. 재시도마다 UUID가 달라지고 delivery_key는 유지됩니다.

전송 헤더는 Idempotency-Key, X-Root-UUID, X-Parent-UUID, X-Header-Token입니다. X-Header-Token은 현재 시도 UUID입니다. OUTBOX_STARTED와 OUTBOX_FINISHED로 같은 UUID의 흐름을 확인합니다. status_saved=false이면 소유권을 잃어 그 결과를 DB에 반영하지 못한 것입니다. 연결·저장 오류는 OUTBOX_RESULT_UNKNOWN으로 기록합니다. 토큰, 본문, 응답 본문과 예외 원문은 로그에 넣지 않습니다.

Kibana 수집기는 아직 연결 전입니다. 외부 시스템이 이 추적 헤더를 저장해야 시스템 간 조회도 이어집니다.

## 설정

| 환경 변수 | 기본값 / 의미 |
|---|---|
| OUTBOX_ENABLED | false. 발송 작업자 자동 실행 |
| OUTBOX_ORDER_RESULT_URL | ORDER_RESULT를 받을 고정 HTTPS 주소 |
| OUTBOX_BEARER_TOKEN | 선택. 수신 서버용 Bearer 토큰 |
| OUTBOX_WORKERS | 2. 서버당 동시 발송 작업자 수, 1~8 |

논리 목적지는 현재 ORDER_RESULT 하나만 지원합니다. URL을 고객 입력이나 Outbox 본문에서 읽지 않습니다. 리다이렉트를 따라가지 않고 연결 제한 3초, 응답 대기 제한 5초를 적용합니다. 응답 본문을 저장하거나 해석하지 않습니다. 수신 주소와 인증 방법은 배포 설정에서 확정해야 합니다.

기본값에서는 발송하지 않으며 실제 외부 수신처는 연결하지 않았습니다. 활성화하면 기존에 쌓인 PENDING 작업도 순차 확보하므로 먼저 수신 계약과 누적 작업을 확인하세요. 토큰은 환경 또는 비밀 저장소에서 주입하며 저장소에 커밋하지 않습니다.

종료 시 신규 반복을 멈추고 이미 확보한 작업을 최대 20초 기다립니다. 종료 확인 실패 시 소유권을 강제로 다른 작업자에게 넘기지 않고 만료 복구에 맡깁니다. 관리자 [실패 알림 재시도 화면](outbox-retry-guide.md)에서 사유와 감사 기록을 남겨 추가 1회를 예약할 수 있습니다. 예약 전에 수신 측과 결과를 대사해야 합니다.

## 검증 범위

격리 PostgreSQL과 로컬 HTTP 수신 서버로 정상 발송, 동일 키 재시도, 새 UUID, 지연 재시도, 최종 실패, 최대 시도 소진, 중단 복구, 늦은 작업자의 결과 거절, 동시 확보, 시간 초과, 리다이렉트 차단, 결과 저장 실패와 중복 발송을 확인합니다. 수신 시점에 PROCESSING이 이미 커밋됐는지도 확인합니다. 실제 운영 수신 서버·장기 부하·발송 적체 경보는 후속 검증입니다.

HTTP 구성 참고: [Spring RestClient](https://docs.spring.io/spring-framework/reference/integration/rest-clients.html), [JDK 요청 팩토리 제한 시간](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/http/client/JdkClientHttpRequestFactory.html).

검증 완료: 단위 43개 + DB·HTTP 통합 64개 = 총 107개, 실패·건너뜀 0개. 로컬 PostgreSQL 16.14와 GitHub Actions PostgreSQL 18.1에서 전체 빌드·테스트를 통과했습니다. 소스 커밋 `e6c3b05`. [CI 결과](https://github.com/kornpro/titan-exchange/actions/runs/38028036755).
