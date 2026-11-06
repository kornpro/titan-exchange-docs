# 같은 주소로 계속 주문하기: 6단계 통합 구성

## 업무 예시부터

손님이 “100원에 한 개 사겠습니다”라고 주문했습니다. 그 순간 계산원이 멈췄습니다.
손님이 새 주문 번호로 다시 주문하면 두 번 살 수 있습니다. 그래서 **같은 번호로 결과를 확인**해야 합니다.
계산원만 교체해서는 부족합니다. 입구, 장부, 전광판, 결과 전달함까지 실제로 연결되어 있어야 합니다.

이번 구성은 예제 계산기가 아니라 Titan Exchange의 실제 실행 파일과 고객 주문 API를 사용합니다.
돈은 개발용 합성 자금이며 실제 코인이나 운영 계좌를 사용하지 않습니다.

## 용어를 네 개만 기억하세요

- VIP: 두 입구 중 현재 담당 입구가 들고 있는 하나의 주소입니다.
- Keepalived: 담당 입구가 사라지면 다른 입구로 그 주소를 옮기는 프로그램입니다.
- Sentinel: Redis의 새 담당자가 누구인지 앱에 알려주는 감시자입니다.
- fencing: 이전 담당자가 다시 나타나 돈을 바꾸지 못하게 확실히 차단하는 일입니다.

## 실제로 연결한 구조

```text
인증된 고객 주문 → 같은 VIP → HAProxy 2대 중 담당 입구
                              ↓ readiness가 준비된 앱만 선택
                     제품 앱 A / 제품 앱 B
                       ↓          ↓
                   PostgreSQL 주 → 동기 복제본
                       ↓
                   Outbox → Kafka 3대 → 실제 수신 처리
                       ↓                    ↓
                   조회 API ← Redis 주·복제본 + Sentinel 3대
```

두 앱이 동시에 돈을 변경하지 않습니다. DB 잠금과 담당 세대 번호로 한 앱만 거래를 맡습니다.
대기 앱은 기록을 복구한 뒤 준비 완료를 알립니다. HAProxy는 준비된 앱에만 주문을 보냅니다.
JWT 서명을 검증하며 공개키를 받는 HTTPS 인증서도 검증합니다.

## 고장을 순서대로 내면

1. 첫 매수 주문을 보내 실제 Kafka 수신까지 확인합니다.
2. VIP를 가진 프록시를 종료합니다. 주소를 바꾸지 않고 같은 주문 번호로 같은 결과를 받습니다.
3. 담당 앱을 종료합니다. 대기 앱이 매도 주문을 받아 첫 거래를 체결합니다.
4. 새 앱을 대기자로 보충합니다. 현재 담당자의 일을 빼앗지 않습니다.
5. Redis 주 노드를 종료합니다. 새 주 노드에서 캐시를 지우고 앱 조회로 다시 생성되는지 봅니다.
6. Kafka 두 대를 끕니다. 두 번째 매수는 DB에 남고 전달은 미완료로 남습니다.
7. 두 브로커를 복귀시키면 앱이 Outbox를 보내고 수신 완료를 기록합니다.
8. 옛 주 DB의 통신을 분리하고 컨테이너 제거를 확인한 뒤 대기 DB를 승격합니다.
9. 새 동기 복제본을 준비합니다. 기존 앱이 새 DB에 연결하고 두 번째 매도를 체결합니다.
10. 명령 5개(개시 원장 1 + 주문 4), 체결 2개, Kafka 수신 4개를 대조합니다.

매수자는 현금 1,000,000에서 999,800, 기초 자산 0에서 2가 됩니다.
매도자는 기초 자산 10,000에서 9,998, 현금 0에서 200이 됩니다.
두 사람의 예약 잔고는 0입니다. 원장 거래별·자산별 합계도 0이어야 합니다.
같은 주문 번호 재요청은 주문 수를 늘리지 않습니다.

