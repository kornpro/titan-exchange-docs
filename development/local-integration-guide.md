# 개발 환경 통합 — 실행과 로그인 빠른 안내

최종 갱신: 2026-10-30. **처음 설치하는 경우 [IntelliJ 기준 전체 설치 안내](environment/README.md)부터 읽으세요.** Java·Docker·보조 도구 설치, 프로젝트 열기, SDK·Gradle 설정, 서비스별 실행, 디버깅과 문제 해결을 한 순서로 모았습니다. [교육 텍스트](../learning/local-development-environment.txt)도 제공합니다.

## 이미 도구가 준비되었다면

Docker Desktop을 켜고 소스 프로젝트 루트의 터미널에서 실행합니다.

```sh
export JAVA_HOME="$(/usr/libexec/java_home -v 25)"
./dev/start.sh
```

JDK 25, Docker Compose, Python 3, 인증서 생성용 OpenSSL이 필요합니다. 설치와 PATH는 [도구 설치](environment/01-install.md)를 따릅니다. Gradle 캐시 안의 특정 사용자 JDK 경로를 복사하지 않습니다.

준비 완료 메시지가 나오면 아래 주소로 접속합니다. 실행 창은 계속 열어 둡니다. 이미 앱이 실행 중이면 중복 시작하지 않습니다.

| 화면 | 주소 | 계정 |
|---|---|---|
| 고객 거래 | https://localhost:18443/trade | buyer / seller |
| 고객 입출금 | https://localhost:18443/trade/transfers | buyer / seller |
| 관리자 | https://localhost:18443/admin | operator |

비밀번호는 로컬 `dev/runtime/access.json`에서 계정 이름과 같은 항목을 확인합니다. 앱 로그인에서 인증 서버 `https://localhost:18444`로 이동했다 돌아오는 것이 정상입니다. 고객 화면은 이미 구현되어 있습니다.

## 주소와 인증서

18443은 **HTTPS**입니다. `http://localhost:18443`은 TLS 오류를 냅니다. 자체 서명 localhost 인증서이므로 브라우저 경고가 생길 수 있습니다. 해당 개발 주소와 인증서를 확인한 뒤 브라우저가 제공하는 사이트별 절차를 사용합니다. 인증서 검증을 전역으로 끄지 않습니다. 경고와 서버 미실행은 다른 문제입니다.

```sh
curl --cacert dev/runtime/certs/localhost.crt https://localhost:18443/actuator/health/readiness
```

상세한 [인증서 확인](environment/03-services.md)과 [만료 시 갱신·오류 해결](environment/04-troubleshooting.md)을 참고합니다.

## 어떤 일이 자동으로 준비되나요?

개발 비밀번호·인증서 → Docker DB·Keycloak → Gradle 빌드 → Flyway와 파티션 → 로컬 초기 데이터·개시 원장 → 실제 거래 앱·수신기 순서입니다. 준비용 앱은 한 번 종료하고 다시 켜며, 기존 잔고를 초기화하지 않습니다.

현재 Java 앱과 Python 수신기는 Mac 프로세스, PostgreSQL과 Keycloak은 Docker 컨테이너입니다. 통합 DB는 `titan_demo`·포트 55439입니다. 루트 compose.yml의 최소 API DB `titan`·5432와 섞지 않습니다.

## 선택적으로 추가하기

- [Kibana·Elasticsearch·Filebeat](environment/03-services.md): 기본 앱 다음에 `./dev/observability/start.sh` 실행.
- [Bitcoin Core regtest 설치·연결](environment/03-services.md): ARM64 Mac 전용 도구, 입출금·정기 지갑 점검은 옵션으로 활성화.
- [IntelliJ 디버깅](environment/02-intellij.md): 기본 통합 실행 성공 후 별도 JVM에 연결.
- [시작 자금 입력](bitcoin-opening-guide.md): 근거가 있을 때만 관리자에서 기록. 미설정 상태는 설치 오류가 아님.

오래된 Keycloak에 고객 클라이언트·권한을 보완하는 도구는 `dev/customer_web_setup.py`입니다. 새 설치에서는 필요 없으며 기존 환경에서는 인증 서버를 잠시 재시작합니다. 플랫폼·경로 제한은 전체 설치 안내에서 확인합니다.

## 거래 실습과 종료

`python3 dev/smoke.py`는 실제 개발 주문·체결·관리자 조치를 만듭니다. 설치 상태만 읽는 검사가 아닙니다. 결과는 `dev/runtime/smoke-result.json`입니다. 실행 조건과 로그 검색은 [서비스 안내](environment/03-services.md)를 따릅니다.

앱 실행 창에서 Ctrl+C를 누르면 앱·수신기가 종료됩니다. DB·인증 서버는 `./dev/services.sh stop`, 로그 서버는 `./dev/observability/services.sh stop`, 사용한 Bitcoin 노드는 `python3 dev/bitcoin_regtest.py stop`으로 별도 종료합니다. volume이나 runtime 폴더를 삭제하지 않습니다.

## 검증 기록을 읽는 방법

과거 로컬 통합 검증은 실제 OIDC·HTTPS·DB·HTTP 알림 흐름을 대상으로 했습니다. 브라우저 인증서 신뢰와 전체 기능의 운영 검증은 별개입니다. 현재 범위는 [v1 안내](v1-overview.md)와 개별 기능 문서의 날짜별 기록을 따릅니다. 2026-10-30 이번 보완은 문서·설정 대조와 링크·텍스트 확인이며, 새 컴퓨터 설치나 전체 앱 실행을 다시 검증한 기록은 아닙니다.

### 이전 실행 증거 보존

초기 통합 검증 소스 `986f751`에서 PostgreSQL 18.1·Keycloak 26.8.0의 HTTPS 실습과 재시작 후 거래 보존을 확인한 기록입니다. 현재 추가 기능 전체에 대한 새 검증 결과로 해석하지 않습니다.

- [당시 Java·PostgreSQL 검증](https://github.com/kornpro/titan-exchange/actions/runs/38196985028)
- [당시 인증·업무 통합 검증](https://github.com/kornpro/titan-exchange/actions/runs/38196985031)

2026-10-12에는 인증서를 명시한 HTTPS 요청에서 앱 UP·관리자 로그인 200·인증 서버 설정 200을 확인했고, 내장 브라우저는 인증서 신뢰 경고로 중단되었습니다. 자동 요청 성공과 브라우저 신뢰 설정을 구분하는 과거 사례입니다.
