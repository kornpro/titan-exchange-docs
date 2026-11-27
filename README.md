# Titan Exchange 문서

[2026-11-27 기능별 전체 점검](development/full-feature-audit.md)에서 실제 검사 범위·발견한 문제·보완 사항을 확인하세요.

코드를 읽는 분은 [전체 모듈 설명서](learning/modules/README.md)와 [한 파일 교육 텍스트](learning/module-guide.txt)를 보세요. 업무 예시 → 용어 → 처리 순서 → 클래스 역할 → 공통/업무별 처리 → 실패와 변경 위치를 같은 형식으로 제공합니다.

로그 수집은 **Filebeat → Logstash → Elasticsearch → Kibana**를 필수 경로로 사용합니다. [쉬운 Logstash 안내](development/logstash-guide.md)에서 디스크 큐와 검증 범위를 확인하세요.

개발 환경을 준비하려면 [IntelliJ 기준 설치·실행 전체 안내](development/environment/README.md)부터 시작하세요. [한 파일 교육 텍스트](learning/local-development-environment.txt)도 제공합니다.

새 교육자료: [거래소·Rust·고성능 엔진을 쉽게 배우는 8개 장](learning/handbook/README.md) · [전체 텍스트본](learning/handbook/handbook.txt).

**새 작업: 더 빨리 처리하고, 고장 나도 이어서 처리하기**

소스와 문서를 `codex/low-latency-ha` 브랜치로 분리했습니다. [쉬운 첫 안내와 전체 계획](development/performance-ha/README.md), [주문 흐름 그림](development/performance-ha/architecture.md), [초보자 교육 텍스트](learning/low-latency-ha.txt), [현재 진행표](development/performance-ha/progress.md)를 순서대로 읽으세요. 현재 구간별 시간 측정과 선택형 Redis 공개 시세 캐시를 구현했습니다. Kafka 확정 결과 전달·수신 보관과 Redis 시세 갱신도 추가했습니다. 선택형 Disruptor·기록 재생·로컬 HA 통합·Rust 비교·파트너 API와 모의 T+0 정산까지 구현했습니다. 각 단계의 검증 범위는 진행표를 기준으로 확인합니다. 기능 개발마다 이 자료들을 함께 갱신합니다. [공고 요구사항 대응표](development/performance-ha/requirements-map.md)에 대규모 시스템 설계를 포함한 기술·업무 주제를 개발·비교 실습·교육으로 배치했습니다.


사람이 읽고 유지보수할 수 있는 Java 현물 거래 시스템의 업무·요구사항·설계를 정리한 문서 저장소입니다. 대화 원문을 복사하지 않고 마지막으로 합의한 결정을 기준으로 정리했습니다.

## 처음이라면 여기부터

[아주 쉬운 전체 설명](learning/start-here.txt)을 먼저 읽으세요. **지갑은 돈 상자, 원장은 돈 기록장**이라는 예시에서 시작해 입금·주문·출금·점검을 차례로 설명합니다. 용어를 몰라도 먼저 읽을 수 있는 별도 텍스트입니다.

시작 자금 버튼 사용법은 [처음 넣어 둔 돈 기록하기](development/bitcoin-opening-guide.md)에 화면 순서대로 정리했습니다. 상세 기술 문서는 아래에서 이어 읽습니다.

## 현재 상태

2026-10-29 기준으로 **학습·로컬 실습용 v1 범위를 확정**합니다. [v1 기준 안내](development/v1-overview.md)에 완료 기능, 기술 구성, 실행 순서, 검증 범위와 남은 과제를 모았습니다.

거래·고객/관리자 화면·대사·알림·UUID 로그와 실제 Bitcoin Core **regtest** 주소 발급, 입금 수집, 출금 서명 보관·전파·확정 정산, 채굴 비용과 정기 지갑 점검을 구현했습니다. 운영 자산 연결 완료를 뜻하지 않습니다. 시작 자금을 근거와 함께 관리자 화면에 기록하는 기능도 추가했습니다. 아직 근거를 입력하지 않은 지갑은 BASELINE_REQUIRED로 남으며 임의로 금액을 맞추지 않습니다.

## 거래소를 처음 배우는 개발자를 위한 학습

