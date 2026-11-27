# 4. 매일 사용, 종료, 문제 해결

[전체 목차](README.md)

## 1. 아침에 켜는 순서

1. Docker Desktop을 실행합니다.
2. 소스 폴더에서 `./dev/env.sh up --profile full`을 실행합니다.
3. 준비 완료 후 입력창이 돌아오면 고객·관리자 화면을 엽니다. 터미널을 닫아도 앱은 유지됩니다.
4. 상태는 `./dev/env.sh status --profile full`, 연결 검사는 `./dev/env.sh verify --profile full`입니다.

앱이 이미 실행 중이면 중복 시작을 거절합니다. Docker 서버와 Java 앱은 서로 다른 프로그램입니다. 시작·빌드 실패는 `dev/runtime/environment.log`, 업무 오류는 `dev/runtime/app.log`를 읽으세요. 시작 확인 중 Ctrl+C는 대기만 끝내며 앱 종료 명령이 아닙니다.

## 2. 저녁에 끄는 순서 — 데이터 유지

```sh
./dev/env.sh stop --profile full
```

앱과 분석 작업자를 먼저 정상 종료하고 이 개발 환경의 컨테이너를 중지합니다. DB·로그·비밀번호는 보존합니다. 다시 켤 때 같은 up 명령을 사용합니다.

별도로 실행한 Bitcoin 노드는 `python3 dev/bitcoin_regtest.py stop`으로 종료합니다. 개별 `start.sh`/IDE 디버깅은 실행한 터미널이나 IDE에서 종료하는 기존 방식을 사용합니다. 통합 실행기는 다른 프로젝트나 별도 실습 프로세스를 찾아서 죽이지 않습니다.

시작 중에는 Docker 준비가 끝나야 제어 소켓을 사용할 수 있습니다. 이때 stop이 아직 준비 중이라고 안내하면 environment.log를 확인하고 준비 후 다시 실행하세요. 준비 확인은 최대15분 기다린 뒤 끝나지만 백그라운드 작업을 강제 종료하지 않습니다. OS 부팅 시 자동 실행이나 장애 자동 재시작은 이번 기능이 아닙니다.

`dev/runtime`은 비밀번호·인증서·실행 기록을 보관하므로 캐시처럼 지우지 마세요.

## 3. 포트 지도

| 프로그램 | Mac에서 접속 | 성격 |
|---|---|---|
| Titan | HTTPS 18443 | 고객·관리자·API |
| Keycloak | HTTPS 18444 | 인증 |
| Python 수신기 | HTTPS 18445 | 개발 알림 수신 |
| PostgreSQL 통합 | TCP 55439 | titan_demo DB |
| Kibana | HTTP 15601 | 로그 화면 |
| Elasticsearch | HTTP 19200 | 로그 검색 API |
| Logstash 상태 | HTTP 19600 | localhost 전용 상태 API, 입력 5044는 Docker 내부 |
| Bitcoin | HTTP RPC 18453 | 로컬 regtest, 인증 쿠키 사용 |
| 디버거 | TCP 5005 | 디버깅 때만 localhost |
| PostgreSQL 최소 환경 | TCP 5432 | 별도 루트 compose.yml |

Filebeat는 브라우저 화면이 없습니다. 시작되지 않았다고 새 브라우저 주소를 찾을 필요가 없습니다.

## 4. 증상별로 처음 확인할 곳

| 증상 | 뜻·확인 순서 |
|---|---|
| `Set JAVA_HOME to JDK 25` | `java_home -v 25`로 경로 설정. IDE SDK와 터미널은 따로 확인 |
| `invalid source release: 25` | Gradle JVM·JAVA_HOME·Project SDK가 다른 Java인지 확인 |
| Gradle 다운로드 실패 | 인터넷·프록시·인증서·디스크·오프라인 모드 확인. 검증을 끄거나 버전을 임의 변경하지 않음 |
| `docker: command not found` | Docker Desktop의 CLI 설치·PATH 확인, 터미널 재실행 |
| Docker daemon 연결 실패 | Docker Desktop 엔진이 켜졌는지 확인 |
| `unknown option -addext` | OpenSSL 3가 PATH 앞에 있는지 확인 |
| `Address already in use` | 아래 포트 확인. 다른 프로세스를 무작정 종료하지 않음 |
| `Connection refused` | 프로그램 미실행 또는 시작 실패. app.log·Compose 상태 확인 |
| `requires TLS` | 18443은 https로 접속 |
| 인증서 경고 | 주소·인증서·만료 확인. 해당 사이트 신뢰 문제와 앱 장애를 구분 |
| Keycloak `invalid_redirect_uri` | 정확한 localhost 주소인지, 기존 realm 고객 설정이 있는지 확인 |
| 고객 화면 403 | 계정·권한·로그인 갱신 확인. CSRF를 끄지 않음 |
| DB 비밀번호 오류 | 통합/최소 DB 혼동, 기존 volume과 access.json 불일치 확인 |
| Kibana 검색 결과 없음 | 시간 범위 → 데이터 보기 → 앱 로그 존재 → Filebeat·Logstash 상태·PQ/DLQ 순서 |
| Kibana not ready 또는 종료 코드 137 | Docker 메모리·컨테이너 로그·서비스 상태 확인 |
| Bitcoin 체크섬 오류 | 공식 파일·30.2 ARM64 파일명·다운로드 완료 여부 확인 |
| Bitcoin 쿠키 파일 없음 | 노드가 먼저 켜졌는지, 프로젝트 경로가 맞는지 확인 |
| 지갑 `BASELINE_REQUIRED` | 설치 실패 아님. 근거 있는 시작 자금 입력 전 상태 |
| 출금이 승인 뒤 대기 | 작업자 옵션·노드·블록 확인·미정산 출금 확인. 새 출금을 중복 생성하지 않음 |
| 디버거가 연결 안 됨 | 일반 실행이 아닌 JDWP 실행인지, localhost:5005인지 확인 |

