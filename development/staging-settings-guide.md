# 스테이징 실행 전 설정 검사

`dev/staging/check_settings.py`는 현재 프로세스에 전달된 환경 변수만 검사하는 독립 도구입니다. Python 3.9 이상과 표준 라이브러리만 사용합니다. Java 애플리케이션·DB·인증 서버를 시작하거나 접속하지 않으며 파일을 수정하지 않습니다.

## 실행

배포 실행 환경의 비밀 관리 기능으로 환경 변수를 공급한 뒤 소스 저장소 루트에서 실행합니다.

```sh
python3 dev/staging/check_settings.py
```

명령 인수와 .env 파일 읽기는 지원하지 않습니다. 비밀값을 명령줄에 붙이거나 셸 기록에 남기지 않습니다. [환경 준비 양식](staging-environment-template.txt)은 기록용 문서이며 실행 가능한 환경 파일이 아닙니다. 검사 프로세스와 실제 앱에 같은 환경 변수를 공급하는 책임은 배포 실행 환경에 있습니다.

종료 코드는 0이면 설정 검사 통과, 1이면 설정 오류, 2이면 지원하지 않는 명령 인수입니다. 출력은 JSON이며 설정 이름과 고정된 오류 설명만 담습니다. 입력값·URL 원문·파서 예외·토큰·비밀번호·알 수 없는 환경 변수 이름은 출력하지 않습니다.

```json
{
  "settings_status": "PASS",
  "scope": "PROCESS_ENVIRONMENT_ONLY",
  "connection_status": "NOT_TESTED",
  "deployment_approval": "NOT_ASSESSED",
  "errors": []
}
```

설정이 모두 맞아도 실제 연결과 배포 승인은 미검증 상태입니다. 모든 기능을 false로 지정한 준비 환경도 PASS일 수 있으며 그 상태의 거래 readiness는 성공하지 않습니다.

## 검사 계약

| 대상 | 규칙 |
|---|---|
| 기능 선택 | CUSTOMER_API_ENABLED, ADMIN_ENABLED, TRADING_ENGINE_ENABLED, OUTBOX_ENABLED, OPERATIONAL_ALERTS_ENABLED, RECONCILIATION_ENABLED, TRANSFER_RECONCILIATION_ENABLED, DEPOSIT_SIMULATOR_ENABLED, WITHDRAWAL_SIMULATOR_ENABLED 모두 소문자 true/false 명시 |
| 모의 기능 | 두 SIMULATOR_ENABLED는 false. 모의 시험은 기존 로컬 실습에서 수행 |
| DB | DB_USER·DB_PASSWORD 필수. DB_URL은 단일 호스트 jdbc:postgresql:// 주소·DB 이름·sslmode=verify-full 필수. query는 sslmode와 sslrootcert만 지원. 사용자 정보·fragment·다중 호스트는 지원하지 않음 |
| 서버 | SERVER_ADDRESS 필수값 존재 확인, SERVER_PORT 1~65535 |
| 고객 API 활성 | JWT_ISSUER·JWT_JWK_SET_URI HTTPS 형식, JWT_AUDIENCE 필수 |
| 관리자 활성 | ADMIN_OIDC_ISSUER HTTPS 형식, ADMIN_OIDC_CLIENT_ID·ADMIN_OIDC_CLIENT_SECRET 필수 |
| 거래 활성 | TITAN_TRADING_FEE_ACCOUNT_ID는 하이픈 UUID. 큐 용량·응답 대기는 양수 int 범위 |
| Outbox 활성 | OUTBOX_ORDER_RESULT_URL HTTPS, OUTBOX_BEARER_TOKEN 필수, OUTBOX_WORKERS 1~8 |
| 경보 활성 | OPERATIONAL_ALERTS_URL HTTPS, OPERATIONAL_ALERTS_BEARER_TOKEN 필수, RECONCILIATION_STALE_SECONDS 60 이상 int 범위 |
| 잔고 정기 대사 활성 | RECONCILIATION_INTERVAL_SECONDS 60 이상 int 범위, RECONCILIATION_ITEMS_PER_TICK 1~1000 |

HTTPS 주소는 사용자 정보·fragment·공백·역슬래시·잘못된 포트와 percent escape를 거절합니다. issuer는 query도 거절합니다. 주소를 보정해서 전달하지 않습니다. 빈 값과 미정·TODO·TBD·changeme·change-me·<required> 같은 명시적인 미완성 표식을 거절하지만 모든 임시값이나 가짜 비밀값을 식별할 수는 없습니다.

수치 설정을 생략하면 application.yml의 현재 기본값(큐 1000, 응답 대기 2000ms, Outbox 2, 정기 대사 3600초/50개, 정체 300초)을 검사에 사용합니다. 서버 포트와 기능 선택은 기본값에 기대지 않고 명시합니다. 비활성 기능의 부가 설정은 검사하지 않습니다.

이 계약은 기존 Java 설정 검사의 복사본이 아닙니다. 기존 앱은 발송 토큰을 선택값으로 받지만 이 스테이징 계약은 인증된 수신처를 전제로 필수로 요구합니다. TLS 검증 모드·모의 기능 비활성·명시적 스위치 역시 이 도구의 추가 정책입니다. JDBC 다중 호스트나 별도 인증 방식이 필요하면 계약부터 확장합니다.

## 확인하지 않는 것

- DB 로그인·TLS 인증서·CA 파일 존재·DB 역할·수수료 계정 실재 여부
- DNS, HTTPS 접속, 토큰 유효성, OIDC callback 등록·관리자 권한
- 서버 바인딩 가능 여부·방화벽·프록시 전달 헤더·종료 유예 시간
- 실제 Spring 최종 설정, JVM 인수, 외부 설정 파일, 배포 시스템의 후속 덮어쓰기
- 주문·원장 정합성, 알림 왕복·중복 제거, 실제 입출금, RPO/RTO

별도 SPRING_* 환경 변수 및 알려진 수수료 계정 이외 TITAN_* 환경 변수가 있으면 지원하지 않는 설정 소스로 거절합니다. 이는 모든 설정 덮어쓰기를 탐지한다는 뜻이 아닙니다. 이 도구는 실행을 강제 차단하는 Java 시작 검사도 아닙니다. 이후 배포 절차에서 종료 코드를 확인하고 실제 앱 설정·연결 시험과 결합해야 합니다.

## 검증과 다음 단계

가짜 값으로 필수값 누락, 모든 기능 의존값, 모의 기능 거절, URL/TLS 규칙, 숫자·UUID 범위, 지원하지 않는 설정 소스, 실제 CLI 종료 코드와 stdout/stderr 비밀값 비노출을 검사합니다.

```sh
python3 -m unittest discover -s dev/staging -p 'test_*.py'
```

11개 테스트가 통과했습니다. 기존 배포 검토 도구 14개도 통과했습니다. CI에 새 검사 도구 테스트를 추가했습니다. Java·SQL은 변경하지 않아 DB 회귀나 실제 환경 연결은 이번에 실행하지 않았습니다.

다음 단계는 DB·HTTPS 연결 준비입니다. 단일 프로세스의 환경 검사 뒤에 실제 앱의 설정 적용과 TLS·readiness를 확인할 수 있는 격리 스테이징 실행 절차를 마련합니다. 실제 외부 대상이 정해지기 전에는 가짜 대상의 형식 검사 통과를 연결 성공으로 기록하지 않습니다.
