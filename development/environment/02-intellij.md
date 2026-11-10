# 2. IntelliJ 설정과 디버깅

이 장의 기본 실행은 IntelliJ 하단 터미널을 사용합니다. 먼저 프로젝트 설정을 맞추고, 기본 통합 환경을 성공시킨 후 디버깅을 붙입니다. [전체 목차](README.md)

## 1. 기존 프로젝트 열기

IntelliJ의 Open에서 `titanproject` 폴더를 선택합니다. New Project로 새 Spring 프로젝트를 만들지 않습니다. 문서 폴더나 `src`만 열지도 않습니다. 신뢰 여부는 본인이 복제한 저장소인지 확인한 뒤 선택합니다.

Gradle 프로젝트로 인식하면 가져오기·의존성 다운로드·색인이 끝날 때까지 기다립니다. Gradle 도구 창이 없다면 `build.gradle`에서 Gradle 프로젝트 연결을 선택합니다. 처음 빨간 표시가 많이 보여도 다운로드가 끝나기 전에 코드를 수정하지 않습니다.

## 2. Java 설정은 세 군데를 맞춘다

| 위치 | 설정 | 의미 |
|---|---|---|
| File → Project Structure → Project | Project SDK: JDK 25 | IDE가 코드에 적용하는 Java |
| Settings → Build, Execution, Deployment → Gradle | Gradle JVM: JDK 25 | 빌드 도구를 실행하는 Java |
| Terminal의 `java -version` | 25 계열 | 시작 스크립트가 사용하는 Java |

설정 검색창에서 `Gradle` 또는 `SDK`로 찾아도 됩니다. 버전에 따라 Gradle 메뉴가 Build Tools 아래에 있을 수 있습니다. SDK가 없으면 Add SDK → JDK에서 `/usr/libexec/java_home -v 25`로 확인한 폴더를 선택합니다. Language level은 SDK 기본값을 사용하고 preview를 임의로 켜지 않습니다.

