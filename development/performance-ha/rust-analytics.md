# 별도 Rust 분석 애플리케이션

2026-12-02: Ballista 방식으로 구현합니다. 소스는 applications/rust-analytics 독립 Cargo workspace입니다.
기존 거래소/Kafka Streams와 실행·설정을 분리합니다.

[처음부터 읽는 업무·모듈·실행 설명](../../learning/modules/rust-analytics.md)
[텍스트 교육자료](../../learning/rust-analytics.txt)
[실제 구현/검증 상태](progress.md)

## 계획

1. 공통 Ballista 연결과 업무 SQL을 분리한다.
2. 로컬 scheduler 1개/executor 2개/API를 Docker Compose로 구성한다.
3. 고정 버전 빌드·별도 시작/종료·샘플 검증 명령을 제공한다.
4. 거래 파일의 Decimal 합계와 오류 처리를 확인한다.
5. 이후 대용량 파일 수집·Parquet/S3·영구 작업 대장·결과 보관을 별도 단계로 개발한다.

## 데이터 소유권

앱은 입력 파일을 읽기만 합니다. 금융 DB·잔고·주문에는 쓰지 않습니다.
원본 파일은 실행 시작 전에 확정합니다. 입력이 바뀌면 재현 가능한 분석이 아닙니다.
작업 상태는 프로세스 메모리이며 재기동 복구/정확히 한 번 결과 저장은 이번 기능의 보장이 아닙니다.
