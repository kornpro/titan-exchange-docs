# 새 컴퓨터에서 Titan 실행하기 — IntelliJ 기준

설치 기준 확인: 2026-10-30. 통합 백그라운드 실행 보완: 2026-11-27. 버전·실행 경로는 현재 소스 설정을 기준으로 합니다. **macOS와 IntelliJ를 기준으로 설치부터 첫 화면까지 설명합니다.** Bitcoin 실행 도구는 현재 Apple Silicon(ARM64) 전용입니다. Windows·Linux·Intel Mac에서 모든 도구가 검증된 것처럼 안내하지 않습니다.

개발 환경은 작은 상점과 비슷합니다. IntelliJ는 작업대, Java는 기계를 돌리는 동력, Gradle은 부품을 모아 조립하는 도구입니다. PostgreSQL은 장부 보관소, Keycloak은 출입증 발급소, Kibana는 기록을 찾는 화면입니다. 한꺼번에 외우지 말고 아래 순서로 하나씩 켭니다.

## 어디부터 읽나요?

**처음이면 [0장: 설치 → 고객/관리자 로그인 → 첫 동작 확인](00-first-start.md)부터 따라 하세요.**

새 Mac의 필수 도구는 소스의 `bash dev/setup.sh --install --start`로 준비합니다. OS 승인·Docker 최초 안내·메모리·브라우저 인증서 신뢰는 직접 확인합니다.

| 순서 | 안내 | 끝나면 되는 것 |
|---|---|---|
| 1 | [도구 설치와 저장소 받기](01-install.md) | Java·Docker·보조 도구·소스 준비 |
| 2 | [IntelliJ 설정과 디버깅](02-intellij.md) | 프로젝트 인식·빌드·중단점 사용 |
| 3 | [모든 로컬 서비스 실행](03-services.md) | 고객·관리자·Kibana·regtest 확인 |
| 4 | [매일 사용과 문제 해결](04-troubleshooting.md) | 안전한 종료·재시작·오류 구분 |

처음에는 **1장 → 2장의 1~3절 → 3장의 기본 실행·Kibana**까지만 합니다. Bitcoin은 기본 화면이 열린 다음 추가합니다. 디버깅은 기본 실행에 성공한 다음 진행합니다. [한 파일로 읽는 교육 텍스트](../../learning/local-development-environment.txt)도 있습니다.

## 무엇을 직접 설치하고 무엇은 자동으로 받나요?

| 구분 | 구성 | 준비 방법 |
|---|---|---|
| 설치 스크립트 | JDK 25, Docker Desktop, 선택 IntelliJ | setup.sh --install, IDE는 --ide |
| 보조 도구 | Git, Python 3, OpenSSL 3, curl | setup.sh가 Homebrew로 준비. GitHub CLI는 선택 수동 설치 |
| 프로젝트 조립 도구 | Gradle 9.1.0 | 저장소의 `./gradlew`가 받음 |
| Java 라이브러리 | Spring Boot 4.1.1, MyBatis 4.1.0, Security, Thymeleaf, Flyway, JDBC 드라이버 | Gradle이 버전 설정에 맞춰 받음 |
| 거래용 서버 | PostgreSQL 18.1, Keycloak 26.8.0 | Docker 이미지로 실행 |
| 로그 서버 | Elasticsearch·Kibana·Filebeat·Logstash 9.5.5 | 별도 Docker 구성으로 실행 |
| 로컬 블록체인 | Bitcoin Core 30.2 | 공식 ARM64 배포본 + 전용 실행 도구 |
| 선택 도구 | Node.js | 화면 JavaScript 확인 명령을 쓸 때만 |
| 선택 시세 캐시 | Redis 8.2.3 | Docker Compose redis 프로필, localhost:16379, 앱 옵션으로 활성화 |
| 선택 결과 전달 | Kafka 4.1.1 | Docker Compose kafka 프로필, localhost:19092, KRaft 단일 노드 |
| 선택형 엔진 전달 | Disruptor 4.0.0 | Gradle 의존성, 기본 array 유지. 별도 서버 설치 없음 |
| 7단계 비교 실습 | Rust 1.90.0 | Cargo·네이티브 링커 필요, 기본 앱 실행에는 불필요 |

