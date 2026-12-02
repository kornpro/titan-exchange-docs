# Rust 분석 앱만 따로 실행하기

이 앱은 Java 거래소 앱과 별개입니다. Kafka·PostgreSQL·ClickHouse를 실행할 필요가 없습니다.
소스 applications/rust-analytics에서 `./dev.sh up`을 실행합니다.
Mac은 인터넷과 설치기 관리자 승인, Docker Desktop 초기 승인이 필요합니다. 빠진 Homebrew/Docker/Python은 스크립트가 설치를 진행합니다.
Linux는 Docker Engine/Compose v2/Python3을 준비합니다. Rust는 Docker 안에서 설치·컴파일합니다.
빌드 Rust 1.94.1, Ballista 54.0.0 / DataFusion 54.2.0, 전이 라이브러리는 Cargo.lock으로 고정합니다.

API http://localhost:18080/health 는 생존 확인입니다. 웹 로그인/관리자 화면은 없습니다.
분석은 POST /v1/reports/market-summary, JSON {"dataset":"demo"}입니다.
`./dev.sh verify`는 executor 등록과 실제 금액을 확인합니다.
`./dev.sh stop`은 이 앱만 종료합니다. 터미널 종료로 앱이 종료되지 않습니다.
`./dev.sh setup`으로 변경 소스를 빌드하고 `./dev.sh restart`로 반영합니다.

빌드는 CPU 2/메모리 6GiB 상한, 실행 컨테이너 메모리 상한 합계 6GiB입니다.
기존 full 환경과 동시 실행할 때 호스트 여유 메모리를 확인하세요. 이 명령은 Docker 메모리를 자동 변경하지 않습니다.
데이터와 빌드 캐시는 종료해도 보존합니다. `.runtime` 결과와 로그를 Git에 넣지 않습니다.

[작은 업무 예시부터 오류 해결까지](../../learning/modules/rust-analytics.md).
새 PC 최초 설치와 현재 PC의 재현 검증은 progress.md에서 구분합니다.
