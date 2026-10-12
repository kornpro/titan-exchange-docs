# 로컬에서 업무 흐름 전체 실행하기

목적은 만든 코드를 사람이 직접 확인할 수 있는 개발 환경을 제공하는 것입니다. 운영 Java 코드에 인증 우회나 테스트 전용 고객 API를 추가하지 않고 실제 HTTPS·JWT·OIDC·DB·알림 전송을 연결합니다.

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

buyer는 TQUOTE 1,000,000, seller는 TBASE 10,000으로 시작합니다. 테스트 시장은 TBASE-TQUOTE, 수수료는 0입니다. operator는 OPERATOR 권한으로 관리자를 사용합니다. 실물 자산이나 실제 고객은 없습니다. 시작 잔고 직접 등록은 실습 준비이며 입금 원장 기능이 아닙니다.

비밀번호는 최초 실행 때 무작위로 생성되어 소스의 `dev/runtime/access.json`에 저장됩니다. 이 디렉터리는 Git에서 제외됩니다. 관리자 주소에서 operator로 로그인하면 인증 서버를 거쳐 세션이 생성됩니다. 운영 인증 공급자 선정과는 별도입니다.

자동 실습은 다음을 확인합니다.

1. 실제 발급 토큰으로 고객 인증, 변조된 JWT 거절, 관리자 OIDC 로그인.
2. 고객 A 매수 → 고객 B 매도 → 체결 → 양측 잔고 증감 → 원장 합계 0.
3. 다른 고객의 주문 상세 조회 차단.
4. 수신기를 실패 모드로 전환 → 알림 FAILED → 관리자 사유·CSRF 폼으로 재예약 → 발송 성공.
5. 두 시도의 전달 키가 같고 실행 UUID는 다른지 확인. 과거 요청 재전송과 수신 키 중복에 의한 추가 처리를 차단.
6. 관리자 시장 중지 → 신규 주문 거절 → 재개 → 감사 기록 확인.

실습은 가상 잔고를 실제로 변경하고 주문·체결·감사 이력을 남깁니다. 반복 실행은 매번 새 요청 ID를 사용하며 시작과 종료 잔고의 차이를 비교합니다. 성공하면 미체결 실습 주문을 취소하고 시장을 재개합니다. 도중에 비정상 종료하면 남은 주문·실패 알림을 관리자 화면에서 확인해야 합니다. 여러 실습을 동시에 실행하지 않습니다.

결과의 주문 ID·알림 ID·UUID는 `dev/runtime/smoke-result.json`에 기록합니다. 아직 Kibana가 연결되지는 않았으며 `app.log`의 root_uuid, uuid, parent_uuid, sequence를 사용해 흐름을 확인합니다. Elastic 수집은 다음 단계입니다.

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
