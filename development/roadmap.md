# 개발 순서와 현재 위치

2026-10-30 새 개발 작업은 `codex/low-latency-ha`에서 진행합니다. **초저지연·고가용성의 현재 계획과 상태는 [새 안내](performance-ha/README.md)와 [진행표](performance-ha/progress.md)**를 따릅니다. 아래 v1 단계별 기록은 기존 기능의 이력으로 유지합니다.


시작 자금 기록 기능을 추가했습니다. [버튼 사용법](bitcoin-opening-guide.md), [쉬운 전체 설명](../learning/start-here.txt), 학습 텍스트 79번을 함께 갱신했습니다. 현재 지갑의 금액을 임의로 추정해 설정하지는 않습니다.


2026-10-29: 학습·로컬 실습용 v1 범위를 확정했습니다. **최신 완료 범위와 남은 과제는 [v1 기준 안내](v1-overview.md)**를 따릅니다. 아래는 개발·검증 이력이며 “다음”, “후속”은 기록 당시 계획도 포함합니다. 추가 기능이나 테스트를 자동으로 다음 과제로 정하지 않습니다.

읽기 쉽고 유지보수 가능한 Java 코드를 우선합니다. 먼저 거래의 정확성을 확보하고 운영 기능, 외부 연동, 장애·성능 검증으로 이어갑니다. 아래의 ‘기본 구현 완료’는 운영 출시 준비 완료를 뜻하지 않습니다.

| 순서 | 단계 | 현재 위치 |
|---|---|---|
| 1 | 기술 기준과 코드·문서 저장소 분리 | 기본 구성 완료 |
| 2 | 계정·자산·시장·주문·체결·잔고·원장 스키마 | 기본 구현 완료 |
| 3 | 지정가 주문·예약·매칭·체결·정산 | 기본 구현 완료 |
| 4 | 주문 순서·중복 방지·취소·재시작 복구 | 기본 구현 완료 |
| 5 | 고객 주문·체결·잔고 조회와 커서 검색 | 기본 구현 완료 |
| 6 | 비동기 알림·자동 재시도·중단 복구 | 기본 구현 완료 |
| 7 | 관리자 권한·취소·시장 제어·감사·알림 재시도 | 기본 구현 완료 |
| 8 | 개발 환경에서 실제 인증·알림과 전체 흐름 연결 | 로컬 통합 실습 구현 |
| 9 | Elasticsearch·Kibana 수집과 UUID 흐름 확인 | 로컬 구성·검증 추가 |
| 10 | 잔고·원장·체결 대사와 운영 상태 점검 | 주문·정산·잔고 대사, 수동 이력·정기 점검·불일치 목록·운영 요약·정체 감지·확인 및 조치 이력 구현, 경보 기본 구현, 실제 수신처 연결은 후속 |
| 11 | 입금·출금·승인·전송·확정 | V12 테이블 7개·원장 유형·주문+출금 예약 대사 구현, 모의 입금 관찰·확정 내부 명령 구현, 출금 신청·승인·거절·취소 내부 명령 구현, 고객 API·관리자 화면 연결, 모의 지갑 구현 및 실제 regtest 주소·입금·출금 서명 보관·전파·정산 연결 완료, 채굴 비용 원장·관리자 조회·비용 대사 완료, 운영 지갑·확정 후 체인 감시는 후속 |
| 12 | 동시성·강제 종료·DB 장애·대용량 성능 검증 | 주문·체결·감사·실패 알림 조회, JVM·DB 연결·커밋 응답·DB 서버 장애 복구, 동시 주문·취소 기본 정합성 검증 완료. 수동 대사 이력 조회도 100만 건 검증. 정기 점검 이력·불일치 목록도 100만 건 검증 완료. 짧은 엔진 지속 부하 검증 완료. 격리 DB 논리 백업·복원 검증 완료. HTTP 동시 거래 기본 검증 추가. 고정 유입률 최초 접수·큐 거절 기본 검증 추가. 재시도 회복·혼합 부하·2분/10분 관측 검증 완료. 실제 구성의 장시간 부하·운영 PITR은 후속 |
| 13 | 보안·백업·복구·관측·배포 운영 절차 | 상태 점검·종료·배포 복귀·스키마 호환성 리허설과 실행 안내 완료. 실제 환경 연결·운영 백업 복구·출시 판단은 후속 |