[학습 순서](learning/README.md)에서 시작합니다. [첫 수업: 주문 응답과 재시도](learning/01-order-response-and-retry.md)는 주문·체결·예약 잔고와 HTTP 응답을 쉬운 예제로 연결합니다. 구현 완료와 학습 이해 확인은 별도로 기록합니다.

## 읽는 순서

1. [거래소 업무 입문](business/exchange-process.md)
2. [용어 사전](business/glossary.md)
3. [개발 범위와 거래 규칙](requirements/scope.md)
4. [기술 스펙](architecture/technical-spec.md)
5. [서비스 흐름과 DB](architecture/service-flow.md)
6. [DB 설계](database/overview.md), [컬럼 사전](database/columns.md), [관계도](database/erd.md)
7. [고객 API](api/customer-api.md), [관리자 API](api/admin-api.md)
8. [UUID와 MDC 로그](logging/uuid-mdc.md)
9. [어드민 기능과 권한](admin/spec.md)
10. [개발 시작 안내](development/getting-started.md), [체결 계산 읽기](development/matching-guide.md), [잔고·원장 저장 읽기](development/settlement-guide.md), [거래 큐·주문장·복구 읽기](development/engine-guide.md), [인증·취소·API 읽기](development/order-api-guide.md), [목록·페이징 읽기](development/history-guide.md), [잔고 조회 읽기](development/balance-guide.md), [Outbox 발송 읽기](development/outbox-guide.md), [관리자 로그인·권한·조회 읽기](development/admin-guide.md), [관리자 취소·감사 읽기](development/admin-cancel-guide.md), [시장 중지·재개 읽기](development/market-control-guide.md), [코드와 MyBatis 검색 규칙](development/conventions.md)
11. [운영과 복구](operations/runbook.md)
12. [결정 이력과 미확정 사항](decisions/decision-log.md)

## 소스와 문서의 경계

