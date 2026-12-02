# 독립 Rust 분석 앱: 거래 4건부터 분산 집계까지

## 어떤 일을 하나요?

운영자가 시장별 거래대금과 수수료를 분석하고 싶습니다. 기존 주문/정산 서비스를 변경하지 않고,
별도로 실행하는 Rust 앱이 확정된 분석용 파일을 읽습니다.
예를 들어 BTC-KRW 거래대금 100.10과 50.20을 더하면 150.30입니다.
이번 앱은 같은 계산을 Ballista scheduler와 두 executor를 통해 실행합니다.
Kafka Streams를 교체하지 않습니다. 운영 DB에 접속하거나 실제 잔고를 변경하지 않습니다.

## 용어를 쉽게 풀면

- Cargo: Rust의 빌드/의존성 관리 도구입니다. Java의 Gradle 역할과 비슷합니다.
- crate: Rust 라이브러리 또는 실행 프로그램 한 단위입니다.
- workspace: 여러 crate를 함께 빌드하고 버전을 관리하는 묶음입니다.
- scheduler: 계산 순서를 정하고 실행기에 일을 나누는 담당자입니다.
- executor: 데이터를 실제로 읽고 계산하는 작업자입니다.
- shuffle: 같은 시장의 자료를 모아 합산하기 위해 작업자 사이에서 중간 데이터를 주고받는 과정입니다.
- Decimal: 금액을 소수점 자리수까지 정확히 표현합니다. 0.1 같은 값을 이진 부동소수점으로 근사하지 않습니다.

## 실제 처리 순서

1. 클라이언트가 POST /v1/reports/market-summary 에 {"dataset":"demo"}를 보냅니다.
2. API는 이름에 경로 문자가 없는지 확인합니다. 임의 SQL이나 외부 경로를 받지 않습니다.
3. 동시에 한 작업만 허용합니다. 이미 작업 중이면 429를 반환합니다.
4. 공통 모듈이 Ballista에 연결합니다. 업무 모듈이 거래 컬럼 형식을 지정합니다.
5. 입력 전체의 중복 ID, 누락/음수 금액, 빈 시장을 검사합니다. 오류가 있으면 집계 결과를 반환하지 않습니다.
6. 시장별 건수와 금액/수수료 합계를 분산 계산합니다. 결과 시장 수는 1000개로 제한합니다.
7. 금액은 문자열 JSON으로 반환합니다. 호출자는 BigDecimal/Decimal로 읽습니다.

원본 파일은 실행 중 바꾸면 안 됩니다. 검증 쿼리와 집계 쿼리는 별개이므로 입력 스냅샷을 운영자가 유지해야 합니다.
현재 자동 스냅샷/원본 수집기는 없습니다. 두 CSV 파일을 모든 컨테이너에서 /data 경로로 읽습니다.
같은 Mac의 여러 컨테이너는 분산 소프트웨어 실습이며, 독립 서버 HA 검증을 뜻하지 않습니다.

## 주요 클래스는 (Rust에서는 구조체·함수·모듈)

| 파일 | 읽을 부분 | 역할 |
|---|---|---|
| applications/rust-analytics/crates/analytics-api/src/main.rs | report, AppState | HTTP 검증 → 동시 실행 제한 → 업무 호출 → 응답 |
| applications/rust-analytics/crates/market-analysis/src/lib.rs | summarize, trade_schema | 거래 규칙·Decimal 스키마·집계 SQL |
| applications/rust-analytics/crates/compute-ballista/src/lib.rs | ComputeSession | connect → register_csv → query; 거래 개념 없음 |
| applications/rust-analytics/crates/compute-ballista/examples/reuse.rs | main | 거래 모듈 없이 10과 20을 합산하는 독립 사용 예제 |
| applications/rust-analytics/crates/cluster-runtime/src/bin/scheduler.rs | run | upstream scheduler 시작 |
| applications/rust-analytics/crates/cluster-runtime/src/bin/executor.rs | main | upstream executor 시작 |

각 경로는 소스 저장소 기준입니다. 새 클래스 대신 Rust 파일 단위로 모듈 목록을 관리합니다.
Java package-info.java에 해당하는 설명은 각 Rust 소스 첫머리의 //! 문서입니다.

## 공통 처리와 업무별 처리

