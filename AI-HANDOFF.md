# Titan Exchange — 새 계정·새 PC 인수인계

갱신일: 2026-12-06. 이 파일은 과거 대화 없이 프로젝트를 이해하는 출발점입니다.
이 파일만으로 코드를 전부 검토했다고 판단하지 마세요. 아래 상태는 기록 시점의 요약이며, 실제 저장소와 최신 진행표를 다시 확인해야 합니다.
개인정보·인증 토큰·비밀번호·지갑 개인키는 포함하지 않습니다.

## 1. 프로젝트를 한 문장으로

사람이 쉽게 읽고 유지보수할 수 있는 Java 현물 거래소와, 그것과 별도로 실행하는 Rust 분산 분석 앱을 개발합니다. 거래의 정확성을 먼저 지키고 성능과 복구를 측정하며 개선합니다.

거래소는 주문을 받아 잔고를 예약하고, 서로 맞는 주문을 체결한 뒤 잔고와 원장을 함께 갱신합니다. 분석 앱은 이미 만들어진 데이터를 읽어서 합계를 계산합니다. 분석이 금융 잔고를 수정하는 구조가 아닙니다.

## 2. 저장소와 작업 위치

| 구분 | 주소·경로 |
|---|---|
| 소스 비공개 저장소 | https://github.com/kornpro/titan-exchange |
| 문서 비공개 저장소 | https://github.com/kornpro/titan-exchange-docs |
| 두 저장소의 작업 브랜치 | codex/low-latency-ha |
| 문서의 권장 로컬 위치 | 소스 루트/titan-exchange-docs |
| 작업 원칙 | 소스 루트 AGENTS.md |
| 최신 진행 기록 | 문서 development/performance-ha/progress.md |

두 저장소는 별도 Git 저장소입니다. 소스 커밋만으로 문서가 원격에 반영되지 않습니다.
이전 PC의 절대 경로는 새 PC에서 사용할 필요가 없습니다. 현재 폴더에서 상대 경로를 따라갑니다.
최근 기능 기준 커밋은 소스 c650535, 문서 c5b203e입니다. 이는 Rust 분석 2차 구현의 참고점이며 최신 HEAD를 강제로 이 커밋에 맞추라는 뜻이 아닙니다.

## 3. 반드시 지킬 개발 방식

- 코드는 짧게 압축하기보다 입력 확인 → 업무 처리 → 저장 → 응답 흐름이 보이게 작성합니다.
- 공통 JSON·HTTP·Redis·Kafka·로그·비동기 처리와 거래소 업무 규칙을 분리합니다. 다른 프로젝트에서 필요한 모듈만 쓸 수 있게 합니다.
- 소스와 교육자료를 같이 변경합니다. 업무 예시 → 용어 → 동작 → 코드 위치 → 실패 처리 → 검증 순서로 설명합니다.
- 사용자의 최신 요청을 먼저 확인합니다. 학습 확인 질문으로 개발을 멈추지 않고 교육자료를 별도 텍스트로 남깁니다.
- 구현, 로컬 검증, 운영 검증을 구분합니다. regtest나 모의 은행 연결을 실제 운영 자산 연동으로 표현하지 않습니다.
- 두 저장소 모두 codex/low-latency-ha에서 작업합니다. 별도 지시 없이 main에 합치거나 강제 푸시하지 않습니다.
- 변경 범위에 필요한 검증 후 소스·문서를 각각 커밋하고 푸시하는 것이 사용자의 지속 요청입니다. 실행 환경의 권한 정책은 따릅니다.
- 비밀값·실행 데이터는 커밋하지 않습니다. 다른 사람의 수정이나 미커밋 변경을 덮어쓰지 않습니다.
- DB 물리 외래 키를 다시 도입하지 않습니다. 참조 무결성을 보완하는 코드·권한·점검 설계를 먼저 읽습니다. 기본 키와 외래 키는 다릅니다.
- Kafka Streams를 Rust 앱으로 교체하지 않습니다. Rust 분석은 추가된 별도 애플리케이션입니다.

## 4. 전체 구조 지도

