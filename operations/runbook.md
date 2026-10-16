# 운영과 복구 기준

## 배포와 시작

단일 활성 거래 엔진을 사용합니다. migration 적용 → 현재/향후 파티션 준비 → 소유권 확보 → 시장 규칙·활성 주문 읽기 → 예약 잔고 정합성 확인 → 주문장 복원 → 내부 접수 가능 상태(RUNNING) 전환 순서입니다. 자동 장애 전환은 아직 범위 밖입니다.

engine_state만 존재한다고 이중 실행이 차단되는 것은 아닙니다. 현재 EngineLease와 OrderTransactionService가 전용 DB 연결의 advisory lock, engine_state 행 잠금·owner/epoch/순번 검증을 구현합니다. HTTP health와 엔진 상태 연동은 아직 없으며 health 성공만으로 주문 가능 상태를 판단하면 안 됩니다.

기본값은 엔진 자동 시작 비활성입니다. TRADING_ENGINE_ENABLED=true, TRADING_QUEUE_CAPACITY(기본 1000), TITAN_TRADING_FEE_ACCOUNT_ID를 설정합니다. 수수료 계정·시장 규칙·파티션을 먼저 준비합니다. 전용 소유권 연결 1개 외에 거래와 조회용 DB 연결이 필요합니다. 장애 뒤 자동 재시작하지 않으며 원인 확인 후 프로세스를 재시작합니다. 시장 추가나 규칙 변경 후에도 재시작이 필요합니다.

정상 종료는 신규·대기 주문을 거절하고 진행 중인 DB 작업을 기다립니다. 20초 안에 끝나지 않으면 소유권을 강제 반환하지 않고 오류를 알립니다. 커밋 결과를 조회한 뒤 동일 요청 키로 재시도합니다. [세부 동작](../development/engine-guide.md).

## 장애

커밋 전 실패는 미확정입니다. 커밋 결과를 모르면 후속 거래를 멈추고 commands로 확인합니다. 커밋 후 주문장 반영 실패는 DB에서 재구성합니다. 응답 유실은 동일 키로 기존 결과를 반환합니다. 외부 호출 결과 미확정은 실패로 단정하지 않고 같은 delivery_key와 결과 대사를 사용합니다.

## 대용량

상태 테이블은 일반 테이블, 체결·원장·업무/감사 이력은 UTC 월별 파티션입니다. commands는 전 기간 중복 방지를 위해 일반 테이블로 유지합니다. 파티션 PK/FK는 날짜를 포함합니다. 큰 본문 분리, 부분/복합 인덱스, 커서 페이징, 통계 테이블을 함께 적용합니다.

읽기 복제는 조회 분산이며 저장·쓰기 크기 해결책이 아닙니다. 복제 지연 때문에 즉시 일관성이 필요한 조회는 주 DB에 남깁니다. 분석용 저장소·샤딩은 실제 병목 확인 후 검토합니다.

## 유지 관리

최소 다음 3개월 파티션을 미리 생성하고 누락 경보를 둡니다. 부모 ANALYZE, autovacuum, 장시간 트랜잭션, 인덱스/테이블 크기, 느린 SQL을 감시합니다. 보존 기간과 백업 검증 전에는 자동 삭제하지 않습니다. FK로 연결된 파티션과 Outbox를 고려한 보관 절차를 별도로 설계합니다.

## 관찰 지표

주문 처리량, p50/p95/p99, 큐 길이·대기, DB 저장 시간, 미체결 주문 메모리, 복구 시간, Outbox 적체, 재시도, 로그 전송 지연을 측정합니다. 로그에는 인증 비밀을 넣지 않습니다.

## 남은 운영 결정

DB 백업/PITR, RPO/RTO, 보존 기간, 실제 서버 사양, 로그 수집기/Elastic 버전, 배포 환경, 계정별 DB 최소 권한은 배포 전에 확정해야 합니다. 목표 수치를 임의로 확정하지 않습니다.

## 고객 API 활성화

CUSTOMER_API_ENABLED=true와 JWT_ISSUER, JWT_JWK_SET_URI, JWT_AUDIENCE를 설정합니다. issuer와 키 조회 주소는 HTTPS여야 하며 첫 구현은 RS256 서명 토큰을 사용합니다. 서명 키를 이 서비스에서 발급하거나 보관하지 않습니다. 고객의 issuer/subject와 연결된 CUSTOMER principal/account를 먼저 등록합니다. 주문 쓰기는 orders:write, 주문·체결 조회는 orders:read, 잔고 조회는 balances:read scope가 필요합니다. 토큰과 Authorization 헤더는 로그에 넣지 않습니다. 외부 서비스에는 HTTPS 역방향 프록시와 요청 제한 설정이 별도로 필요합니다.

TRADING_RESPONSE_WAIT_MILLIS의 기본값은 2000ms이고 최대 10000ms입니다. 202는 결과 대기 중이며 취소가 아닙니다. 결과 조회가 404여도 과거 작업의 실패를 증명하지 않습니다. 동일 키·본문으로 재시도합니다. 실제 인증 공급자 연결, 로그인 화면, 가입·계정 발급, 호출 빈도 제한과 엔진 readiness 연동은 아직 남아 있습니다.

## Outbox 활성화와 실패 확인

OUTBOX_ENABLED=true, OUTBOX_ORDER_RESULT_URL(HTTPS), 선택적 OUTBOX_BEARER_TOKEN, OUTBOX_WORKERS(기본 2)를 설정합니다. 활성화 전 누적 PENDING 작업과 수신 서버의 Idempotency-Key 계약을 확인합니다. UNKNOWN은 수신 실패의 증명이 아닙니다. 최종 FAILED 재처리 전에 delivery_key로 수신 결과를 대사합니다. 시도 기록과 lease 소유권을 임의로 지우지 않습니다. [발송·복구 상세](../development/outbox-guide.md).

## 백업 복원 실습

[백업·복원 검증](../development/backup-restore-guide.md)은 도구가 만든 합성 DB에만 실행합니다. 원본의 쓰기를 멈춘 뒤 논리 백업을 새 DB로 복원하고 전체 테이블·시퀀스 비교와 거래 재개를 확인합니다. 운영 DB에 직접 실행하는 복구 명령이 아닙니다. 운영에서는 백업 시점 이후의 거래·외부 발송·지갑 상태를 대조하고 역할·권한, RPO/RTO, WAL/PITR과 서비스 재개 절차를 별도로 확정해야 합니다.

## 운영 경보

[운영 경보 설정](../development/operational-alert-guide.md)에 따라 HTTPS 웹훅 수신기를 연결합니다. 기본값은 비활성이며 활성화 시 기존 실패도 감지합니다. 수신기는 Idempotency-Key로 중복 접수를 방지해야 합니다. 미전송 경보는 60초 이상 간격으로 재시도합니다. sent_at은 사람의 확인이나 문제 해결을 뜻하지 않습니다. DB·프로세스 중단은 외부 가용성 감시로 보완합니다.