Gradle 배포는 **Wrapper / gradle-wrapper.properties**를 사용합니다. Build and run using과 Run tests using 항목이 보이면 Gradle로 맞춥니다. `GRADLE_HOME`을 별도 설치 경로로 지정할 필요는 없습니다. [JetBrains Gradle 설정](https://www.jetbrains.com/help/idea/gradle-settings.html), [Gradle JVM 선택](https://www.jetbrains.com/help/idea/gradle-jvm-selection.html)

설정 후 Gradle 창의 Reload/Sync를 누릅니다. IntelliJ를 Finder에서 실행하면 터미널 환경변수를 그대로 물려받지 않을 수 있으므로 SDK와 Gradle JVM은 직접 지정합니다.

## 3. IDE에서 빌드·기본 실행 확인

하단 Terminal에서 프로젝트 루트인지 확인하고 실행합니다.

```sh
pwd
java -version
./gradlew bootJar
```

단위 테스트만 확인하려면 `./gradlew test`입니다. 일반 test는 DB 태그를 제외합니다. `databaseTest`는 전용 테스트 DB가 필요한 별도 작업입니다. 데모 DB를 테스트 DB로 지정하면 안 됩니다.

이제 [서비스 실행](03-services.md)의 `./dev/start.sh`를 사용합니다. `TitanExchangeApplication`의 초록 실행 버튼만 바로 누르면 인증서·환경변수·초기 데이터가 준비되지 않아 통합 화면이 뜨지 않을 수 있습니다. main 클래스가 고장 났다는 뜻이 아닙니다.

## 4. 설치할 플러그인이 있나요?

Java·Gradle·Git 기능을 먼저 사용합니다. MyBatis XML은 저장소에 있으며 별도 MyBatis 플러그인이 실행 필수 조건은 아닙니다. 이 프로젝트는 Lombok을 의존성으로 사용하지 않으므로 Lombok 플러그인을 설치해야 한다고 안내하지 않습니다. Spring 전용 보조 기능은 편의 기능이며 아래 원격 JVM 디버깅에는 필요하지 않습니다.

## 5. DB를 IDE에서 보고 싶다면

통합 환경이 실행된 상태에서 Database 도구를 사용할 수 있으면 PostgreSQL 연결을 추가합니다. 해당 기능이 제공되지 않으면 아래 컨테이너 SQL 확인으로 충분합니다.

| 항목 | 값 |
|---|---|
| Host / Port | `127.0.0.1` / `55439` |
| Database / User | `titan_demo` / `titan_demo` |
| Password | 로컬 `dev/runtime/access.json`의 `database` 값 |
| Schema | `exchange` |

접속 검사를 하고 다음 읽기 전용 SQL로 위치를 확인합니다.

```sql
SELECT current_database(), current_user;
```

또는 프로젝트 터미널에서 실행합니다.

```sh
./dev/services.sh exec -T postgres psql -U titan_demo -d titan_demo -c 'SELECT current_database(), current_user;'
```

처음에는 조회만 합니다. 잔고나 주문 상태를 SQL로 직접 고치면 원장·메모리 주문장과 어긋납니다. DB 비밀번호가 포함된 공유 실행 설정을 Git에 저장하지 않습니다.

## 6. 중단점 디버깅 — 같은 로컬 앱에 IntelliJ 연결

‘Remote JVM Debug’의 remote는 디버거와 앱이 별도 프로세스라는 뜻입니다. 이 안내에서는 모두 같은 Mac에서 실행합니다. `JAVA_TOOL_OPTIONS`에 디버그 옵션을 전역으로 넣으면 Gradle과 초기화용 JVM까지 같은 포트를 잡을 수 있으므로 사용하지 않습니다.

먼저 `./dev/start.sh`로 기본 실행을 한 번 성공시킨 뒤 그 창에서 Ctrl+C를 눌러 앱·수신기를 끕니다. **DB와 Keycloak은 켜 둡니다.** 아래는 Bitcoin 옵션을 켜지 않은 기본 거래 환경을 위한 절차입니다. 기존 Bitcoin 작업용 export가 없는 새 터미널을 사용합니다. Bitcoin 디버깅은 관련 계정·작업자 설정까지 추가로 유지해야 합니다.

터미널 A: 수신기를 별도로 시작합니다.

```sh
cd "$HOME/IdeaProjects/titanproject"
python3 dev/receiver.py >>dev/runtime/receiver.log 2>&1
```

터미널 B: 기본 앱을 디버그 포트와 함께 켭니다.

```sh
cd "$HOME/IdeaProjects/titanproject"
export JAVA_HOME="$(/usr/libexec/java_home -v 25)"
./gradlew bootJar
source dev/runtime/app.env
"$JAVA_HOME/bin/java" \
  -agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=127.0.0.1:5005 \
  "-Djavax.net.ssl.trustStore=$PWD/dev/runtime/certs/trust.p12" \
  -Djavax.net.ssl.trustStorePassword=local-demo-only \
  -jar build/libs/titan-exchange-0.1.0-SNAPSHOT.jar \
  >>dev/runtime/app.log 2>&1
```

`app.env`는 프로젝트가 생성한 로컬 환경변수 파일입니다. 내용에 비밀번호가 있으므로 출력해서 공유하지 않습니다. 이 방식은 준비된 DB를 사용하며 start.sh의 초기화·seed 과정을 다시 실행하지 않습니다. 개발 시작 스크립트가 기본으로 켜는 정기 대사도 여기서는 별도로 켜지 않습니다.

IntelliJ에서 Run → Edit Configurations → + → **Remote JVM Debug**를 선택합니다. Attach 방식, Host `localhost`, Port `5005`, 프로젝트 소스 모듈을 지정하고 Debug를 누릅니다. 앱은 `suspend=n`이라 디버거를 기다리며 시작을 멈추지 않습니다. [JetBrains 공식 디버깅 안내](https://www.jetbrains.com/help/idea/tutorial-remote-debug.html)

첫 중단점은 `customer/CustomerTradeController.java`의 `/trade` 처리 함수 안에 둡니다. 브라우저에서 `https://localhost:18443/trade`를 열면 해당 요청에서 멈추는지 봅니다. Step Over는 현재 줄 실행, Step Into는 호출 함수 안으로 이동, Resume은 계속 실행입니다. 단축키는 OS·키맵별로 다르므로 버튼 이름부터 익힙니다.

중단점에서 멈춰 있는 동안 요청 timeout이나 작업 지연이 발생할 수 있습니다. 거래 엔진이나 전체 스레드를 오래 정지한 상태를 성능 결과로 해석하지 않습니다. 코드 변경 후에는 디버그 앱을 종료하고 다시 빌드·실행하는 방식이 가장 명확합니다.

종료는 IDE 연결 해제만으로 끝나지 않습니다. 터미널 B와 A에서 각각 Ctrl+C를 누릅니다. 일반 모드로 돌아가려면 `./dev/start.sh`를 다시 실행합니다. 5005는 localhost에만 열고 외부에 공개하지 않습니다. 이번 문서 작성에서는 이 IDE 연결 절차를 새로 실연하지 않았습니다.


## Rust 비교 코드를 IntelliJ에서 읽기

Gradle 프로젝트를 다시 불러오면 src/rustLab/java가 별도 소스 묶음으로 표시됩니다.
JavaFees → RustFees → FeeVerification 순서로 읽습니다.
Rust 본문은 native/fee-kernel/src/lib.rs이며 전용 Rust IDE 플러그인이 없어도 텍스트로 읽을 수 있습니다.
실행은 IntelliJ 터미널에서 python3 dev/rust/run.py입니다.
개별 Java main 실행에는 --enable-native-access=ALL-UNNAMED VM 옵션이 필요하므로 처음에는 실행 도구를 사용하세요.
기본 Spring Boot 실행 구성은 바꾸지 않습니다.


## 파트너 연결 코드 읽기

8단계는 기존 Spring Boot 앱 안에 `com.titanexchange.partner` 패키지로 들어갑니다.
새 프로젝트를 만들지 않습니다. PartnerController → OrderGateway → 기존 거래 엔진 순서로 읽습니다.
관리자는 PartnerManagementService, 결과 발송은 PartnerCallbackStore → Worker → Sender 순서입니다.
수동 실행 설정을 넣기 전 소스 루트의 `python3 dev/partner/verify.py`로 분리된 DB 실습부터 확인하세요.
[추가 환경 설정과 종료](03-services.md#8단계-모의-파트너-실습).


## 9단계 정산 코드를 읽고 실행하기

업무 순서는 회사의 신청 → 잔고 예약 → 관리자 승인 → 금융기관 조회/전송 → 지급분 반영 → 대사입니다.
프로젝트 창에서 SettlementController → SettlementService → SettlementProcessor → SettlementWorker → SettlementHttpGateway 순서로 엽니다.
SettlementProcessor는 돈과 상태를 함께 바꾸는 곳, SettlementHttpGateway는 밖으로 통신하는 곳입니다.
외부 응답을 기다리는 동안 거래 엔진의 DB 트랜잭션을 열어 두지 않습니다.

1. 먼저 소스 dev/settlement/README.md의 자동 실습을 터미널에서 실행합니다. 별도 임시 DB를 사용합니다.
2. 직접 화면을 사용하려면 같은 안내의 HTTPS 모의 금융기관을 별도 터미널에서 실행합니다.
3. 기존 Spring Boot 실행 구성에 정산 API/작업자 환경 변수를 추가합니다. SYSTEM 주체와 청산/수수료 계정은 기존 DB에서 확인합니다.
4. VM options에 실습 신뢰 저장소를 지정합니다. 기본 JDK 인증서 파일을 직접 바꾸지 않습니다.
5. 앱 재시작 후 /admin/settlements/ui에서 계약을 설정하고, 회사의 신청 번호를 승인합니다.

API와 작업자는 기본 비활성입니다. 기존 개발 앱에 자동 적용된 것으로 생각하지 마세요.
정산 테스트를 IDE에서 개별 실행할 때도 테스트 전용 DB가 필요합니다. 개발 DB에 테스트 설정을 연결하지 않습니다.

## Ramp 모의 기관 추가

기존 Python 3의 표준 라이브러리(HTTPS·SQLite)를 사용합니다. 별도 pip 설치는 필요 없습니다. 모의 기관 기본 포트는 HTTPS 18448입니다. 기존 T+0 기관 포트와 다릅니다. 앱의 Ramp API·작업자는 기본적으로 꺼져 있습니다.

IntelliJ 실행 구성에는 RAMP_API_ENABLED, RAMP_WORKER_ENABLED, RAMP_PROVIDER_URL, RAMP_PROVIDER_KEY_ID, RAMP_PROVIDER_SECRET, RAMP_SYSTEM_ACTOR_ID를 준비하고 로컬 인증서 신뢰 설정을 적용합니다. 관리자에서 공급자 계정·모의 가격·수수료·원입금처·수취처를 설정합니다. 공급자 잔고가 없으면 견적을 수락할 수 없습니다.

[인증서 생성 → 기관 실행 → IDE 설정 → 계약/키 → 견적 수락 → 종료 명령](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ramp/README.md)을 순서대로 따르세요. 기관 종료 전 앱 작업자를 먼저 멈춥니다. 재시작 실습에서는 기관 SQLite 파일을 보존합니다. 인증서·비밀값·실행 DB는 커밋하지 않습니다. 신규 IDE 설치나 실제 금융기관 연결을 이번 기능 검증에 포함하지 않습니다.


## 모의 심사 기능 실행 옵션
추가 설치 도구는 없습니다. 앱 환경 변수 COMPLIANCE_ENABLED=true로 켜며 기본 false입니다. 모든 금융 처리 앱에 동일하게 적용하고 재시작합니다. DB 풀은 별도 심사 트랜잭션을 위한 여유 연결이 필요하므로 1로 설정하지 않습니다. `/admin/compliance`에서 서로 다른 두 관리자가 자료 준비와 승인을 수행합니다. [상세 순서](../performance-ha/vasp-security.md)를 참고하세요. 실제 개인정보·개인키를 입력하지 않습니다.


## 출금 허용 주소와 OTP
추가 서버 설치는 없습니다. 소스 루트에서 `python3 dev/withdrawal-security/configure.py`를 실행하면 Git 제외 경로에 로컬 암호화 키와 활성화 설정이 생깁니다. `dev/start.sh`의 다음 실행부터 읽습니다. IntelliJ 직접 실행은 같은 파일의 값을 환경 변수에 설정합니다. 키는 재시작할 때 새로 만들지 않습니다. [쉬운 설정·사용 순서](../performance-ha/withdrawal-address-security.md)를 참고하세요. 기존 실행 앱은 자동 전환되지 않습니다.

기존 인증 서버에서는 `python3 dev/customer_web_setup.py`로 OTP 등록에 필요한 실제 로그인 시각 전달 설정을 갱신하고 다시 로그인합니다. 서버가 잠시 재시작되지만 기존 계정은 유지됩니다. 실행 앱 검사는 `python3 dev/withdrawal-security/live_smoke.py`이며 seller 모의 계정에 OTP가 등록된 상태로 남습니다. [사용 순서와 비밀 파일 보관](../performance-ha/withdrawal-address-security.md)을 확인하세요.