8단계의 시작점은 [로컬 통합 실습](local-integration-guide.md)입니다. 운영 인증 공급자·실제 파트너 서버는 별도로 연결해야 합니다. 9단계에서는 JSON 로그를 수집하여 실행 UUID 안의 sequence 순서와 root/parent 관계를 실제 검색 화면에서 검증합니다. 병렬 실행 사이에는 하나의 실제 시간 순서가 보장되지 않으므로 실행별 순서와 인과관계를 구분해서 보여야 합니다.

초저지연 최적화와 Rust 연동은 처리량·지연 목표를 정하고 측정한 후 결정합니다. 현재 구조를 복잡하게 만드는 최적화는 측정으로 필요성이 확인된 부분에만 적용합니다.

운영 기본 기능 이후 입출금 범위를 늘리기 전에 12단계의 [대용량 주문 조회 검증](query-performance-guide.md)을 먼저 진행합니다.

10단계의 첫 구현은 [주문 대사 안내](reconciliation-guide.md)입니다. [개발 초기 자금 원장과 계정별 잔고 대사](balance-reconciliation-guide.md)를 추가했습니다. 체결 기록 자체의 수수료 계산 검증, 실제 경보 수신처 연결과 고아 원장 점검은 후속입니다. [정기 점검과 불일치 목록](scheduled-balance-check-guide.md)을 추가했습니다.

체결 조회는 [페이지 선택과 상세 조회 분리](trade-query-performance-guide.md)로 이어갑니다.

운영 이력 중 [감사 기록·실패 알림 조회 검증](operations-query-performance-guide.md)을 진행했습니다.

주문 커밋 전후의 [실제 프로세스 강제 종료·재시작 검증](crash-recovery-guide.md)을 추가했습니다. [알림 수신 직후 중단과 재전달 검증](outbox-crash-recovery-guide.md)도 추가했습니다. [거래 정산 중 DB 연결 종료·복구 검증](database-disconnect-guide.md)도 추가했습니다. [커밋 성공 응답 유실 검증](commit-reply-loss-guide.md)도 추가했습니다. [격리 DB 서버 중단·재시작 검증](database-server-restart-guide.md)도 추가했습니다. [동시 주문·취소의 기본 정합성 검증](concurrent-trading-guide.md)도 추가했습니다. [큐 포화·응답 대기 초과·재요청의 실제 HTTP 검증](../learning/01-order-response-and-retry.md)도 추가했습니다. 학습 설명은 [별도 텍스트](../learning/exchange-backend-notes.txt)에 저장하며 확인 질문 없이 개발을 이어갑니다.