Spring Boot나 MyBatis 설치 파일을 찾아 더블클릭하지 않습니다. PostgreSQL을 Mac에 직접 설치할 필요도 없습니다. 프로젝트에 맞는 서버 이미지를 Docker가 실행합니다. Tomcat도 별도 설치하지 않습니다. 내장 웹 서버가 Java 앱과 함께 실행됩니다.

## 현재 구성의 지도

```text
브라우저 → Titan Java 앱 (18443, HTTPS)
                 ├─ PostgreSQL: 주문·잔고·원장
                 ├─ Keycloak: 고객·관리자 로그인
                 ├─ Python 수신기: 알림 전달 실습
                 └─ Bitcoin Core: 선택한 경우 regtest RPC

앱의 JSON 로그 → Filebeat → Logstash → Elasticsearch → Kibana
```

모든 서버가 Docker 안에 있는 것은 아닙니다. Java 앱·Python 수신기·Bitcoin 노드는 Mac에서 실행하고 DB·인증·로그 서버를 Docker에서 실행합니다.

## 범위와 확인 수준

이 안내는 실제 빌드·Compose·시작·준비·종료 스크립트와 대조했습니다. 이후 추가한 Logstash의 실제 검증은 [Logstash 기록](../logstash-guide.md)을 따릅니다. 설치 사이트와 IntelliJ 공식 문서도 확인했습니다. 이번 문서 보완에서 새 컴퓨터 설치, IDE 화면 클릭, 전체 서비스 재시작, 디버거 연결을 새로 실연하지는 않았습니다. 이전 실행 기록은 [v1 안내](../v1-overview.md)와 각 기능 문서에 있으며 이번 문서 검토와 구분합니다.

버전의 기준은 `build.gradle`, `gradle/wrapper/gradle-wrapper.properties`, `dev/compose.yml`, `dev/observability/compose.yml`, `dev/bitcoin_regtest.py`입니다. 새 버전으로 바꾸면 이 표와 실행 안내도 함께 수정합니다.

이 폴더 또는 Logstash 안내를 고친 뒤 `python3 development/environment/export_text.py`를 문서 저장소 루트에서 실행하면 교육 텍스트가 갱신됩니다. `--check` 옵션으로 일치를 확인합니다.

