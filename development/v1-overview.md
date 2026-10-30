# Titan Exchange 학습·로컬 실습용 v1

설치·IDE 설정의 통합 진입점은 [IntelliJ 개발 환경 안내](environment/README.md)입니다.

기준일: 2026-10-29. 이 문서는 현재 범위의 기준입니다. 기능별 문서와 로드맵의 과거 “다음 작업”보다 이 문서를 먼저 확인합니다. v1은 학습 범위를 확정한 명칭입니다. 소프트웨어 버전은 `0.1.0-SNAPSHOT`이며 운영 출시나 Git 태그 생성 의미가 아닙니다.

처음 읽는다면 [아주 쉬운 전체 설명](../learning/start-here.txt)을 먼저 보세요. 이 문서는 완료 범위와 실행 순서를 찾는 목차로 사용합니다.

## 무엇을 완료했는가

| 영역 | 구현된 내용 | 완료 범위 |
|---|---|---|
| 거래 | 지정가 주문, 잔고 예약, 가격·접수 순서 매칭, 부분 체결, 수수료, 취소, 자기 체결 방지 | 로컬 현물 거래 |
| 저장·복구 | 잔고·원장·주문 결과의 트랜잭션, 요청 중복 방지, DB로 주문장 재구성 | 구현 및 개별 장애 시나리오 검증 |
| 고객 | 인증, 본인 주문·체결·잔고·입출금 조회, 거래 화면, 커서 페이징 | Thymeleaf 화면과 API |
| 관리자 | 로그인·권한, 시장 제어, 취소·출금 승인, 감사, 대사·조치 이력 | 로컬 인증 서버 연결 |
| 비동기 | Outbox 발송·재시도·만료 복구, 경보 저장과 발송 | 외부 수신처의 중복 방지 필요 |
| 로그 | UUID별 sequence, 자식 UUID와 부모·루트 관계, Kibana 검색 | 로컬 수집 구성 |
| 모의 입출금 | 입금 관찰·확정, 출금 신청·승인·전송·확정 | 모의 원천·수신처 |
| 실제 노드 입금 | Core RPC, 고객별 주소, 입금 수집·확인 횟수·원장 반영 | Bitcoin regtest / RBTC |
| 실제 노드 출금 | 서명 결과·txid 보관 후 전파, 동일 거래 재시도, 확인 후 정산 | Bitcoin regtest / RBTC |
| 지갑 회계 | 채굴 비용 원장·조회·대사, 지갑 잔고와 내부 원장 비교 | 전용 지갑과 명시적 개시 자금 기준 |
| 시작 자금 설정 | 관리자 금액·근거·이유 기록, 변경 이력·권한·중복 방지 | 재시작 없이 다음 점검에 반영 |
| 정기 지갑 점검 | 일정·이력 보관, 문제 상태별 경보 등록, 이력 커서 조회 | 기본 비활성, 로컬에서 활성화 검증 |
| 조회·복구 기반 | 파티션·인덱스, 대용량 조회 측정, JVM·DB 장애와 논리 복원 리허설 | 개별 문서의 조건 안에서 검증 |

**핵심 업무의 학습용 구현은 완료했습니다.** 작은 테스트나 기능을 계속 추가하는 것을 기본 다음 단계로 삼지 않습니다. 실제 운영 범위를 넓힐 때 아래 미완료 항목 중 목적에 필요한 것을 선택합니다.

## 기술 구성과 읽는 방법

- Java 25, Gradle Wrapper 9.1.0, Spring Boot 4.1.1, MyBatis 4.1.0, PostgreSQL 18.1. 실행 SQL은 소스의 Flyway V1~V27이 기준입니다.
- 화면은 Thymeleaf와 일반 JavaScript입니다. 시세는 폴링과 공유 캐시를 사용합니다.
- 주문은 제한된 메모리 큐와 단일 거래 스레드로 처리합니다. Kafka 기반이 아닙니다. 메모리 주문장은 DB에서 복구합니다.
- SQL과 저장 흐름을 명시합니다. 대용량 목록은 마지막으로 읽은 키를 넘기는 커서 방식이며 Spring Data Page에 의존하지 않습니다.
- 외부 HTTP 발송은 RestClient, Bitcoin RPC는 JDK HttpClient입니다. 작업자를 통한 비동기 실행과 HTTP 클라이언트의 호출 방식을 구분합니다.
- UUID 하나의 순서는 sequence로 읽습니다. 비동기 작업은 별도 UUID를 가지며 부모·루트로 연결합니다. 여러 병렬 실행에 하나의 전역 순서를 부여했다고 해석하지 않습니다.

소스의 `src/main/java/com/titanexchange`에서 다음 순서로 읽습니다.