[수동 잔고 대사 이력 조회](reconciliation-query-performance-guide.md)는 100만 건에서 검증했고 UUID 컬럼 정렬로 불필요한 추가 정렬을 제거했습니다. [정기 점검 배치·불일치 목록](batch-query-performance-guide.md)도 각 100만 건에서 검증했습니다. [엔진 지속 부하](sustained-trading-guide.md) 기본 검증을 추가했습니다. [새 DB 백업·복원](backup-restore-guide.md)과 거래 재개도 검증했습니다. [운영 경보](operational-alert-guide.md)의 기본 구현을 추가했습니다. 입출금 흐름과 DB 상세 설계를 문서로 확정했습니다. 스키마·원장·예약 대사 호환성을 구현했습니다. 모의 입금 관찰·확정 반영을 구현했습니다. 출금 신청·승인·거절·취소와 예약 처리를 구현했습니다. 출금 조회·조작 API와 관리자 화면을 연결했습니다. [모의 지갑 전송·조회·정산·응답 유실 복구](withdrawal-transfer-guide.md)를 구현했습니다. [관리자 전송 시도·불명확 상태 조회](withdrawal-operations-guide.md)를 구현했습니다. [출금 정체·반복 불명확 점검과 경보](withdrawal-monitor-guide.md)를 구현했습니다. [모의 입금 수집·확인 작업자와 조회](deposit-collection-guide.md)를 연결했습니다. [입출금 한 건의 상태·원장 대사](transfer-reconciliation-guide.md)를 구현했습니다. [기간별 입출금 대사·결과 저장](transfer-batch-guide.md)을 구현했습니다. [일괄 점검 정체·불일치·실패 경보](transfer-batch-alert-guide.md)를 연결했습니다. [점검 결과 확인·조치 이력](transfer-result-notes-guide.md)을 구현했습니다. [입출금 점검·메모 조회 성능](transfer-history-performance-guide.md)을 각 테이블 100만 건에서 검증했습니다. [HTTP 동시 거래](http-trading-load-guide.md)의 인증·응답·최종 정합성 검증을 추가했습니다. [고정 유입률 HTTP 검증](fixed-rate-http-guide.md)으로 최초 접수·큐 거절·발생기 지연을 확인했습니다. [큐 포화 후 동일 요청 재시도·회복](http-retry-recovery-guide.md)을 검증했습니다. [신규 주문·재시도 혼합 부하](mixed-http-load-guide.md)에서 최초 접수와 추가 부하·발생기 미전송·최종 정합성을 검증했습니다. [지속 거래 관측 도구](soak-trading-guide.md)를 추가했습니다. 2분과 10분 관측에서 구간별 메모리·GC·큐 추세와 최종 금융 정합성을 확인했습니다. [운영 배포 준비 점검](production-readiness-guide.md)에서 설정·인증·실제 연결·백업 복구의 남은 항목을 정리하고 외부 주소 검사를 통일했습니다. [거래 readiness·liveness](trading-readiness-guide.md)를 구현했습니다. [엔진 종료 경계](trading-shutdown-guide.md)의 커밋 대기·신규 및 큐 요청 거절·소유권 반환·재접수를 검증했습니다. [별도 JVM 정상 종료와 HTTP 요청 마무리](process-shutdown-guide.md)를 검증했습니다. [HTTP 종료 대기 제한 초과 후 커밋·강제 종료 복구](shutdown-timeout-guide.md)를 검증했습니다. [엔진 20초 종료 대기 초과](engine-shutdown-timeout-guide.md)의 프로세스 종료·롤백·재시작 복구를 검증했습니다. [배포·롤백 안내](deployment-rollback-runbook.md), 실행 기록 양식과 읽기 전용 상태 SQL을 추가했습니다. [동일 스키마 배포·이전 버전 복귀 리허설](deployment-rehearsal-guide.md)을 추가했습니다. [스키마 변경 배포 기준](schema-compatibility-guide.md)과 Git migration 변경 분류 도구를 추가했습니다. [테스트 확장 스키마](expanded-schema-rehearsal-guide.md)에서 이전 앱 시작·거래·값 보존 검증을 추가했습니다. [제약 변경 부정 사례](incompatible-schema-guide.md)를 추가했습니다. [배포 전 검증 묶음](deployment-suite-guide.md)을 추가했습니다. [실제 환경 연결 계획](production-integration-plan.md)에 남은 작업과 완료 조건을 정리했습니다. [스테이징 설정 검사](staging-settings-guide.md)를 구현했습니다. [격리 DB·HTTPS 연결](staging-connection-guide.md)에서 실제 JAR·TLS·DB 중단 상태를 검증했습니다. JDBC의 잘못된 DB CA·호스트명 시작 거절 검증을 추가했습니다. 앱 실행·마이그레이션 DB 역할을 분리하고 기본 허용·거절을 검증했습니다. 분리 계정의 실제 거래·월별 파티션·재시작 재요청도 검증했습니다. DB 역할 분리와 TLS의 통합 실행도 검증했습니다. 같은 구성에서 JWT 고객 인증을 거친 HTTPS 주문·취소 검증도 추가했습니다. 실행 중 키 교체·JWKS 503 장애도 검증했습니다. [최초 키 조회 장애·응답 지연](jwks-cold-start-guide.md)을 검증했습니다. [기존 키 제거와 캐시 갱신](jwks-key-removal-guide.md)을 검증했습니다. [실제 305초 경과 후 캐시 만료·조회 장애·복구](jwks-cache-expiry-guide.md)를 검증했습니다. [공개키 조회 장애 로그와 UUID 순서](jwks-observability-guide.md)를 앱 JSON에서 검증했습니다. [Filebeat 수집·Kibana UUID 검색](jwks-kibana-guide.md)에서 14개 UUID·60개 로그를 확인했습니다. [공개키 실패 경보 감지·JVM별 중복 제한](jwks-alert-guide.md)을 구현했습니다. [활성 스케줄러→DB→HTTPS 시험 수신처 통합 검증](jwks-alert-integration-guide.md)을 추가했습니다. [수신처 503 뒤 실제 재전송](jwks-alert-retry-guide.md) 검증을 추가했습니다. [처리 후 응답 유실·멱등 재수신](jwks-alert-response-loss-guide.md) 검증을 추가했습니다. [별도 수신처 JVM의 디스크 기록·재시작 멱등성](jwks-alert-receiver-restart-guide.md) 검증을 추가했습니다. [같은 멱등 키의 다른 본문 거절·정상 재전송](jwks-alert-body-conflict-guide.md) 검증을 추가했습니다. [단일 수신처의 같은 키 동시 요청](jwks-alert-concurrency-guide.md) 검증을 추가했습니다. [DB 수신 기록·업무 변경의 원자성과 동시 연결](alert-inbox-transaction-guide.md)을 검증했습니다. [DB 기반 HTTPS 수신처의 커밋 후 응답 유실·재시작](alert-db-receiver-restart-guide.md) 검증을 추가했습니다. 다음은 수신처 DB 커밋 전 프로세스 종료·롤백·재전송 검증입니다. 장시간 부하, TLS·외부 인증 비용, 작은 큐의 대기 편차, 운영 PITR은 후속 범위입니다.