소스 저장소는 [titan-exchange](https://github.com/kornpro/titan-exchange)입니다. 실행 SQL, 테스트, Java, Mapper XML과 실행 설정은 소스 저장소가 기준입니다. 이 저장소는 설명과 설계를 관리하며 실행 SQL을 중복 복사하지 않습니다. DB 설명과 컬럼 사전은 소스 migration이 바뀔 때 같은 변경 작업에서 갱신합니다.

소스와 문서 저장소는 모두 비공개로 운영합니다. 구현·검증 완료 여부는 이 문서의 현재 상태를 기준으로 확인합니다.

아래 기능별 추가 기록은 당시 구현 이력입니다. “후속”, “아직”은 기록 당시 상태이며 최신 완료 여부는 [v1 기준 안내](development/v1-overview.md)를 따릅니다.

과거 개발 순서와 검증 이력은 [개발 로드맵](development/roadmap.md)을 참고하세요.

처음 실행하거나 관리자 화면이 열리지 않으면 [친절한 실행·로그인·문제 해결 안내](development/local-integration-guide.md)의 1~6번을 따라 확인하세요. 관리자 포트 18443은 HTTPS 전용입니다.

- [주문 대사: 체결·예약 잔고·원장 비교](development/reconciliation-guide.md)

- [개시 원장과 계정·자산별 전체 잔고 대사](development/balance-reconciliation-guide.md)

[정기 점검과 불일치 목록 안내](development/scheduled-balance-check-guide.md): 자동 실행, 재시작 복구, 오류 처리, 대용량 커서 조회와 Kibana 추적.

[강제 종료·재시작 복구 검증](development/crash-recovery-guide.md): 주문 커밋 전후에 별도 JVM을 실제 종료하고 새 JVM에서 중복 없이 복구·체결되는지 확인합니다.

[알림 중단·재전달 검증](development/outbox-crash-recovery-guide.md): 상대가 저장한 직후 발송 JVM을 종료하고, 새 JVM에서 같은 키로 재전달해 업무가 한 번만 처리되는지 확인합니다.

[DB 연결 중단·복구 검증](development/database-disconnect-guide.md): 부분 체결 정산 후 커밋 직전에 거래 연결을 종료하여 롤백·추가 주문 차단·복구·중복 방지를 확인합니다.

[커밋 응답 유실 검증](development/commit-reply-loss-guide.md): DB가 보낸 성공 응답을 실제 차단하고 새 JVM에서 같은 요청의 중복 방지와 잔여 주문 체결을 확인합니다.

[DB 서버 중단·재시작 검증](development/database-server-restart-guide.md): 새 임시 PostgreSQL을 정산 중 SIGKILL로 종료하고 같은 저장소로 재시작하여 확정 주문 보존·미확정 정산 롤백·재요청을 확인합니다.

[동시 주문·취소 검증](development/concurrent-trading-guide.md): 잔고 초과, 중복 재요청, 고객별 가격·접수 순서, 취소와 체결 경합을 확인합니다.

학습 설명은 [거래소 백엔드 학습 텍스트](learning/exchange-backend-notes.txt)에 별도로 누적합니다. 이해도 질문 없이 개발을 이어갑니다.

[입출금 업무 흐름](business/deposit-withdrawal-flow.md)과 [입출금 DB 상세 설계](database/deposit-withdrawal-design.md)를 정리했습니다. [저장 기반과 예약 대사](development/transfer-foundation-guide.md)를 구현했습니다. 입출금 API·모의 지갑은 후속입니다.

[모의 입금 관찰·확정 반영](development/deposit-guide.md)을 내부 거래 큐 명령으로 구현했습니다. 실제 네트워크·자동 수집기·고객 HTTP API는 아직 연결하지 않았습니다.

[모의 출금 신청·승인·거절·취소](development/withdrawal-request-guide.md)를 내부 명령으로 구현했습니다. 고객 API·승인 화면·외부 전송은 아직 연결하지 않았습니다.

[출금 고객 API·관리자 화면](development/withdrawal-web-guide.md)을 연결했습니다. 외부 전송은 후속이며, 실행 중인 앱의 재시작과 기존 인증 서버 scope 갱신은 별도입니다.

[모의 출금 전송과 복구](development/withdrawal-transfer-guide.md): 승인 이후 전송·조회·확정·정산과 응답 유실 복구를 구현했습니다. 기본 비활성, 실제 지갑 연결 없음.

[출금 운영 화면](development/withdrawal-operations-guide.md): 전송 시도·UNKNOWN·소유권 만료·추적 UUID와 50건 단위 이력 조회를 추가했습니다.

[출금 점검과 경보](development/withdrawal-monitor-guide.md): 미종결 정체·소유권 만료 후 복구 지연·반복 UNKNOWN을 공통 SQL로 점검합니다. 외부 경보는 기본 비활성입니다.

[모의 입금 수집과 조회](development/deposit-collection-guide.md): 관찰값 버전·확인 횟수에 따른 수집/반영, 고객 본인 조회와 관리자 보류 입금 조회를 연결했습니다. 기본 비활성인 DB 모의 원천입니다.

[입출금 상태·원장 대사](development/transfer-reconciliation-guide.md): 한 건의 원장 누락·중복·수취 계정·금액과 출금 예약을 읽기 전용으로 비교합니다.

[기간별 입출금 일괄 점검](development/transfer-batch-guide.md): 관리자 요청을 저장하고 한 건씩 처리·재개하며 당시 비교 결과를 보존합니다. 작업자는 기본 비활성입니다.

[입출금 점검 경보](development/transfer-batch-alert-guide.md): 마지막 결과 저장 시각으로 정체를 판단하고 불일치·검사 실패를 회차별로 한 번씩 알립니다.

[입출금 점검 확인·조치 이력](development/transfer-result-notes-guide.md): 원래 검사 결과를 보존하고 운영자가 확인한 내용과 수행한 조치를 따로 기록합니다.

[입출금 점검·메모 조회 성능](development/transfer-history-performance-guide.md): 각 테이블 100만 건에서 커서 페이지의 결과와 실행 계획을 대조합니다.

[HTTP 동시 거래 검증](development/http-trading-load-guide.md): 8개 클라이언트의 주문·취소·중복 요청, HTTP 응답과 최종 결과 지연, 종료 후 잔고·원장 정합성을 함께 확인합니다.

[고정 유입률 HTTP 주문](development/fixed-rate-http-guide.md): 초당 50·300건의 예정 시간표, 발생기 지연·미전송, 큐 포화와 최종 잔고·원장을 검증합니다.

[큐 포화 후 HTTP 재시도·회복](development/http-retry-recovery-guide.md): 최초 요청·재시도·결과 조회·완료 후 재전송을 분리 집계하고 32건의 정확한 체결과 잔고를 확인합니다.

[신규 주문·재시도 혼합 검증](development/mixed-http-load-guide.md): 최대 32개 진행 주문, 발생기 미전송, 추가 HTTP 부하와 최종 체결을 함께 확인합니다.

[지속 거래 JVM·큐 관측](development/soak-trading-guide.md): 힙·GC·큐·엔진 상태를 CSV로 남기고 종료 후 금융 정합성을 확인합니다. 기본 2분 관측이며 장시간 안정성 보증은 아닙니다.

[10분 지속 거래 비교](development/soak-trading-guide.md): 600개 표본의 구간별 힙·GC·큐와 10,592건 체결의 최종 정합성을 기록했습니다. 누수 부재나 운영 용량을 보증하는 결과는 아닙니다.

[운영 배포 준비 점검](development/production-readiness-guide.md): 구현·검증 완료 범위와 실제 환경에서 남은 항목, 설정 역할과 배포 전 검증 순서를 정리합니다.

[거래 readiness·liveness](development/trading-readiness-guide.md): 거래 접수 준비와 프로세스 생존을 분리하고 엔진 중단·요청 수락 중지·DB health 실패 시 응답을 검증합니다.

[거래 엔진 종료 검증](development/trading-shutdown-guide.md): 커밋 중 종료·대기 요청 거절·소유권 유지·재접수 정합성을 확인합니다.

[실제 프로세스 정상 종료 검증](development/process-shutdown-guide.md): 별도 JVM에 SIGTERM을 보내 기존 HTTP 주문의 완료와 재시작 중복 방지를 확인합니다.

[HTTP 종료 대기 제한 초과](development/shutdown-timeout-guide.md): 커밋 완료·강제 종료 후 롤백을 비교하고 재시작 재요청의 정합성을 확인합니다.

[엔진 20초 종료 대기 초과](development/engine-shutdown-timeout-guide.md): 커밋 전 대기를 유지한 채 SIGTERM 후 프로세스 종료와 재시작 정합성을 확인합니다.

[배포·롤백 실행 안내](development/deployment-rollback-runbook.md)와 [실행 기록 양식](development/deployment-record-template.txt): 접수 차단·종료·시작·재검증·프로그램 복귀와 DB 복원의 차이를 정리합니다.

[격리 배포·이전 버전 복귀 리허설](development/deployment-rehearsal-guide.md): 실제 두 커밋의 JAR·동일 DB로 새 버전 거래 보존과 이전 버전의 추가 체결을 검증합니다.

[스키마 변경 배포 기준](development/schema-compatibility-guide.md): migration 이력 비교와 실제 이전·새 앱 호환성 검증을 구분하고 확장·전환·정리 절차를 설명합니다.

[테스트 확장 스키마 리허설](development/expanded-schema-rehearsal-guide.md): 운영 migration을 바꾸지 않고 테스트 V21 컬럼 추가 후 이전 앱의 시작·읽기·쓰기와 거래 정합성을 확인합니다.

[스키마 호환성 부정 사례](development/incompatible-schema-guide.md): 시작 성공과 주문 쓰기 호환성을 구분하며 정확한 제약 위반과 금융 데이터 롤백을 검사합니다.

[배포 전 스키마 검증 묶음](development/deployment-suite-guide.md): 동일 스키마·nullable 확장·비호환 제약을 순차 실행하고 실패·미실행·사례별 호환성을 구분합니다.

[스테이징 설정 검사](development/staging-settings-guide.md)에서 필수값·기능 조합·비밀값 비노출과 검사 한계를 확인합니다.

[앱 실행·마이그레이션 DB 역할 분리](development/database-role-guide.md): 제공 SQL, 실행 순서, 격리 검증과 한계.

[최초 JWKS 조회 장애·지연](development/jwks-cold-start-guide.md): 공개키 연결·응답 대기를 각각 3초로 제한하고, 빈 캐시에서 503·응답 보류·복구 및 거래 데이터 보존을 검증합니다.

[공개키 제거와 캐시](development/jwks-key-removal-guide.md): 서버에서 키를 제거한 직후의 캐시 인증과 재조회 이후 기존 토큰 거절·거래 데이터 보존을 검증합니다.

[공개키 캐시의 시간 만료 검증](development/jwks-cache-expiry-guide.md): `python3 dev/staging/role_rehearsal.py --jwks-cache-expiry`로 실제 305초 대기 후 조회 장애·동일 토큰 복구·금융 데이터 보존을 확인합니다.

[공개키 조회 장애 로그](development/jwks-observability-guide.md): HTTP 오류·통신 오류를 구분하고 같은 요청 UUID 안에서 조회 실패와 401 응답의 순서를 검증합니다.

[공개키 로그의 Filebeat 수집·Kibana 검증](development/jwks-kibana-guide.md): `python3 dev/observability/verify_jwks.py dev/runtime/staging/roles-검증ID`로 완료된 검증 로그를 수집하고 UUID·숫자 순서·최종 응답을 대조합니다.

[공개키 조회 실패 경보](development/jwks-alert-guide.md): 60초 내 실패 3회 감지, JVM별 5분 생성 제한, 별도 스케줄러의 기존 경보 큐 저장·재시도와 한계를 설명합니다.

[공개키 장애 경보의 HTTPS 통합 검증](development/jwks-alert-integration-guide.md): 실제 스케줄러의 DB 저장·시험 수신·추가 실패 억제·인증 복구를 확인합니다.

[경보 수신 실패 후 실제 재전송](development/jwks-alert-retry-guide.md): `python3 dev/staging/role_rehearsal.py --jwks-alert-retry`로 첫 503 뒤 같은 본문·멱등 키와 새 실행 UUID를 확인합니다.

[경보 처리 후 응답 유실](development/jwks-alert-response-loss-guide.md): `python3 dev/staging/role_rehearsal.py --jwks-alert-response-loss`로 결과 불명·동일 ID 재전송·시험 수신처의 단일 처리 기록을 검증합니다.

[수신처 재시작 후 멱등성](development/jwks-alert-receiver-restart-guide.md): `python3 dev/staging/role_rehearsal.py --jwks-alert-receiver-restart`로 디스크 기록 직후 별도 JVM 종료·재시작·동일 경보 재수신을 검증합니다.

[같은 멱등 키의 본문 충돌](development/jwks-alert-body-conflict-guide.md): 수신처 재시작 검증에서 다른 본문은 409로 거절하고 원래 본문은 204로 재수신하며 기존 처리 기록을 보존하는지 확인합니다.

[같은 멱등 키의 동시 요청](development/jwks-alert-concurrency-guide.md): 네 HTTP 요청을 함께 진행해 같은 본문 재수신과 다른 본문 충돌에서 키별 최초 저장이 한 번인지 확인합니다.

[DB 수신 기록과 업무 변경의 원자성](development/alert-inbox-transaction-guide.md): 유일 제약과 트랜잭션으로 동시 연결·중간 실패·롤백 후 재처리를 검증합니다.

[DB 커밋 뒤 수신처 종료·재전송](development/alert-db-receiver-restart-guide.md): `--jwks-alert-db-receiver`로 실제 HTTPS·별도 JVM·DB 멱등 처리를 연결해 검증합니다.

[고객 거래 화면](development/customer-trading-screen-guide.md): `/trade`에서 고객 로그인·호가/체결 자동 갱신·지정가 주문·취소·잔고·주문 내역을 사용합니다.

후속 구현: [실제 regtest 출금 서명 보관·전파·정산](development/bitcoin-withdrawal-guide.md)을 연결했습니다. 기존의 출금 미구현 설명은 이전 단계의 범위입니다.

[Bitcoin 채굴 비용 원장](development/bitcoin-mining-fee-guide.md): 고객 수수료와 실제 비용을 분리하고 정산과 함께 기록하며 관리자 화면과 대사로 확인합니다.

[Bitcoin 지갑 잔고 대사](development/bitcoin-wallet-check-guide.md): 실제 지갑 총액과 초기 자금·청산 원장을 비교하고 미확정 처리 시차와 기준액 부재를 구분합니다.

[Bitcoin 지갑 정기 대사·이력·경보](development/bitcoin-wallet-schedule-guide.md): 정기 관측 결과 저장, 문제 상태별 중복 경보 방지, 관리자 커서 조회와 실행 UUID 추적을 설명합니다.

- [공통 모듈 독립 사용: 10가지 정리 기준](development/performance-ha/reusable-modules.md) — 필요한 도구만 가져오는 방법과 실패/종료 규칙.
- [공통 모듈 교육 텍스트](learning/reusable-modules.txt)