| 읽을 위치 | 확인할 질문 |
|---|---|
| `trading/TradingEngine.java` | 요청을 어떻게 순서대로 처리하고 DB 결과와 주문장을 연결하는가? |
| `matching/MatchingEngine.java` | 어떤 주문과 얼마를 체결하는가? |
| `trading` 패키지와 Mapper SQL | 예약·정산·원장을 언제 함께 확정하는가? |
| `bitcoin/BitcoinAddressService.java`, `BitcoinDepositWorker.java` | 실제 주소와 입금 관측을 내부 거래로 어떻게 연결하는가? |
| `bitcoin/BitcoinWallet.java`, `BitcoinRpc.java` | 실제 노드 호출과 출금 처리를 어떻게 구분하는가? |
| `trading/BitcoinMiningFeeWriter.java` | 고객 수수료와 채굴 비용이 왜 별개인가? |
| `bitcoin/BitcoinWalletCheckService.java`, `BitcoinWalletCheckSchedule.java` | 읽기 전용 대사와 결과 저장·경보를 어떻게 나누는가? |
| `admin/AdminBitcoinWalletController.java` | 점검 이력을 50건씩 어떻게 이어 읽는가? |

이번 정리에서 관리자 이력 화면의 import, 페이지 크기 상수와 잘못된 커서 거절 분기를 명확히 했습니다. 페이지 크기와 조회 동작은 그대로입니다.

## 실행 순서

### 1. 기본 화면

소스 저장소 루트에서 JDK 25, Docker Compose, Python 3, OpenSSL을 준비합니다. JAVA_HOME은 설치한 JDK 25 경로로 설정합니다.

```sh
./dev/start.sh
```

이미 실행 중이면 다시 시작하지 않습니다. 이 스크립트가 로컬 DB·인증·TLS·수신기를 준비하고 앱을 실행합니다. 기존 데이터를 보존합니다. 생성된 계정 정보는 로컬 `dev/runtime/access.json`에서 확인하며 Git이나 대화에 붙이지 않습니다.

- 고객: https://localhost:18443/trade
- 입출금: https://localhost:18443/trade/transfers
- 관리자: https://localhost:18443/admin

18443은 HTTPS입니다. 자체 서명 인증서와 로그인 문제는 [로컬 통합 안내](local-integration-guide.md)를 따릅니다. 단순 `bootRun`의 8080 최소 API 구성과 화면 실습 환경은 다릅니다.

### 2. Bitcoin regtest를 포함할 때

실행 중인 앱은 먼저 해당 터미널에서 Ctrl+C로 종료합니다. 아래 환경변수를 설정한 터미널에서 앱을 시작합니다.

```sh
python3 dev/bitcoin_regtest.py start
export BITCOIN_REGTEST_ENABLED=true
export BITCOIN_DEPOSIT_COLLECTOR_ENABLED=true
export BITCOIN_WITHDRAWAL_ENABLED=true
export BITCOIN_WALLET_CHECK_ENABLED=true
export BITCOIN_RPC_COOKIE_FILE="$PWD/dev/runtime/bitcoin-regtest/regtest/.cookie"
./dev/start.sh
```

Core 30.2의 로컬 regtest 전용 구성입니다. 실제 자산을 보내는 환경이 아닙니다. 초기 노드 준비와 주소 발급은 [regtest 안내](bitcoin-regtest-guide.md), 블록 생성·입금은 [입금 안내](bitcoin-deposit-collection-guide.md), 승인 이후 서명·전파는 [출금 안내](bitcoin-withdrawal-guide.md)를 따릅니다. 위 명령만으로 입금·채굴·출금 승인이 자동 수행되지는 않습니다.

지갑 화면은 `/trade/bitcoin`, 대사는 `/admin/reconciliation/bitcoin-wallet`, 이력은 그 뒤에 `/history`를 붙입니다. 정기 점검 기본 간격은 300초입니다. **현재 로컬 지갑은 개시 자금 근거가 없어 BASELINE_REQUIRED입니다.** 이는 MATCH 검증 완료가 아닙니다. 차액에 맞춰 기준값을 임의 설정하지 않습니다. 근거를 확인한 뒤 [시작 자금 화면 안내](bitcoin-opening-guide.md)에 따라 기록합니다. 설정 기능은 구현되었으며 현재 지갑의 실제 근거를 확인해 입력하는 작업과 구분합니다.

### 3. 로그 확인

앱 실행 후 별도 터미널에서 실행합니다.

```sh
./dev/observability/start.sh
```

http://localhost:15601/app/discover 에서 Titan 로컬 거래 로그를 선택합니다. `uuid : "실행 UUID"`로 검색하고 sequence 오름차순으로 읽습니다. 관련 비동기 실행은 루트·부모 관계를 따라 찾습니다. 세부 필드와 검색 예는 [UUID/MDC 안내](../logging/uuid-mdc.md)를 따릅니다.

### 4. 종료

앱 터미널에서 Ctrl+C로 종료합니다. 필요하면 `./dev/services.sh stop`, `./dev/observability/services.sh stop`, `python3 dev/bitcoin_regtest.py stop`으로 나머지 서비스를 종료합니다. 데이터 삭제 명령은 필요하지 않습니다.

