# 1. 도구 설치와 저장소 받기

처음에는 [새 PC 시작 안내](00-first-start.md)의 설치 스크립트를 사용하세요. 아래는 도구별 설명과 수동 설치 대안입니다.

[전체 목차](README.md) · 다음: [IntelliJ 설정](02-intellij.md)

이 장의 명령은 **Mac의 터미널**에 입력합니다. `$` 기호는 붙이지 않습니다. 한 묶음이 끝나면 결과를 확인한 뒤 다음으로 이동합니다. 이미 설치된 도구는 버전 확인만 하고 중복 설치하지 않습니다.

## 1. 내 컴퓨터가 어떤 Mac인지 확인

Apple 메뉴 → 이 Mac에 관하여에서 칩을 봅니다. M 계열은 Apple Silicon이며 터미널 `uname -m` 결과가 보통 `arm64`입니다. Intel은 `x86_64`입니다. 설치 파일의 CPU 종류를 맞춥니다.

IntelliJ와 Docker의 지원 macOS 버전은 아래 공식 설치 페이지를 확인합니다. 프로젝트 전체를 위한 준비 권장치는 메모리 16GB 이상과 여유 디스크 30GB 이상이며, Docker에 최소 약 8GB와 추가 자원 여유를 줄 수 있을지를 생각합니다. 이는 공식 최소 요구사항이나 측정된 최대 용량이 아닙니다. 로그·체인·DB가 쌓이면 더 필요합니다. 메모리가 부족하면 처음에는 Kibana와 Bitcoin을 끄고 기본 거래 환경부터 실행합니다.

## 2. IntelliJ 설치

