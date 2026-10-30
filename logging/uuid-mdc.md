# UUID와 MDC 거래 추적

## 식별자

| 필드 | 규칙 |
|---|---|
| root_uuid | 최초 요청 UUID, 모든 파생 작업에서 유지 |
| uuid | 현재 실행 구간 UUID |
| parent_uuid | 현재 작업을 발생시킨 실행 UUID |
| sequence | 같은 실행 UUID 안에서 원자적으로 증가하는 로그 순번 |
| transaction.id | 확정 업무 명령 ID |
| command.sequence | 엔진 명령 순서 |
| transaction.sequence | DB 업무 이력 순번. 로그 순번과 구분 |
| event.id | 개별 이벤트 ID, 재전송 중복 식별 |
| retry.attempt | 발송 시도 번호 |

requestId는 업무 중복 방지 키이며 실행 UUID와 다릅니다. 로그의 sequence와 DB의 transaction_sequence도 다릅니다.

```text
HTTP A (root=A)
└─ 주문 작업 B (root=A, parent=A)
   ├─ 알림 C (root=A, parent=B)
   └─ 외부 연동 D (root=A, parent=B)
      └─ 재시도 E (root=A, parent=D)
```

동기 메서드 호출은 UUID 유지, 큐 작업·비동기·병렬 분기·재시도는 새 UUID를 발급합니다. 같은 작업의 RestClient 동기 호출은 실행 UUID를 유지합니다. 부모 로그에는 자식 UUID를 기록합니다.

## 구현

interface 프로젝트의 Slf4jMDCFilterConfiguration과 Slf4jMDCFilter를 참고합니다. X-Header-Token은 현재 UUID에 대응합니다. 외부 입력의 형식·길이를 확인하고 신뢰되지 않은 추적값은 별도 상관 필드로 취급합니다. 사용자 ID는 인증 정보로 결정하며 외부 XUser 헤더를 권한 근거로 삼지 않습니다.

TraceContext로 정보를 전달하고 MdcScope로 설치·복원합니다. finally에서 이전 컨텍스트를 복원하여 재사용 스레드 간 혼선을 방지합니다. 인증 후 사용자 식별자를 보강하고 오류·비동기 디스패치도 연결합니다.

Outbox에는 재시작 후 필요한 root/parent를 저장합니다. 발송 시도에는 새 UUID를 영속화합니다. 자격증명, 비밀번호, OTP, 실제 세션 쿠키, 전체 민감 요청 본문은 로그에서 제외합니다.

## 검색

uuid로 검색하면 해당 실행을 sequence 순서로 조회합니다. root_uuid는 모든 분기를 찾고 parent_uuid는 직접 자식을 찾습니다. 병렬 실행 사이에 실제로 존재하지 않는 전역 선후관계를 만들지 않습니다. ID는 keyword, 순번은 long, 시각은 날짜 타입입니다.

주요 단계는 접수·큐 등록·검증·체결 계획·커밋 확인·주문장 반영·완료·외부 호출·재시도입니다. DB_COMMITTED는 실제 커밋 확인 후 기록합니다. 거래 단계 로그는 샘플링하지 않습니다.

JSON 로그는 Filebeat → Logstash → Elasticsearch 경로로 전달합니다. 애플리케이션 거래 코드가 Elasticsearch를 동기 호출하지 않습니다. 필수 확정 이벤트는 DB에서 재전송할 수 있지만 모든 진단 로그의 무손실을 보장하지 않습니다. 로컬 Elastic 서비스는 9.5.5이며 Logstash 디스크 큐를 사용합니다. 운영 보존 기간·복제·접근 통제는 별도입니다.

## 현재 구현 범위

2026-10-08: HTTP 필터, TraceContext, MdcScope, TracedTask, 로그 순번 필터, ECS JSON 출력을 구현했습니다. 비동기 래퍼는 작업마다 한 번만 실행합니다. 오류·ASYNC 디스패치는 요청에 저장한 컨텍스트를 재사용합니다. 별도 작업은 반드시 새 자식 컨텍스트로 실행해야 하며 라이브러리 내부 스레드에 자동 전파되지는 않습니다.

현재 외부 추적 헤더는 내부 UUID로 사용하지 않고 새 UUID를 발급합니다. RestClient 추적 헤더와 Outbox 시도별 새 UUID·루트/부모 연결을 구현했습니다. Elasticsearch 수집은 구현했으며 인증 후 사용자 필드 보강은 별도입니다. 내부 주문 트랜잭션의 root/parent/실행 UUID, command.sequence, transaction.id와 확정 결과 이벤트·Outbox 저장은 구현했습니다. 순번은 로그 활성화 확인 시에도 증가할 수 있어 연속 번호가 아닙니다. 수집 매핑은 sequence를 long으로 지정합니다.

## 거래 큐 구현

TradingEngine.submit은 제출 시 부모 MDC를 읽어 새 작업 UUID를 만들고 OrderTicket.uuid로 돌려줍니다. 부모의 ORDER_QUEUED에는 child_uuid를 기록합니다. 작업 스레드에서는 해당 자식 MDC로 실행·거절·결과 로그를 기록하고 종료 시 복원합니다. UUID 검색 후 sequence 오름차순으로 해당 작업의 로그를 확인합니다. 여러 자식 작업 전체의 시간순 정렬은 인과관계의 완전한 순서를 보장하지 않습니다.

ORDER_RESULT_AVAILABLE은 DB 반환과 필요한 메모리 반영이 끝난 위치입니다. ORDER_EXECUTION_FAILED는 후속 접수를 중지시키는 실패입니다. QUEUE_FULL과 ENGINE_NOT_READY는 ORDER_QUEUE_REJECTED로 남습니다. 티켓 대기 시간 초과는 이미 접수한 작업의 취소를 의미하지 않습니다. Filebeat·Logstash·Elasticsearch·Kibana 연결은 로컬에서 제공합니다. [Logstash 안내](../development/logstash-guide.md)를 참고하세요.