## 거래를 설명하는 한 흐름

1. 고객이 입금 주소를 받습니다. 외부 노드에서 입금이 관측되어도 즉시 사용 가능 잔고가 되지는 않습니다.
2. 확인 조건을 만족하면 내부 원장과 잔고에 반영합니다. 같은 입금을 다시 관측해도 중복 적립하지 않습니다.
3. 지정가 주문을 내면 필요한 잔고를 예약합니다. 주문 접수와 실제 체결은 다릅니다.
4. 반대 주문과 체결되면 자산·대금·수수료를 정산하고 원장을 남깁니다. 미체결 잔량은 주문장에 남습니다.
5. 알림은 Outbox에서 별도로 전송합니다. 응답이 사라지면 같은 업무 키로 재시도합니다.
6. 출금은 신청·승인 후 서명 결과를 먼저 저장하고 노드에 전파합니다. 전파 응답이 불확실해도 새 거래를 무작정 만들거나 예약금을 풀지 않습니다.
7. 확인 조건을 만족하면 출금을 정산합니다. 고객 수수료와 실제 채굴 비용은 별도 원장 항목입니다.
8. 대사는 주문·체결·잔고·원장 및 실제 지갑 관측값을 비교합니다. 불일치를 발견하는 것과 돈을 수정하는 것은 별도 업무입니다.

## 검증 범위

시작 자금 화면 추가: 단위 테스트 75개·빌드와 격리 DB/regtest 12개를 통과했습니다. 새 설정 화면의 실제 로컬 로그인·HTML도 확인했습니다. [시작 자금 안내](bitcoin-opening-guide.md)에 상세 범위가 있습니다. 아래 v1 정리의 74개 결과는 그 이전 기록입니다.

v1 정리에서 `./gradlew test bootJar --offline`을 실행해 단위 테스트 74개(실패·오류·건너뜀 0)와 빌드를 확인했습니다. 문서의 상대 링크와 변경 파일의 공백 오류도 확인했습니다. 금융 처리 동작은 변경하지 않았으므로 모든 장애·부하 실습을 다시 실행하지 않습니다.

직전 개발에서 단위 테스트 74개, 지갑 점검·일정·경보 관련 선택 DB 테스트 14개와 실제 로컬 OIDC/HTML 접근 검증을 통과했습니다. 이전 실제 regtest 출금·채굴 비용 관련 선택 테스트 30개는 [채굴 비용 안내](bitcoin-mining-fee-guide.md), 최근 점검 결과는 [정기 점검 안내](bitcoin-wallet-schedule-guide.md)에 조건을 기록했습니다. 이 숫자는 서로 겹칠 수 있어 합산하지 않습니다.

과거 강제 종료·DB 장애·대용량 측정은 [로드맵](roadmap.md)의 개별 결과를 참조합니다. 모든 조합을 현재 환경에서 재검증했다는 의미가 아니며, HTML 검증을 시각적 UI 검증으로 표현하지 않습니다.

## 무엇이 남았는가

| 구분 | 남은 작업 | 진행 조건 |
|---|---|---|
| 로컬 사용 | 현재 지갑의 준비 자금 근거 확인·입력 | 설정 화면은 구현 완료. 근거를 확보한 뒤 입력하고 대사 재확인 |
| 체인 복구 | 확정 후 재구성 감시·보류/복구 정책, 대규모 과거 입금 수집 | 자동 복구 업무 규칙을 먼저 결정 |
| 지갑 확장 | 동시 UTXO 예약, 일괄 출금, 수수료 인상/RBF, 과거 채굴 비용 보정 | 현재 단일 지갑의 출금 제약을 넘어설 필요가 있을 때 |
| 운영 지갑 | 운영 네트워크, 키 보관·서명 권한, HSM/다중 서명, 핫·콜드 지갑 | 실제 관리 주체와 자산 보호 설계 확정 |
| 운영 감시 | 장기 처리 지연·스케줄러 중단·DB 외부 생존 감시, 이력 보존 정책 | 운영 관측·보존 목표 확정 |
| 운영 배포 | 실제 인증·파트너·경보 수신처, 용량/SLO, 다중 인스턴스, PITR·재해 복구 | 운영 환경과 합격 기준 확정 |
| 제품 확장 | 시장가·고급 주문, WebSocket, 추가 체인, 고객 운영 업무 연결 | 별도 요구사항으로 선택 |

입금 재구성의 보류·검토 표시는 자동 환수·동결 완료가 아닙니다. 지갑 대사는 단일 전용 지갑의 합계 비교이며 모든 자산의 보유 증명은 아닙니다. 서명 보관·재전파는 구현되어 있으나 운영 키 관리 완료는 아닙니다. 경보 등록 완료도 실제 수신처 전달 완료와 다릅니다.

학습은 [78번 텍스트](../learning/exchange-backend-notes.txt)의 순서로 이어갑니다. 코드 구현 완료와 읽는 사람의 이해 완료를 구분합니다.