| 위치·기술 | 하는 일 | 먼저 읽을 자료 |
|---|---|---|
| src/main/java, src/main/resources | Java/Spring Boot 거래소, MyBatis SQL, Thymeleaf 화면 | 문서 learning/modules/README.md |
| modules/foundation-* | 재사용 기술 공통 모듈 | 각 모듈 README.md |
| modules/event-*, titan-analytics, analytics-clickhouse | 분석 사건 수집·Kafka·Streams·ClickHouse 처리 | 문서 모듈 안내 및 dev/analytics/README.md |
| PostgreSQL, DB 마이그레이션 | 주문·체결·잔고·원장, 대량 이력 관리 | 문서 development/performance-ha/large-data.md |
| Redis, Kafka, Disruptor, Journal/Snapshot | 시세 공유, 확정 사건 전달, 선택형 처리·복구 구성 | 문서 development/performance-ha/architecture.md |
| dev/observability | JSON 로그 → Filebeat → Logstash → Elasticsearch → Kibana | 해당 README.md |
| dev/bitcoin_regtest.py, native, dev/ha | Bitcoin 로컬 노드·지갑, Rust 비교, HA 별도 실습 | dev/START-HERE.md 및 해당 실습 안내 |
| applications/rust-analytics | 별도 Rust HTTP API + Ballista scheduler + executor 2개 | 해당 README.md |
| dev/setup.sh, dev/env.sh | 도구 준비와 통합 실행·종료·점검 | dev/START-HERE.md |

버전은 기억으로 올리지 말고 build.gradle, Gradle Wrapper, Cargo.toml/Cargo.lock, Compose를 확인합니다. 현재 Java 기준은 25, Spring Boot 4.1.1, MyBatis 4.1.0입니다. Rust 앱은 Rust 1.94.1, Ballista 54.0.0, DataFusion 54.2.0을 기준으로 빌드됐습니다.

로그는 UUID로 흐름을 찾고 실행별 sequence로 정렬합니다. 비동기·재실행에는 별도 UUID와 부모 관계를 씁니다. 여러 병렬 실행의 순번을 하나의 전역 실행 순서로 해석하지 않습니다.

## 5. 현재 상태와 최근 작업

거래소에는 주문·체결·잔고·원장, 고객·관리자 화면, 입출금 regtest, 로그 수집, 분석 수집과 조회, DB 대량 이력 및 복구 실습 기반이 있습니다. 모든 기능이 운영 준비 완료라는 뜻은 아닙니다. 기능별 실제 검증은 진행표 및 development/full-feature-audit.md를 확인합니다.

최근 완료 작업은 독립 Rust 분석의 대량 입력과 영구 작업·결과 저장입니다.

1. CSV/Parquet의 닫힌 입력을 작업별 사본으로 보관하고 SHA-256을 기록합니다.
2. 사본 확정 후 SQLite에 QUEUED 작업을 저장합니다. 같은 request_id는 같은 접수를 식별합니다.
3. 작업자가 RUNNING으로 바꾸고 Ballista에서 검증·분산 집계를 수행합니다.
4. SUCCEEDED와 결과 JSON을 같은 DB 변경으로 저장합니다.
5. 재시작해도 대기와 완료 결과가 남습니다. 실행 중이던 작업은 INTERRUPTED로 표시하고 같은 사본으로 명시적 재실행합니다.

6개 crate: compute-ballista(계산 공통), dataset-snapshot(사본 공통), job-store(저장 공통), market-analysis(업무 집계), analytics-api(HTTP·작업자), cluster-runtime(클러스터 시작).

실제 확인 기록: 같은 Mac의 executor 2개에서 1,000만 합성 거래·100개 Parquet 파일을 집계했습니다. 압축 입력은 81,574,094bytes이고 각 시장 500만 건의 정확한 금액 합계를 확인했습니다. API 강제 종료·재시작·재실행과 결과 보존도 확인했습니다. 이것은 TB급 처리나 운영 HA 검증이 아닙니다.

Rust 후속 후보: 운영 인증, 외부 백업·복원, 사본 보존기간·고아 파일 정리, S3 입력, 취소, 자동 재시도, API HA. 아직 다음 우선순위가 확정된 것은 아닙니다. 사용자의 새 요청에 따라 범위를 정합니다.

## 6. 새 PC 준비와 데이터 이전은 서로 다릅니다

Git은 코드·문서를 옮깁니다. Docker 볼륨, DB 내용, 분석 결과, 지갑, 로컬 비밀번호는 Git clone으로 옮겨지지 않습니다.
새 실습 환경만 필요하면 설치 안내에 따라 새 데이터를 준비합니다. 기존 데이터가 필요하면 기존 PC를 지우기 전에 별도 백업·복원 범위를 정하고 복원 결과를 확인해야 합니다. 이 문서 작성은 데이터 백업을 수행한 것이 아닙니다.