포트 점유를 읽기 전용으로 확인하는 예입니다.

```sh
lsof -nP -iTCP:18443 -sTCP:LISTEN
lsof -nP -iTCP:18445 -sTCP:LISTEN
```

통합 실행은 `./dev/env.sh stop --profile full`로, 직접 실행/디버깅은 해당 창의 Ctrl+C나 IDE 종료로 정상 종료합니다. 모르는 프로세스에 `kill -9`를 일괄 사용하지 않습니다.

## 5. 어떤 로그를 보나요?

```sh
tail -n 80 dev/runtime/app.log
tail -n 80 dev/runtime/receiver.log
./dev/services.sh logs --tail=80 postgres keycloak
./dev/observability/services.sh logs --tail=80 elasticsearch kibana logstash filebeat
```

앞의 두 파일은 앱·수신기 로그, 뒤는 Docker 서비스 로그입니다. 오류 시각·예외 종류·UUID 중심으로 확인하고 외부 공유 전 민감한 값을 제거합니다. `access.json`, `app.env`, `compose.env`, 인증 쿠키·개인키는 진단한다고 통째로 출력하지 않습니다.

## 6. 30일 뒤 인증서가 만료되었을 때

프로젝트 루트에서 앱·수신기를 종료하고 `./dev/services.sh stop`으로 DB·Keycloak도 종료합니다. 인증서 폴더만 보관용으로 옮깁니다. 이 백업에도 개인키가 있으므로 공유하지 않습니다.

```sh
mv dev/runtime/certs "dev/runtime/certs-backup-$(date +%Y%m%d-%H%M%S)"
./dev/start.sh
```

새 certs 폴더와 인증서·server.p12·trust.p12가 함께 만들어집니다. access.json, DB volume, Bitcoin 지갑은 그대로 둡니다. 새 인증서의 이름·만료·지문을 확인하고 브라우저에서 해당 개발 사이트를 다시 확인합니다. 시스템 전역 인증서를 지우거나 검증을 해제하지 않습니다.

## 7. 코드와 문서 변경을 저장하는 방법

소스는 루트, 문서는 하위의 독립 저장소입니다. 같은 브랜치인지 먼저 확인합니다.

```sh
git status --short --branch
git -C titan-exchange-docs status --short --branch
```

변경한 파일만 검토해서 각각 커밋·푸시합니다. `dev/runtime`, `.idea`, 개인 경로·비밀번호가 들어간 실행 설정은 커밋하지 않습니다. 문서를 수정하면 해당 학습 텍스트도 갱신합니다.

이 환경 안내를 수정했다면 문서 저장소 루트에서 실행합니다.

```sh
python3 development/environment/export_text.py
python3 development/environment/export_text.py --check
```

## 8. 정상 준비 확인표

- Java와 javac가 25이며 IntelliJ SDK·Gradle JVM도 일치한다.
- Gradle Wrapper로 빌드가 성공한다.
- Docker Client·Server와 Compose가 확인된다.
- 고객 `/trade`, 관리자 `/admin` 로그인 흐름이 열린다.
- 통합 DB 이름과 포트가 `titan_demo`·55439임을 안다.
- Kibana를 켠 경우 데이터 보기와 실행 시각의 로그를 찾는다.
- Bitcoin을 켠 경우 chain이 regtest이며 실제 자산이 아님을 안다.
- 앱·Docker·Bitcoin의 종료 방법이 다름을 안다.

이 표는 따라 할 확인 목록이며 이번 문서 작성에서 모든 항목을 새 컴퓨터로 실연했다는 기록은 아닙니다.