입출금은 [업무 흐름](../business/deposit-withdrawal-flow.md)과 [DB 상세 설계](../database/deposit-withdrawal-design.md)의 순서로 진행합니다. V12로 7개 테이블을 추가했습니다. [저장 기반 구현](transfer-foundation-guide.md)에서 이번 검증 범위를 확인합니다.

## 2026-10-28 — 기능 개발 우선 전환

경보 수신처의 추가 세부 장애 검증은 후순위로 전환했습니다. [고객 거래 화면](customer-trading-screen-guide.md)의 로그인·2초 시세 조회·지정가 주문·취소·잔고·커서 주문 내역을 구현했습니다. 고객 로그인 자동 갱신도 구현했습니다(요청 시 갱신·병렬 갱신 중복 방지·갱신 실패 구분). 고객 본인 체결 내역(최근 30일·커서 더 보기·본인 수수료 표시)도 구현했습니다. 공개 시세의 1초 공유 조회(128개 고정 슬롯·동시 조회 중복 방지·만료 후 오류 처리)를 구현했습니다. 고객 입출금 화면(본인 입금·출금 조회, 모의 출금 신청·취소, 결과 조회와 동일 요청 재전송)을 연결했습니다. 실제 지갑 연결과 입금 주소 발급은 후속입니다.

## Bitcoin regtest 연결

[실제 노드·입금 주소 발급](bitcoin-regtest-guide.md)을 구현했습니다. 기존 SIM과 분리한 RBTC / BITCOIN_REGTEST를 사용합니다. 다음은 regtest 입금 수집·확인·원장 반영이며 출금 서명·전파는 그 이후입니다. 앞으로 개발 완료 시 소스·문서를 각각 커밋하고 원격 저장소에 반영합니다.

## Regtest 입금 자동 반영

[입금 수집·확인·원장 반영](bitcoin-deposit-collection-guide.md)을 구현했습니다. 블록 위치 저장, 확인 대기 재조회, 네트워크별 중복 방지, 재구성 시 검토 상태 전환을 포함합니다. 다음은 출금 서명 트랜잭션 보관·동일 트랜잭션 재전파 설계와 구현입니다. 운영 자금 회수·자동 동결과 대용량 백필은 별도 남은 작업입니다.

[Bitcoin regtest 출금](bitcoin-withdrawal-guide.md): 저장된 서명본을 동일하게 전파하고 실제 노드에서 확정 후 기존 원장으로 정산합니다. 운영 자산 연결 완료는 아닙니다.

[채굴 비용 원장](bitcoin-mining-fee-guide.md)을 출금 확정 트랜잭션에 연결했습니다. 고객 수수료와 채굴 비용을 구분하고 관리자 조회·누락 대사까지 제공합니다.

[Bitcoin 지갑 잔고 수동 대사](bitcoin-wallet-check-guide.md)를 관리자 화면에 추가했습니다. 초기 자금은 증빙으로 설정하며 자동 보정하지 않습니다. 정기 이력·경보와 확정 후 체인 재구성 감시는 후속입니다.

[Bitcoin 지갑 정기 대사·결과 이력·경보](bitcoin-wallet-schedule-guide.md)를 구현했습니다. 초기 기준액은 자동 설정하지 않으며 장기 처리 지연·스케줄러 중단 감시와 이력 보존 정책은 후속입니다.