비공개 저장소에 접근 가능한 GitHub 인증을 새 PC에 준비한 뒤:

```sh
git clone --branch codex/low-latency-ha https://github.com/kornpro/titan-exchange.git
cd titan-exchange
git clone --branch codex/low-latency-ha https://github.com/kornpro/titan-exchange-docs.git titan-exchange-docs
```

먼저 dev/START-HERE.md를 읽고 macOS에서 설치 계획을 확인합니다.

```sh
bash dev/setup.sh --plan
```

실제 설치 명령과 base/full 선택은 해당 안내를 따릅니다. 전체 구성은 Docker에 14GiB 이상이 필요하고 16GB 배정을 권장합니다. Rust 추가 구성까지 동시에 실행하면 더 많은 여유가 필요합니다. 새 PC의 OS·CPU·메모리를 확인하기 전에 모두 기동하지 마세요. 빈 새 PC 전체 설치와 Windows 자동 설치를 검증 완료로 취급하지 않습니다.

통합 환경이 준비되면 소스 루트에서:

```sh
./dev/env.sh up --profile full
./dev/env.sh status --profile full
./dev/env.sh verify --profile full
./dev/env.sh stop --profile full
```

기본 고객 화면 https://localhost:18443/trade, 관리자 https://localhost:18443/admin, Kibana http://localhost:15601 입니다. 해당 서비스가 실행돼 있어야 열립니다. 계정은 dev/accounts.py 안내로 확인하며 비밀번호를 이 파일에 기록하지 않습니다.

Rust 앱은 별도로 applications/rust-analytics/README.md를 읽고 해당 폴더에서 ./dev.sh setup, ./dev.sh up, ./dev.sh verify-jobs, ./dev.sh stop을 사용합니다. API는 http://127.0.0.1:18080입니다. Bitcoin·HA·Rust 커널 비교도 일반 full 실행과 별도입니다.

## 7. 새 AI가 읽을 순서

1. 소스 AGENTS.md와 이 문서: 작업 원칙과 큰 구조.
2. 문서 development/performance-ha/progress.md: 최신 항목과 과거 기록 구분.
3. 같은 폴더 plan.md, architecture.md, requirements-map.md, scale-design.md: 범위와 구조.
4. 문서 learning/modules/README.md, coverage.json: 담당 모듈과 소스 위치.
5. 이번 작업에 해당하는 모듈의 README·교육자료·코드·테스트.
6. 실행할 필요가 있을 때 환경 안내를 읽고 현재 프로세스와 데이터 보존 조건 확인.

모든 문서를 무조건 한꺼번에 읽기보다 먼저 전체 지도를 읽고 요청한 기능의 코드로 좁힙니다. 과거 기록과 최신 상태가 다르면 날짜와 실제 코드·검증을 대조합니다. 문서의 과거 테스트 결과를 이번 세션에서 직접 실행했다고 표현하지 않습니다.

## 8. 새 대화에 붙여 넣을 시작 문구

```text
Titan Exchange 프로젝트를 이어서 작업하려고 합니다.
첨부한 AI-HANDOFF.md를 먼저 읽어 주세요.
저장소를 읽을 수 있으면 AGENTS.md, 두 저장소의 현재 브랜치와 git status,
문서 development/performance-ha/progress.md의 최신 항목부터 확인하세요.
이전 대화를 안다고 가정하지 말고, 확인한 사실과 아직 확인하지 못한 내용을 구분하세요.
코드의 가독성과 재사용 가능한 모듈 경계를 우선하고, 문서와 교육자료도 함께 갱신합니다.
작업 브랜치는 두 저장소 모두 codex/low-latency-ha입니다.
먼저 현재 구조·마지막 완료 작업·남은 후보를 짧게 정리해 주세요.
저장소 접근이 안 되면 필요한 파일을 구체적으로 알려 주세요.
이번에 할 작업: [여기에 내가 원하는 작업을 적습니다.]
```