[JetBrains 공식 설치 안내](https://www.jetbrains.com/help/idea/installation-guide.html)에서 macOS용 설치 프로그램을 받습니다. CPU에 맞게 선택하고 앱을 Applications로 옮긴 뒤 실행합니다. 지원되는 현재 버전에서 Java 25와 Gradle 9.1을 인식할 수 있는지 확인합니다.

현재 IntelliJ는 통합 제품이며 핵심 기능과 추가 구독 기능이 구분됩니다. 이 안내는 Gradle 빌드와 일반 JVM 디버깅을 기준으로 하므로 Spring 전용 고급 메뉴나 유료 DB 도구가 꼭 있어야 하는 절차를 요구하지 않습니다. IntelliJ 자체 실행에 포함된 Java와 **프로젝트용 JDK 25**는 별개입니다.

## 3. Java 25 설치

[Temurin 공식 다운로드](https://adoptium.net/installation)에서 **JDK / 25 / macOS / 본인 CPU / PKG**를 고릅니다. JRE가 아니라 JDK입니다. PKG를 열고 설치를 완료합니다. [공식 macOS 설치 순서](https://adoptium.net/installation/macOS/)

터미널에서 확인합니다.

```sh
/usr/libexec/java_home -V
export JAVA_HOME="$(/usr/libexec/java_home -v 25)"
export PATH="$JAVA_HOME/bin:$PATH"
java -version
javac -version
```

두 버전이 25 계열이면 됩니다. `JAVA_HOME`은 Java가 들어 있는 폴더의 주소입니다. `bin/java` 실행 파일 자체를 넣지 않습니다. 예전 문서의 특정 사용자 Gradle 캐시 경로를 복사하지 않습니다.

매번 입력하고 싶지 않다면 `~/.zshrc`를 편집기로 열어 위의 두 `export` 줄을 한 번만 추가합니다. 이미 Java 설정이 있다면 중복으로 덧붙이지 말고 해당 부분을 정리합니다. 파일 전체를 덮어쓰지 않습니다. 터미널을 새로 연 뒤 다시 버전을 확인합니다. IntelliJ의 SDK 설정은 2장에서 따로 맞춥니다.

## 4. Docker Desktop 설치

[Docker 공식 Mac 설치 안내](https://docs.docker.com/desktop/setup/install/mac-install/)에서 Apple Silicon 또는 Intel용을 선택합니다. 앱을 Applications에 넣고 실행해 초기 설정을 마칩니다. 회사에서 사용한다면 해당 조직의 Docker Desktop 사용 조건을 따릅니다.

Docker Desktop에서 엔진이 실행될 때까지 기다린 뒤 확인합니다.

```sh
docker version
docker compose version
```

`docker version`에 Client뿐 아니라 Server 정보도 나와야 합니다. `Cannot connect to the Docker daemon`이면 프로그램이 설치되어도 엔진은 꺼져 있는 상태입니다. Compose는 Docker Desktop에 포함된 `docker compose` 명령을 씁니다. 예전 별도 `docker-compose` 설치를 추가하지 않습니다.

Docker Settings의 Resources/Memory에서 로컬 거래와 로그 서비스를 함께 실행할 자원을 확인합니다. 메뉴는 설치 버전에 따라 달라질 수 있습니다. 시작이 느리거나 종료 코드 137이 보이면 4장의 메모리 항목을 확인합니다.

## 5. Git·Python·OpenSSL·GitHub CLI 준비

Homebrew가 이미 있으면 `brew --version`으로 확인합니다. 없다면 [Homebrew 공식 사이트](https://brew.sh/)의 설치 절차를 따릅니다. 공식 페이지의 설치 명령을 복사해 터미널에 붙여 넣거나 페이지에서 제공하는 PKG 설치 방식을 사용합니다. 터미널 설치에서는 안내를 읽고 진행하고, Mac 로그인 비밀번호를 입력할 때 글자가 표시되지 않는 것은 정상입니다. Command Line Tools 설치 안내가 나오면 완료될 때까지 기다립니다. 마지막 ‘Next steps’에 표시된 PATH 설정을 실행하고 새 터미널에서 `brew --version`을 확인합니다. 이 가이드는 기존 시스템 도구를 임의로 삭제하지 않습니다.

```sh
brew install git gh python openssl@3
export PATH="$(brew --prefix openssl@3)/bin:$PATH"
git --version
gh --version
python3 --version
openssl version
```

Python은 로컬 환경 준비·알림 수신·실습 도구에 씁니다. 최소 3.9 이상을 전제로 하며 새 설치에서는 Homebrew가 제공하는 지원 버전을 사용합니다. 앱의 업무 코드는 Java입니다. 일반 실행 도구는 Python 표준 라이브러리를 사용하므로 무작정 `pip install`을 할 필요가 없습니다.

OpenSSL은 개발용 HTTPS 인증서를 만듭니다. 위 PATH 설정은 OpenSSL 3를 우선하도록 합니다. `openssl version`이 `OpenSSL 3...`인지 확인합니다. `unknown option -addext`가 나오면 다른 OpenSSL/LibreSSL이 선택된 경우를 확인합니다. [OpenSSL 3 설치 항목](https://formulae.brew.sh/formula/openssl@3)

OpenSSL PATH 줄도 필요하면 `~/.zshrc`에 한 번만 추가합니다. `curl --version`과 `tar --version`도 확인합니다. 이 둘은 다운로드·압축 해제에 사용합니다.

선택: 화면 JavaScript 확인 명령을 사용할 때는 `brew install node` 후 `node --version`으로 확인합니다. 기본 앱 실행에는 Node·npm·React 개발 서버가 필요 없습니다. 프론트는 Thymeleaf와 정적 JavaScript입니다.

## 6. 비공개 저장소 받기

현재 프로젝트가 이미 있다면 이 복제 단계는 건너뜁니다. 새 컴퓨터에서는 비공개 저장소에 접근할 GitHub 계정으로 인증합니다.

```sh
gh auth login
gh auth status
```

GitHub.com → HTTPS → 브라우저 로그인 방식으로 진행할 수 있습니다. 인증 코드가 표시되면 도구가 알려 준 주소의 입력란에 넣고 브라우저에서 승인합니다. 비밀번호·토큰을 문서나 대화에 붙여 넣지 않습니다. 접근 권한이 없는 계정은 비공개 저장소가 404처럼 보일 수 있습니다.

```sh
mkdir -p "$HOME/IdeaProjects"
cd "$HOME/IdeaProjects"
gh repo clone kornpro/titan-exchange titanproject -- --branch codex/low-latency-ha
cd titanproject
gh repo clone kornpro/titan-exchange-docs titan-exchange-docs -- --branch codex/low-latency-ha
```

[GitHub CLI 복제 안내](https://cli.github.com/manual/gh_repo_clone)

소스와 문서는 **서로 다른 Git 저장소**입니다. 문서 폴더가 소스 안에 있어도 소스 Git에서는 제외됩니다. 소스에 커밋했다고 문서까지 저장되는 구조가 아닙니다.

```sh
git branch --show-current
git -C titan-exchange-docs branch --show-current
```

둘 다 `codex/low-latency-ha`인지 확인합니다. 이미 작업 중인 폴더라면 변경 내용을 버리거나 무조건 새로 복제하지 않습니다.

## 7. 처음 빌드하기

프로젝트 루트는 `build.gradle`과 `gradlew`가 있는 `titanproject` 폴더입니다.

```sh
./gradlew --version
./gradlew bootJar
```

Gradle 9.1.0과 JVM 25를 확인합니다. 최초 실행은 Gradle과 Spring Boot·MyBatis 등의 라이브러리를 내려받으므로 인터넷이 필요합니다. 버전은 프로젝트에서 지정하므로 전역 Gradle이나 Spring CLI를 별도로 설치하지 않습니다.

`BUILD SUCCESSFUL`과 `build/libs/titan-exchange-0.1.0-SNAPSHOT.jar`가 있으면 조립은 끝났습니다. 아직 DB·인증 서버·앱을 켠 것은 아닙니다. 다음 장에서 IntelliJ를 같은 JDK와 Gradle로 맞춥니다.


### 6단계 선택 도구: HAProxy

담당/대기 서버를 실습할 때 Docker 이미지 `haproxy:3.2-alpine`을 추가합니다.
호스트에 직접 설치할 필요는 없습니다. 로컬 진입점은 HTTP 18480, 앱 두 개는 18481/18482입니다.
평소의 HTTPS 18443 앱과는 별도 실습입니다. [준비·IntelliJ 설정·실행·종료](03-services.md#담당대기-엔진-실습).


6단계 추가 실습은 기존 PostgreSQL 18.1/Redis 8.2.3/Kafka 4.1.1 이미지를 여러 개 사용합니다.
추가 호스트 설치는 없으며 JDK 25가 Kafka 검증용 작은 Java 프로그램도 컴파일합니다.
[자원·실행·IntelliJ 클러스터 연결](03-services.md#6단계-인프라-실습).


8단계 모의 파트너는 기존 JDK 25·Docker·Python 3·OpenSSL 3으로 실행합니다.
Python 기본 sqlite3/ssl 모듈을 사용하므로 별도 DB 서버나 pip 패키지를 추가하지 않습니다.
자동 검증 전용 PostgreSQL 18.1 이미지는 dev/partner/verify.py가 준비합니다.


## 9단계에 추가로 설치할 것이 있나요?

기존 JDK 25·Python 3·Docker·OpenSSL 3이면 됩니다. Python의 ssl·sqlite3·decimal은 기본 모듈이므로 pip로 설치하지 않습니다.
SQLite는 모의 금융기관의 작은 기록장입니다. 별도 DB 서버를 설치하거나 Titan의 PostgreSQL을 바꾸는 것이 아닙니다.
OpenSSL로 만든 로컬 인증서를 실습용 Java 신뢰 저장소에 넣어 HTTPS를 확인합니다.
인증서 검증을 끄지 않습니다. 인증서·비밀 키·SQLite는 dev/runtime 아래에 두고 Git에 넣지 않습니다.
자세한 명령은 소스 저장소 dev/settlement/README.md의 1~3번을 따릅니다.

## Ramp 모의 기관 추가

기존 Python 3의 표준 라이브러리(HTTPS·SQLite)를 사용합니다. 별도 pip 설치는 필요 없습니다. 모의 기관 기본 포트는 HTTPS 18448입니다. 기존 T+0 기관 포트와 다릅니다. 앱의 Ramp API·작업자는 기본적으로 꺼져 있습니다.

IntelliJ 실행 구성에는 RAMP_API_ENABLED, RAMP_WORKER_ENABLED, RAMP_PROVIDER_URL, RAMP_PROVIDER_KEY_ID, RAMP_PROVIDER_SECRET, RAMP_SYSTEM_ACTOR_ID를 준비하고 로컬 인증서 신뢰 설정을 적용합니다. 관리자에서 공급자 계정·모의 가격·수수료·원입금처·수취처를 설정합니다. 공급자 잔고가 없으면 견적을 수락할 수 없습니다.

[인증서 생성 → 기관 실행 → IDE 설정 → 계약/키 → 견적 수락 → 종료 명령](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ramp/README.md)을 순서대로 따르세요. 기관 종료 전 앱 작업자를 먼저 멈춥니다. 재시작 실습에서는 기관 SQLite 파일을 보존합니다. 인증서·비밀값·실행 DB는 커밋하지 않습니다. 신규 IDE 설치나 실제 금융기관 연결을 이번 기능 검증에 포함하지 않습니다.


## 선택 기능: 고객 분석
ClickHouse 25.8 LTS는 dev/analytics/compose.yml의 Docker 컨테이너로 실행합니다. 포트는 localhost:18123입니다.
Kafka Streams는 별도 서버 설치가 아니라 Java 의존성입니다. JDK 25로 빌드하고 분석 JAR는 Java 21 대상으로 컴파일합니다.
IntelliJ에서 Gradle 새로고침 후 7개 하위 모듈을 확인하세요. AnalyticsExample 인수로 streams/sink를 각각 실행합니다.
Run Configuration에서 환경변수를 주입하되 공유 설정에 비밀값을 저장하지 마세요.
[준비·실행·화면·종료 순서](../performance-ha/customer-analytics.md).