8단계 추가: [모의 파트너 API·HTTPS 수신기·실행/종료](03-services.md#8단계-모의-파트너-실습).


9단계 정산 실습은 [서비스 실행 안내](03-services.md#9단계-모의-금융기관-정산)와 [아주 쉬운 업무 설명](../performance-ha/stage9-settlement.md)을 함께 읽습니다. Python 모의 금융기관을 사용하므로 실제 돈은 보내지 않습니다.

## Ramp 모의 기관 추가

기존 Python 3의 표준 라이브러리(HTTPS·SQLite)를 사용합니다. 별도 pip 설치는 필요 없습니다. 모의 기관 기본 포트는 HTTPS 18448입니다. 기존 T+0 기관 포트와 다릅니다. 앱의 Ramp API·작업자는 기본적으로 꺼져 있습니다.

IntelliJ 실행 구성에는 RAMP_API_ENABLED, RAMP_WORKER_ENABLED, RAMP_PROVIDER_URL, RAMP_PROVIDER_KEY_ID, RAMP_PROVIDER_SECRET, RAMP_SYSTEM_ACTOR_ID를 준비하고 로컬 인증서 신뢰 설정을 적용합니다. 관리자에서 공급자 계정·모의 가격·수수료·원입금처·수취처를 설정합니다. 공급자 잔고가 없으면 견적을 수락할 수 없습니다.

[인증서 생성 → 기관 실행 → IDE 설정 → 계약/키 → 견적 수락 → 종료 명령](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ramp/README.md)을 순서대로 따르세요. 기관 종료 전 앱 작업자를 먼저 멈춥니다. 재시작 실습에서는 기관 SQLite 파일을 보존합니다. 인증서·비밀값·실행 DB는 커밋하지 않습니다. 신규 IDE 설치나 실제 금융기관 연결을 이번 기능 검증에 포함하지 않습니다.

## 증설·저장 용량 점검

기존 관리자에서 `/admin/capacity`를 엽니다. ORDER_READ 권한이 필요합니다. 추가 서비스 설치는 없습니다. 카탈로그 관측과 미래 가정 계산을 구분합니다. [쉬운 순서·계산·증설 절차](../performance-ha/scale-completion.md). 로컬 재현은 소스에서 `python3 dev/scale/verify.py`이며 JDK25·Python3·Docker/PostgreSQL18.1을 사용합니다. 기존 개발 DB와 별도 임시 DB만 생성·정리합니다.


## 모의 심사 기능 실행 옵션
추가 설치 도구는 없습니다. 앱 환경 변수 COMPLIANCE_ENABLED=true로 켜며 기본 false입니다. 모든 금융 처리 앱에 동일하게 적용하고 재시작합니다. DB 풀은 별도 심사 트랜잭션을 위한 여유 연결이 필요하므로 1로 설정하지 않습니다. `/admin/compliance`에서 서로 다른 두 관리자가 자료 준비와 승인을 수행합니다. [상세 순서](../performance-ha/vasp-security.md)를 참고하세요. 실제 개인정보·개인키를 입력하지 않습니다.


## 출금 허용 주소와 OTP
추가 서버 설치는 없습니다. 소스 루트에서 `python3 dev/withdrawal-security/configure.py`를 실행하면 Git 제외 경로에 로컬 암호화 키와 활성화 설정이 생깁니다. `dev/start.sh`의 다음 실행부터 읽습니다. IntelliJ 직접 실행은 같은 파일의 값을 환경 변수에 설정합니다. 키는 재시작할 때 새로 만들지 않습니다. [쉬운 설정·사용 순서](../performance-ha/withdrawal-address-security.md)를 참고하세요. 기존 실행 앱은 자동 전환되지 않습니다.

기존 인증 서버에서는 `python3 dev/customer_web_setup.py`로 OTP 등록에 필요한 실제 로그인 시각 전달 설정을 갱신하고 다시 로그인합니다. 서버가 잠시 재시작되지만 기존 계정은 유지됩니다. 실행 앱 검사는 `python3 dev/withdrawal-security/live_smoke.py`이며 seller 모의 계정에 OTP가 등록된 상태로 남습니다. [사용 순서와 비밀 파일 보관](../performance-ha/withdrawal-address-security.md)을 확인하세요.

## 일상 실행은 스위치 두 개로

켜기: `./dev/env.sh up --profile full`. 끄기: `./dev/env.sh stop --profile full`. 켠 뒤 터미널을 닫아도 앱이 유지됩니다. 컴퓨터 재부팅 뒤에는 다시 켜야 합니다. 상세 상태·실패 확인은 [매일 사용](04-troubleshooting.md)을 보세요.

별도 앱: [Rust Ballista 분석 환경](05-rust-analytics.md). 기존 금융/Streams 환경과 독립 실행합니다.


기존 PC의 데이터를 살려 옮길 때는 [DB·지갑·분석 결과 이사 안내](06-move-computer.md)를 먼저 읽으세요. 새 환경 생성과 기존 데이터 복원은 서로 다릅니다.


Rust 분석 데이터는 이제 [백업·격리 복원 자동화](07-rust-backup-restore.md)로 보관·비교할 수 있습니다. 거래 DB·지갑 통합 백업과는 별개입니다.