파일 첨부만 가능한 환경에서는 이 MD를 첨부한 뒤 요청한 기능의 소스와 문서를 추가로 제공합니다. 파일 하나를 읽었다는 이유로 비공개 저장소에 접근하거나 코드를 실행할 수 있다고 가정하지 않습니다. 로컬 저장소를 읽을 수 있는 개발 환경에서는 소스 폴더를 열고 위 문구로 시작합니다.

## 9. 앞으로 갱신할 방법

- 개발마다 진행표와 관련 교육자료를 갱신합니다.
- 프로젝트 경계·설치 방식·중요한 결정·최근 완료 단계가 바뀌면 이 문서도 고칩니다.
- 상세 테스트 로그를 여기 복사하기보다 기준 문서 경로와 검증 범위를 남깁니다.
- 세션 종료 시 이번 커밋, 미커밋 변경, 실행 중 장기 작업, 다음에 할 일을 최신 진행 기록에 남깁니다. 비밀값은 제외합니다.
- 인수인계 원본은 문서 저장소 AI-HANDOFF.md이며 소스 AI-HANDOFF.md는 진입 안내입니다.

## 데이터 이전 안내 추가

[DB·지갑·분석 결과 이사 절차](development/environment/06-move-computer.md)를 읽으세요. 동일 CPU/이미지 버전의 오프라인 복사와 다른 플랫폼의 논리 이전을 구분합니다. 문서 작성만 완료했으며 실제 데이터 백업·새 PC 복원은 실행하지 않았습니다. Elasticsearch 검색 인덱스는 별도 스냅샷 대상입니다.

## 별도 Campus BI 교육자료 (2026-12-05)

독립 campus-bi 프로젝트의 소수 기준은 [교육자료](learning/campus-bi-decimals.txt)에 정리했습니다. Java BigDecimal / MySQL DECIMAL 기준이며 업무 수치 필드는 아직 없습니다. BI의 상세 구현·검증 상태는 해당 저장소 AI-HANDOFF.md와 docs/progress.md를 따릅니다. 이번 교육 문서 브랜치는 feature/campus-bi-decimal-standard이며 Titan 성능/HA 구현 단계나 기준 브랜치를 변경한 것이 아닙니다.

Campus BI 후속으로 합성 엑셀→BigDecimal→실제 MySQL DECIMAL 계약 시험을 추가했습니다. [교육자료 후속 절](learning/campus-bi-decimals.txt)과 BI의 docs/verification/decimal-roundtrip-2026-12-05.md를 참고합니다. 문서 브랜치는 feature/campus-bi-decimal-roundtrip입니다. 테스트용 계산을 검증한 것이며 학교 운영 양식 구현은 아닙니다.

해당 BI 후속 시험은 최종 104건 통과(Java 56 + 실제 MySQL 48, 신규 소수 계약 6 포함), 임시 DB 정리까지 확인했습니다. 운영 업로드에 점수 양식을 연결한 검증은 아닙니다.

2026-12-06 BI 소수 API/표시 계약 검증: Java 57 + Node 8 통과. 테스트 MVC 응답→정확한 문자열 반올림, 원본 불변을 확인했습니다. 운영 화면 연결·실제 브라우저 시험은 별도입니다. 교육자료 후속 절 참고. 문서 브랜치 feature/campus-bi-decimal-display.

## Rust 로컬 잠자기 대응

executor 재시작의 최근 직접 원인은 heartbeat 만료 후 scheduler 종료 요청이었습니다. Mac 잠자기 복귀와 맞물렸습니다. up/restart --keep-awake를 선택하면 자동 잠자기를 막고 stop/시작 실패 때 해제합니다. 기본은 잠자기 허용이며 최근 신호가 있는 두 호스트를 검사합니다. 실제 검증 결과는 progress.md를 확인하세요.

## Campus BI 브라우저 연결 후속 (2026-12-06)

feature/campus-bi-decimal-e2e에서 교육자료를 갱신했습니다. BI feature/decimal-e2e는 선택형 합성 소수 업로드→ClamAV→격리 Java 파서→실제 MySQL→API 문자열→Chrome 표시까지 통과했습니다. 평균 원값 5자리 보존·화면 1회 반올림과 오류 파일 거부·게시 유지 확인. Java 61 + MySQL 48 + Node 8 통과, 실제 Chrome 흐름 별도. 학교 양식·대학 서버 검수는 미완료. learning/campus-bi-decimals.txt 및 BI 종단 검증 문서를 읽으세요. Titan 성능/HA 브랜치·진행 상태 변경은 없습니다.