DB 승격은 무조건 자동으로 진행하지 않습니다. 이전 주 DB 차단이 확인되지 않으면 멈춥니다.
복제본이 없을 때 동기 조건을 몰래 낮춰 쓰지도 않습니다. 이 구간에는 일시적으로 요청이 실패할 수 있습니다.

## 설치하고 직접 실행하기

소스 저장소에서 JDK 25, Docker, Python 3, OpenSSL을 준비합니다.
Docker 메모리는 8GiB 이상과 기존 서비스에 필요한 여유가 필요합니다.
기존 PostgreSQL·Redis·Kafka 이미지 버전은 [환경 안내](../environment/03-services.md)를 따릅니다.

```sh
./gradlew bootJar
docker pull mirror.gcr.io/library/eclipse-temurin:25-jre
docker build -t titan-ha-router:local dev/ha/cluster/router
python3 dev/ha/cluster/verify.py
```

검증이 끝나면 이 실행에서 만든 컨테이너만 정리합니다.
결과는 소스의 `dev/runtime/ha-infrastructure/integrated.json`에 남습니다.

계속 켜 놓고 주문하려면 아래처럼 합니다.

```sh
python3 dev/ha/cluster/manage.py up
python3 dev/ha/cluster/manage.py status /출력된/cluster.json
python3 dev/ha/cluster/manage.py markets /출력된/cluster.json
python3 dev/ha/cluster/manage.py order /출력된/cluster.json --request-id buy-1 --side BUY
python3 dev/ha/cluster/manage.py order /출력된/cluster.json --request-id sell-1 --side SELL
python3 dev/ha/cluster/manage.py down /출력된/cluster.json
```

`/출력된/cluster.json`은 시작 시 표시된 실제 경로로 바꿉니다.
VIP는 Docker 내부 주소입니다. Mac 브라우저에 넣는 대신 위 도구가 내부에서 접속합니다.
주문 재시도에는 같은 request-id를 사용합니다. DB 데이터는 종료 시 제거되는 개발용입니다.
개인키와 인증서는 무시되는 runtime 폴더에만 생성하며 원격 저장소에 올리지 않습니다.

## 코드는 이렇게 읽으세요

1. `topology.py`의 setup: DB 준비 → 복제 → Redis/Kafka → 인증 → 앱 → 입구 순서입니다.
2. `router/start.sh`: HAProxy와 Keepalived 중 하나가 종료되면 컨테이너도 종료하여 주소를 양보합니다.
3. `verify.py`: 실제 주문 → 장애 → 같은 요청 재확인 → 최종 돈 대조 순서입니다.
4. `manage.py`: 실행 목록을 읽고 소유 표시를 확인한 뒤 해당 클러스터만 다룹니다.

금융 로직을 Python으로 다시 만들지 않습니다. Python은 개발용 환경을 만들고 실제 Java API를 호출합니다.
기존 제품의 Java 거래 처리·원장·복구 코드를 그대로 사용합니다.

## 확인 범위

이 구성은 한 Mac의 Docker 안에서 프로세스 장애와 DB 통신 분리를 재현합니다.
독립 서버가 없으므로 물리 서버 전체 전원 장애와 별도 네트워크 장애 영역은 검증하지 못했습니다.
내부 DB는 trust 인증, Kafka와 주문 입구는 내부 평문입니다. 운영 TLS·접근 통제·인증/지갑 이중화·원격 백업은
배포 환경에서 별도로 준비합니다. 작은 주문 네 건의 성공을 운영 처리량이나 p99 보장으로 해석하지 않습니다.

프록시 간 상태 알림은 Docker 내부의 명시적 상대 IP로 직접 전송합니다(VRRP unicast).
장애 전 VIP 소유자가 정확히 한 대인지 확인하여 두 대가 동시에 주소를 갖는 상태를 성공으로 처리하지 않습니다.

실습 인증서는 2일 뒤 만료되므로 장기간 켜 두었다면 종료 후 새로 시작합니다.
앱 로그는 컨테이너 로그에서 확인하며 기존 Filebeat 수집 경로에 자동 등록하지 않습니다.
