# 개발 환경 통합 — 처음 실행하고 관리자 화면에 로그인하기

프로그램이 무엇을 하는지부터 알고 싶다면 [아주 쉬운 전체 설명](../learning/start-here.txt)을 읽으세요. 시작 자금은 앱 실행 후 [관리자 입력 안내](bitcoin-opening-guide.md)를 따라 근거가 있을 때만 기록합니다.


이 문서는 **프로그램을 켜고, 로그인하고, 거래 흐름을 확인하는 순서**로 설명합니다. 우선 1~4번을 따라 하면 관리자 화면에 들어갈 수 있습니다. 코드 구조와 내부 동작은 뒤에서 설명합니다.

## 1. 지금 관리자 화면만 열고 싶다면

**정확한 주소: [https://localhost:18443/admin](https://localhost:18443/admin)**

주소 앞의 `https://`까지 입력하세요. `http://localhost:18443/admin`은 동작하지 않습니다. 18443번은 암호화된 HTTPS 연결만 받습니다. 현재 HTTP를 HTTPS로 자동 전환하는 기능은 없습니다.

2026-10-12 접속 점검에서 거래 서버의 상태는 UP, 관리자 로그인 페이지와 인증 서버는 각각 HTTP 응답 코드 200으로 확인했습니다. 이는 점검 당시 상태이며 컴퓨터를 재시작하거나 실행 프로세스를 종료하면 다시 시작해야 합니다.

| 보이는 화면·오류 | 뜻 | 해야 할 일 |
|---|---|---|
| `This combination of host and port requires TLS` | HTTP로 HTTPS 전용 포트에 접속함 | 주소를 **https://localhost:18443/admin**으로 변경 |
| `ERR_CERT_AUTHORITY_INVALID`, 연결이 비공개가 아님 | 서버의 개발용 인증서를 브라우저가 아직 신뢰하지 않음 | 아래 ‘인증서 경고’ 안내 확인 |
| `ERR_CONNECTION_REFUSED`, 연결 거부 | 해당 주소·포트에 서버가 없거나 실행이 끝남 | 3번의 시작 방법 확인 |
| 관리자 로그인 / 인증 서버로 이동 버튼 | 관리자 로그인 페이지까지 접속 성공 | 2번의 로그인 순서 진행 |

### 인증서 경고는 서버가 꺼졌다는 뜻이 아닙니다

개발 환경은 이 컴퓨터에서 만든 localhost 전용 인증서를 사용합니다. 자동 실습 도구는 이 인증서를 알고 있지만 브라우저에는 자동 등록하지 않았습니다. 따라서 **자동 실습 성공과 브라우저 접속 성공은 별개**입니다.

내장 브라우저에서 인증서 오류만 표시되고 진행 방법이 없다면, Chrome 주소창에 위 HTTPS 주소를 직접 붙여 넣어 확인하세요. localhost는 이 프로그램이 실행 중인 컴퓨터를 뜻합니다. 다른 PC나 휴대전화의 localhost로는 이 Mac에 접속할 수 없습니다.

브라우저가 인증서 경고를 표시하면 사용자가 직접 확인해야 합니다. 주소가 이 실습의 `https://localhost:18443` 또는 로그인 과정의 `https://localhost:18444`인지, 인증서가 이 프로젝트에서 만든 것인지 확인한 뒤, 브라우저에서 제공하는 해당 사이트의 예외 진행 기능을 사용할 수 있습니다. 메뉴 이름과 제공 여부는 브라우저 설정에 따라 다릅니다. 진행 기능이 없다면 거기서 멈추고 오류 문구를 확인하세요. 브라우저 전체의 인증서 검증을 끄거나 우회 입력을 사용하지 않습니다.

인증서 파일은 소스 저장소의 `dev/runtime/certs/localhost.crt`입니다. 확인이 필요하면 프로젝트 루트에서 다음 명령으로 대상 이름과 유효기간·지문을 읽을 수 있습니다. 개인 키 파일은 열거나 공유할 필요가 없습니다.

```sh
openssl x509 -in dev/runtime/certs/localhost.crt -noout -subject -dates -fingerprint -sha256
```

## 2. 로그인하기

1. [관리자 화면](https://localhost:18443/admin)을 엽니다.
2. **인증 서버로 이동** 버튼을 누릅니다.
3. 주소가 `https://localhost:18444/realms/titan-demo/...`로 바뀝니다. 별도 인증 서버로 이동한 것이므로 정상입니다. 이 단계에서 인증서 경고가 한 번 더 나올 수 있습니다.
4. 사용자 이름에 **operator**를 입력합니다.
5. 아래 로컬 파일의 **operator 항목 값**을 비밀번호에 입력합니다.
6. 로그인하면 다시 18443번 관리자 화면으로 돌아오며 **개발 운영자**가 표시됩니다.

이 Mac의 비밀번호 파일:

```text
/Users/david/IdeaProjects/titanproject/dev/runtime/access.json
```

IntelliJ나 파일 편집기로 열고 `operator` 오른쪽 따옴표 안의 값만 복사하세요. `admin_client`, `database`, `receiver` 값은 로그인 비밀번호가 아닙니다. 실제 비밀번호를 문서나 Git, 대화에 붙여 넣지 않습니다.

| 계정 | 역할 | 사용 위치 |
|---|---|---|
| operator | 테스트 운영자 | 관리자 로그인 화면 |
| buyer | 가상 매수 고객 | 자동 실습의 고객 API |
| seller | 가상 매도 고객 | 자동 실습의 고객 API |

고객용 주문 웹 화면은 아직 없습니다. buyer와 seller의 주문은 4번 자동 실습이 고객 API를 호출해서 진행합니다. 관리자에는 operator로 로그인합니다.

## 3. 서버가 꺼져 있다면 시작하기

**이미 관리자 화면이 열리면 이 단계는 건너뛰세요.** 실행 중에 다시 시작하면 포트 사용 중 오류가 발생합니다.

먼저 Docker Desktop을 실행합니다. 서버를 켤 터미널 하나를 열고 프로젝트 폴더로 이동합니다. IntelliJ 하단 터미널을 사용해도 됩니다.

```sh
cd /Users/david/IdeaProjects/titanproject
```

이 환경에는 Java 25, Docker Compose, Python 3, OpenSSL이 필요합니다. 현재 이 Mac에서 확인한 JDK 위치를 사용하려면 다음과 같이 설정합니다. 다른 컴퓨터에서는 설치된 JDK 25 위치로 바꿉니다.

```sh
export JAVA_HOME="/Users/david/.gradle/jdks/eclipse_adoptium-25-aarch64-os_x.2/jdk-25.0.3+9/Contents/Home"
"$JAVA_HOME/bin/java" -version
./dev/start.sh
```

첫 실행은 DB와 인증 서버 이미지를 내려받고 프로그램을 빌드하므로 시간이 걸립니다. 아래 문구가 나올 때까지 기다립니다.

```text
개발 환경 준비 완료: https://localhost:18443/admin
```

이 터미널은 **서버를 실행하는 창**입니다. 준비 완료 후 입력이 돌아오지 않는 것은 정상입니다. 서버를 사용하는 동안 열어 두세요. 별도 터미널에서 다른 작업을 하면 됩니다.

스크립트는 DB·인증 서버 시작, 테이블 생성, 가상 계정·잔고 준비, 거래 앱·수신기 시작을 순서대로 수행합니다. 비밀번호 파일은 최초에 만들고 다음 실행에서도 유지합니다. 이미 존재하는 주문과 잔고를 초기화하지 않습니다.

## 4. 거래 한 사이클을 직접 확인하기

서버를 켜 둔 채 **두 번째 터미널**에서 실행합니다.

```sh
cd /Users/david/IdeaProjects/titanproject
python3 dev/smoke.py
```

이 스크립트는 읽기 전용 점검이 아닙니다. 가상 고객으로 주문을 넣고 체결·알림·관리자 작업을 실제 실행합니다. 실제 돈이나 외부 고객은 사용하지 않습니다.

| 순서 | 스크립트가 하는 일 | 확인하는 내용 |
|---|---|---|
| 1 | 고객 토큰 발급, 운영자 로그인 | 실제 인증 서버 연결과 잘못된 토큰 차단 |
| 2 | buyer 매수, seller 매도 | 체결·양측 잔고·원장·정상 알림 |
| 3 | 수신기를 일부러 실패시킴 | FAILED 알림 생성 |
| 4 | 운영자가 사유를 남기고 재시도 | 같은 전달 키·다른 실행 UUID로 성공, 중복 방지 |
| 5 | 시장 중지 후 다시 재개 | 중지 중 주문 차단과 감사 기록 |

각 단계에 `PASS:`가 나오고 마지막에 `검증 완료`가 나오면 성공입니다. 재시도한 알림은 성공 후 **실패 알림 목록에서 사라지는 것이 정상**입니다. 결과 파일의 알림 ID로 상세를 조회하면 이력을 볼 수 있습니다.

실습 후 확인할 파일:

| 파일 | 무엇을 볼 수 있나 |
|---|---|
| dev/runtime/smoke-result.json | 매수·매도 주문 ID, 재시도 알림 ID, UUID |
| dev/runtime/app.log | 거래 앱 실행 기록과 UUID별 로그 |
| dev/runtime/receiver.log | 테스트 수신기 실행 상태 |

관리자에서 ‘주문 찾기’에 결과 파일의 주문 ID를 넣어 보세요. ‘실패 알림’ 화면에서는 결과 파일의 알림 ID로 상세를 찾을 수 있습니다. ‘시장 보기’에서 TBASE-TQUOTE의 현재 상태도 확인할 수 있습니다. 메뉴별 실제 URL은 각각 `/admin/orders`, `/admin/outbox`, `/admin/markets`입니다.

실습을 반복하면 거래 이력이 추가됩니다. 동시에 여러 실습을 실행하지 않습니다. 도중에 실패하면 오류 이전 단계의 거래가 남을 수 있으므로 결과와 관리자 화면을 먼저 확인합니다.

## 5. 끄고 다시 켜기

직접 서버를 시작했던 첫 번째 터미널에서 **Ctrl+C**를 누르면 거래 앱과 수신기가 종료됩니다. DB와 인증 서버는 다음 명령으로 별도 종료합니다.

```sh
./dev/services.sh stop
```

다시 시작할 때는 프로젝트 폴더에서 JDK 설정을 확인한 뒤 `./dev/start.sh`를 실행합니다. 기존 계정·비밀번호·잔고·주문·체결은 남습니다. 종료를 위해 볼륨을 삭제하거나 `dev/runtime` 전체를 지울 필요는 없습니다.

## 6. 문제가 생겼을 때 확인 순서

주소 → 서버 상태 → 인증 서버 → 계정 순서로 확인하면 됩니다.

프로젝트 루트에서 실행하는 서버 상태 확인:

```sh
curl --cacert dev/runtime/certs/localhost.crt \
  https://localhost:18443/actuator/health
```

응답에 `"status":"UP"`이 있으면 거래 서버는 응답 중입니다. 브라우저에서만 안 된다면 HTTP/HTTPS 주소와 인증서 경고를 먼저 확인합니다. 이 명령은 지정한 개발 인증서로 검증하며 인증서 검증을 끄지 않습니다.

| 증상 | 확인과 조치 |
|---|---|
| `JAVA_HOME` 설정 오류 | 3번처럼 JDK 25 경로를 지정하고 버전 확인 |
| Docker daemon에 연결할 수 없음 | Docker Desktop이 실행 중인지 확인 |
| `Address already in use` | 이미 실행 중인지 관리자 URL부터 확인. 모르는 프로세스를 강제 종료하지 않음 |
| 로그인 버튼 뒤 18444에서 접속 실패 | `./dev/services.sh ps`로 Keycloak 실행 상태 확인. 인증서 오류인지 연결 거부인지 구분 |
| 로그인 비밀번호 오류 | access.json의 operator 값인지 확인. 다른 항목이나 과거 복사한 값을 사용하지 않음 |
| 403 접근 권한 없음 | buyer/seller가 아닌 operator로 로그인했는지 확인 |
| 시작 후 바로 종료됨 | `tail -n 60 dev/runtime/app.log`로 마지막 오류 확인 |
| 인증서 만료 오류 | 아래 인증서 갱신 절차 참고. HTTP로 바꿔서 해결할 수 없음 |
| 자동 실습 실패 | 마지막 PASS와 그 다음 오류를 확인. 전체 환경을 지우기 전에 해당 단계부터 점검 |

오류를 전달할 때는 **접속 주소, 오류 문구, 마지막 PASS 단계**면 충분합니다. 비밀번호·토큰·인증서 개인 키는 보내지 않습니다.

이후 내용은 구성이 궁금하거나 코드를 읽고 싶을 때 참고합니다.

## 구성과 실행 순서

| 구성 | 주소 또는 위치 | 역할 |
|---|---|---|
| 거래 애플리케이션 | https://localhost:18443 | 기존 Java 앱, 고객 API와 관리자 화면 |
| Keycloak 26.8.0 | https://localhost:18444 | 테스트 사용자 로그인, 토큰 발급, 공개 키 제공 |
| 알림 수신기 | https://localhost:18445 | 성공·실패 응답과 영속적인 중복 방지 실습 |
| PostgreSQL 18.1 | 127.0.0.1:55439 / titan_demo | 기존 DB와 분리한 개발 데이터 |
| 실행 기록 | dev/runtime/app.log | 기존 ECS JSON 로그 |

Java 25, Docker Compose, Python 3, OpenSSL이 필요합니다. Docker를 실행하고 JAVA_HOME을 설정한 다음 소스 저장소에서 `./dev/start.sh`를 실행합니다. 준비 완료 문구 이후 다른 터미널에서 `python3 dev/smoke.py`를 실행합니다.

실행 스크립트는 개발용 인증서·무작위 비밀번호 생성 → DB·Keycloak 시작 → Flyway 실행 → 월별 파티션과 초기 데이터 생성 → 거래 엔진·발송 작업자 시작 순서로 진행합니다. 최초 마이그레이션 중에는 고객·관리자·거래 엔진·발송을 비활성화합니다. 데이터 등록 전에 주문장을 복원하는 문제를 피하기 위해 초기 준비 앱을 종료하고 정상 앱을 시작합니다.

## 가상 사용자와 업무

buyer는 TQUOTE 1,000,000, seller는 TBASE 10,000으로 시작합니다. 테스트 시장은 TBASE-TQUOTE, 수수료는 0입니다. operator는 OPERATOR 권한으로 관리자를 사용합니다. 실물 자산이나 실제 고객은 없습니다. 시작 잔고를 준비한 뒤 고정된 초기 금액을 검증하여 개발 개시 원장을 기록합니다. 실제 입금 기능은 아닙니다. [개시 원장과 잔고 대사](balance-reconciliation-guide.md)를 참고하세요.

비밀번호는 최초 실행 때 무작위로 생성되어 소스의 `dev/runtime/access.json`에 저장됩니다. 이 디렉터리는 Git에서 제외됩니다. 관리자 주소에서 operator로 로그인하면 인증 서버를 거쳐 세션이 생성됩니다. 운영 인증 공급자 선정과는 별도입니다.

자동 실습은 다음을 확인합니다.

1. 실제 발급 토큰으로 고객 인증, 변조된 JWT 거절, 관리자 OIDC 로그인.
2. 고객 A 매수 → 고객 B 매도 → 체결 → 양측 잔고 증감 → 원장 합계 0.
3. 다른 고객의 주문 상세 조회 차단.
4. 수신기를 실패 모드로 전환 → 알림 FAILED → 관리자 사유·CSRF 폼으로 재예약 → 발송 성공.
5. 두 시도의 전달 키가 같고 실행 UUID는 다른지 확인. 과거 요청 재전송과 수신 키 중복에 의한 추가 처리를 차단.
6. 관리자 시장 중지 → 신규 주문 거절 → 재개 → 감사 기록 확인.

실습은 가상 잔고를 실제로 변경하고 주문·체결·감사 이력을 남깁니다. 반복 실행은 매번 새 요청 ID를 사용하며 시작과 종료 잔고의 차이를 비교합니다. 성공하면 미체결 실습 주문을 취소하고 시장을 재개합니다. 도중에 비정상 종료하면 남은 주문·실패 알림을 관리자 화면에서 확인해야 합니다. 여러 실습을 동시에 실행하지 않습니다.

결과의 주문 ID·알림 ID·UUID는 `dev/runtime/smoke-result.json`에 기록합니다. 이어서 [로컬 Kibana 안내](kibana-guide.md)에 따라 수집기를 켜면 root_uuid, uuid, parent_uuid, sequence로 흐름을 검색할 수 있습니다.

## 코드 읽는 순서

| 파일 | 읽을 내용 |
|---|---|
| dev/start.sh | 준비 → 데이터 등록 → 앱 실행·종료 |
| dev/prepare.py, prepare.sh | 계정·클라이언트 설정과 로컬 인증서 생성 |
| dev/compose.yml | 독립 DB와 인증 서버 |
| dev/seed.sql | 가상 사용자·자산·시장·잔고·권한 |
| dev/receiver.py | 요청 확인 → SQLite 중복 키 검사 → 저장 → 응답 |
| dev/smoke.py | 고객 요청과 관리자 폼을 순서대로 사용하는 실습 |

업무 코드는 계속 Java·MyBatis를 사용합니다. Python은 로컬 수신기와 실습 도구이며 애플리케이션 JAR에 포함되지 않습니다. 수신기는 SQLite 트랜잭션에 전달 키를 보관하므로 재시작 후에도 같은 키의 업무 처리를 반복하지 않습니다. 같은 키에 다른 본문은 409로 거절합니다. 이 수신기는 개발 예제이며 운영 파트너 서버가 아닙니다.

## 데이터·인증서 보존과 종료

Ctrl+C로 앱·수신기를 종료하고 `./dev/services.sh stop`으로 DB·인증 서버를 종료합니다. 재실행은 기존 데이터를 보존하고 잔고를 보충하거나 테이블을 비우지 않습니다. seed.sql은 titan_demo DB만 허용하며 다른 초기 데이터가 있으면 중단합니다.

인증서는 localhost 전용·30일 유효입니다. Java 프로세스에 전용 truststore를 지정하고 Python·curl에는 해당 인증서를 명시합니다. TLS 검증을 끄지 않으며 OS/JDK 전역 신뢰 저장소를 수정하지 않습니다. 브라우저에서 처음 접속할 때 로컬 인증서 경고가 표시될 수 있습니다. 해당 개발 주소와 인증서를 확인한 후 그 사이트에 한해 예외를 허용합니다.

인증서 만료 시 앱·수신기·Keycloak을 먼저 종료하고 dev/runtime/certs 디렉터리만 별도 백업한 뒤 새 인증서를 준비합니다. trust.p12와 server.p12도 함께 새로 생성해야 합니다. 비밀번호가 들어 있는 access.json과 DB 볼륨은 보존합니다.

Keycloak은 시작 시 이미 존재하는 realm을 다시 덮어쓰지 않습니다. realm 설정 변경이 필요하면 해당 개발 서버를 정지한 상태에서 명시적인 import를 수행합니다. 운영 시스템에 개발 realm이나 password grant 클라이언트를 복사하지 않습니다. 개발 스크립트의 password grant는 토큰을 자동으로 얻기 위한 실습 전용이며, 관리자 로그인은 실제 Authorization Code 흐름을 사용합니다.

Docker 다운로드가 기존 로그인 정보로 실패하면 Docker 로그인 상태를 확인하거나 별도의 Docker 설정 디렉터리로 공개 이미지를 다운로드합니다. 실행 스크립트는 사용자의 전역 Docker 자격 증명을 변경하지 않습니다.

## 공식 자료

- [Keycloak Docker 실행](https://www.keycloak.org/getting-started/getting-started-docker)
- [Keycloak realm 가져오기와 기존 realm 보존](https://www.keycloak.org/server/importExport)
- [TLS 인증서 설정](https://www.keycloak.org/server/enabletls)
- [기본 scope와 subject claim](https://www.keycloak.org/docs/26.5.7/server_admin/index.html)

## 검증 기록

소스 `986f751` 기준 로컬 PostgreSQL 18.1·Keycloak 26.8.0에서 실제 HTTPS 실습을 통과했습니다. 재시작 시 기존 주문 3건을 보존했고, 두 번째 실습도 통과했습니다. 기존 Java 단위·DB 통합 테스트 137개는 그대로 유지합니다.

- [Java·PostgreSQL 전체 검증](https://github.com/kornpro/titan-exchange/actions/runs/38196985028)
- [새 환경에서 실제 인증·업무 흐름 검증](https://github.com/kornpro/titan-exchange/actions/runs/38196985031)

자동 실습은 테스트 프레임워크의 가짜 인증을 사용하지 않고 실제 서명 토큰·OIDC 리다이렉트·CSRF 폼·HTTP 전송을 사용합니다. 브라우저의 시각적 배치, 운영 인증 서버, 운영 파트너 계약, 대용량 처리 성능은 별도 검증 대상입니다.

2026-10-12 접속 문제 추가 점검: HTTP 주소에서는 TLS 필요 오류가 표시되었고, 내장 브라우저의 HTTPS 접근은 ERR_CERT_AUTHORITY_INVALID로 차단되었습니다. 생성된 인증서를 명시한 HTTPS 요청에서는 상태 UP, 관리자 로그인 200, 인증 서버 설정 조회 200을 확인했습니다. 브라우저 경고 예외는 대신 승인하지 않았습니다.