compute-ballista는 고객·주문·시장·HTTP를 모릅니다. 다른 프로젝트도 자신의 테이블과 SQL을 전달해 씁니다.
market-analysis만 거래 필드/검증 규칙/시장 집계 SQL을 압니다.
analytics-api는 요청과 응답을 담당하며 DB 트랜잭션은 없습니다. 외부 호출은 Ballista로 나갑니다.
cluster-runtime은 자체 분산 알고리즘을 만들지 않고 공개 Ballista 라이브러리를 시작합니다.
이 폴더 전체가 독립 Cargo workspace이므로 Java Gradle 프로젝트 없이 복사·빌드 가능합니다.
현재 crates.io에 게시하지 않았으므로 crate 하나만 복사할 때는 workspace 의존성 설정도 옮겨야 합니다.

## 고장 나거나 중복 요청이 오면

읽기 전용 분석이므로 재요청이 금융 장부를 중복 변경하지 않습니다. 자동 재시도는 하지 않습니다.
잘못된 데이터/계산 실패는 422, 실행 중 다른 요청은 429입니다.
응답 제한은 120초이며 초과하면 504입니다. 이것은 계산 취소 확인이 아닙니다.
HTTP 연결이 종료되어도 계산 작업과 실행 슬롯은 계산이 끝날 때까지 유지됩니다.
클러스터가 멈춘 경우 로그 확인 후 앱/클러스터를 재시작할 수 있습니다. 영구 작업 복원 기능은 없습니다.
일반 프로세스 /health 성공은 executor 연결/계산 성공을 의미하지 않습니다. dev.sh verify로 계산까지 확인합니다.
로그에는 uuid와 요청 내 sequence 1/2가 있습니다. 기존 Logstash/Elasticsearch 수집은 아직 연결하지 않았습니다.
인증 없는 로컬 API는 127.0.0.1에만 공개합니다. 운영 인증/TLS/외부 접근은 별도 범위입니다.

## 어디를 고치고 어떻게 실행하나요?

- 분석 규칙 변경: market-analysis/src/lib.rs.
- 엔진 연동 변경: compute-ballista/src/lib.rs.
- 새 HTTP 요청: analytics-api/src/main.rs.
- worker 수/메모리: compose.yaml. CPU/메모리 제한을 제거하지 말고 측정하면서 조절합니다.
- 입력: data/<dataset>/*.csv. 컬럼은 trade_id,market,quote_amount,fee.
- 환경/시작/종료: dev.sh와 scripts/bootstrap.sh.

소스 저장소에서 다음을 실행합니다.

```bash
cd applications/rust-analytics
./dev.sh up
./dev.sh verify
./dev.sh reuse
./dev.sh stop
```

up은 부족한 도구 확인 → 빌드 → 백그라운드 시작 → executor 2개 등록 확인 → 샘플 금액 검증 순서입니다.
setup은 소스 변경 후 재빌드, restart는 재기동입니다. 로그 확인은 logs이며 Ctrl-C로 서비스를 종료하지 않습니다.
Mac은 필요하면 공식 Homebrew 설치기를 실행하고 Docker Desktop/Python을 설치합니다. OS/관리자 승인·설치기 사전 요구사항·Docker 초기 안내는 직접 완료합니다.
Linux는 Docker/Compose/Python 선행 설치가 필요합니다. Rust는 호스트에 설치하지 않습니다.
전체 빌드 도구는 컨테이너 내부 Rust 1.94.1로 고정합니다. Ballista는 54.0.0, DataFusion은 54.2.0,
전이 의존성의 정확한 버전은 Cargo.lock을 사용합니다. default/latest 문서와 버전 차이를 구분합니다.

## 검증 범위

구현/실행 결과는 development/performance-ha/progress.md의 2026-12-02 기록을 기준으로 봅니다.
이 초기 버전은 CSV 분석과 동기 HTTP 결과입니다. 대량 원본의 Parquet/S3 수집, 영구 작업 대장,
취소/스케줄링, 결과 보관, 운영 인증, 독립 호스트 장애 대응은 포함하지 않습니다.
기본 예제의 성공은 대규모 처리량 달성이나 2배 성능 개선을 의미하지 않습니다.

## 공식 참고 자료

- https://docs.rs/ballista/54.0.0/ballista/
- https://github.com/apache/datafusion-ballista/tree/54.0.0
- https://datafusion.apache.org/ballista/contributors-guide/architecture.html
