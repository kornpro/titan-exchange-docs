# 로컬 Kibana로 거래 흐름 확인하기

새 컴퓨터의 Java·IntelliJ·Docker 설치부터는 [개발 환경 전체 안내](environment/README.md)를 따릅니다.

Kibana는 우선 **이 컴퓨터에서만** 실행합니다. 기존 운영 Kibana에 연결하거나 운영 로그를 가져오지 않습니다. 검색 대상은 Titan 개발 앱이 남긴 로그입니다.

Logstash는 필수 경로입니다. [역할·설정·디스크 큐·검증 안내](logstash-guide.md)를 함께 읽으세요.

## 1. 무엇이 연결되나요?

```text
고객 요청·거래 처리·알림 발송
             ↓
     거래 앱의 JSON 로그 (app.log)
             ↓
     Filebeat: 새 로그를 읽어 전달
             ↓
     Logstash: 중앙 처리·디스크 대기 큐
             ↓
     Elasticsearch: 저장·검색
             ↓
     Kibana: 사람이 검색하는 화면
```

주문·잔고·원장의 기준 데이터는 계속 PostgreSQL에 있습니다. Elasticsearch는 로그 검색용입니다. 로그 수집이 늦어져도 그 자체가 거래 실패를 뜻하지는 않습니다.

## 2. 실행과 접속

먼저 [개발 환경 통합 안내](local-integration-guide.md)에 따라 `./dev/start.sh`로 거래 서버를 켭니다. 그 터미널을 열어 둔 채 두 번째 터미널에서 프로젝트 루트로 이동합니다.

```sh
cd /Users/david/IdeaProjects/titanproject
./dev/observability/start.sh
```

처음에는 Elasticsearch·Kibana·Filebeat·Logstash 이미지를 내려받아 시간이 걸립니다. Docker 메모리는 기존 거래 환경을 포함해 8GB 정도를 확보한 환경에서 검증합니다. 준비 완료 문구 이후 다음 주소를 엽니다.

**[로컬 Kibana 열기](http://localhost:15601/app/discover)**

| 목적 | 주소 | 접속 방식 |
|---|---|---|
| 관리자 화면 | https://localhost:18443/admin | HTTPS, operator 로그인 |
| 로컬 로그 검색 | http://localhost:15601/app/discover | HTTP, 개발 환경에서는 로그인 없음 |
| 검색 서버 상태 | http://localhost:19200 | HTTP, 브라우저 작업은 주로 Kibana에서 수행 |

이번 Kibana 주소는 **http**입니다. 관리자 주소는 **https**이므로 구분하세요. 검색 서비스는 127.0.0.1에만 포트를 공개하고 별도 Docker 네트워크를 사용합니다. 개발용으로 인증을 구성하지 않았으므로 외부 포트 공개·공유 터널·운영 환경에 이 설정을 그대로 사용하지 않습니다.

## 3. 실제 거래 로그 만들기

```sh
python3 dev/smoke.py
python3 dev/observability/verify.py
```

첫 명령은 가상 주문·체결과 관리자 재시도 실습을 수행합니다. 두 번째 명령은 파일에 남은 로그와 Elasticsearch의 검색 결과를 대조합니다. 실제 새 HTTPS 요청도 보내 시작·종료 로그가 자동으로 수집되는지 확인합니다.

성공하면 `dev/runtime/kibana-links.json`에 바로 사용할 검색 링크가 저장됩니다.

| 항목 | 내용 |
|---|---|
| rootUuid | 재시도 실습에 사용한 거래 흐름 UUID |
| flow | 해당 거래의 전체 로그를 발생 시각순으로 보는 링크 |
| executions | 같은 거래 안의 실행들을 uuid·sequence 순으로 묶어 보는 링크 |
| oneExecution | 하나의 발송 실행만 순서대로 보는 링크 |

링크는 최근 7일 범위를 사용합니다. 오래된 실습이면 Kibana의 시간 범위를 넓히거나 새 실습을 실행합니다. 거래 서버를 재시작하지 않아도 Filebeat·Logstash·Elasticsearch가 정상 동작하면 새 로그를 계속 수집합니다.

## 4. 화면에서 직접 검색하기

Discover에서 데이터 보기 **Titan 로컬 거래 로그**를 선택합니다. 시간 범위를 실습이 실행된 시각까지 포함하도록 지정합니다. 검색창은 KQL 모드에서 사용합니다.

한 거래에 속한 요청·엔진·발송을 함께 보고 싶을 때:

```text
root_uuid : "여기에 rootUuid 값"
```

하나의 비동기 실행만 읽고 싶을 때:

```text
uuid : "여기에 실행 UUID 값"
```

어떤 실행에서 시작한 자식 작업을 찾을 때:

```text
parent_uuid : "여기에 부모 실행 UUID 값"
```

따옴표 안의 안내 문구를 실제 UUID로 바꿉니다. 값은 `smoke-result.json` 또는 `kibana-links.json`에서 확인합니다. 검색된 로그에서 표시할 열은 `@timestamp`, `uuid`, `parent_uuid`, `sequence`, `log.level`, `message`입니다.

**한 uuid를 검색한 뒤 sequence를 오름차순으로 정렬하면 그 실행의 순서를 읽을 수 있습니다.** 현재 Beats 전달에서는 시각이 밀리초 정밀도로 직렬화되며, Kibana는 브라우저의 시간대로 표시할 수 있습니다. 같은 시각에 여러 로그가 있으면 sequence로 구분합니다. sequence를 문자열이 아닌 long 숫자로 저장하므로 1, 2, 10 순서로 정렬됩니다. 순번은 중간 숫자가 빠질 수 있지만 한 실행 안에서 증가합니다. 로그 활성 여부 확인에도 순번이 사용되기 때문입니다.

## 5. 병렬 실행의 순서를 이해하기

```text
root_uuid = 거래 A
  HTTP 요청              uuid = A
    거래 엔진 실행        uuid = B, parent_uuid = A
      발송 첫 번째 시도   uuid = C, parent_uuid = B
      발송 재시도         uuid = D, parent_uuid = B
```

C의 sequence 1과 D의 sequence 1은 각기 다른 실행의 시작입니다. 전체 거래를 sequence만으로 정렬하면 서로 섞이므로 올바른 전체 순서를 만들 수 없습니다.

- 전체 흐름은 root_uuid로 찾고 발생 시각을 참고합니다.
- 각 실행의 정확한 로그 순서는 uuid 안의 sequence로 읽습니다.
- 실행 간 연결은 parent_uuid로 확인합니다.
- 병렬 실행끼리는 하나의 확정된 선후관계가 없을 수 있습니다. 시각순 표시는 그런 인과관계를 보장하지 않습니다.

관리자의 ‘재시도 예약’은 별도 관리자 요청 root_uuid를 사용합니다. 실제 재발송은 원래 거래 root_uuid에 새 실행 uuid로 남습니다. 관리자 감사의 대상 알림 ID와 알림 상세 화면을 통해 두 흐름을 연결합니다. 관리자 요청 UUID로 검색했다고 원래 거래의 모든 로그가 나오는 것은 아닙니다.

## 6. 끄기·다시 켜기

```sh
./dev/observability/services.sh stop
```

이 명령은 로그 검색 서비스만 종료합니다. 거래 서버와 개발 DB는 계속 동작합니다. 다시 `./dev/observability/start.sh`를 실행하면 검색 데이터·Filebeat가 읽었던 위치·Logstash 디스크 큐를 보존합니다. 검색 데이터 볼륨과 수집 위치 볼륨을 서로 따로 초기화하지 않습니다. 한쪽만 지우면 재수집 범위가 달라질 수 있습니다.

## 7. 로그가 안 보일 때

| 증상 | 확인할 내용 |
|---|---|
| Kibana 연결 거부 | `./dev/observability/start.sh` 실행 여부, HTTP 주소와 포트 15601 |
| 서버 준비 중 | 최초 시작·이미지 다운로드·Kibana 초기화가 끝날 때까지 대기. 상태 API 준비 후 데이터 보기 API가 잠시 503을 반환하면 설정 스크립트가 최대 180초 동안 재시도 |
| 검색 결과 0건 | Titan 데이터 보기, 시간 범위, root_uuid와 uuid 구분 |
| 새 로그가 안 들어옴 | 거래 앱·Filebeat·Logstash의 상태와 PQ·DLQ를 확인 |
| sequence가 1, 10, 2로 보임 | 이 구성의 titan-logs-* 데이터 보기인지 확인. sequence는 long 매핑이어야 함 |
| Docker 서비스가 종료됨 | Docker 메모리와 해당 컨테이너 로그 확인 |

```sh
./dev/observability/services.sh ps
./dev/observability/services.sh logs --tail=30 filebeat logstash
```

현재 수집기는 **dev/runtime/app.log와 dev/runtime/jwks-logs/*.log**를 읽습니다. 비밀번호·인증서 디렉터리와 Docker 소켓은 공유하지 않습니다. 실행 중 파일을 삭제·교체·수동 회전하면 기존 파일 마운트가 남을 수 있으므로 파일 교체 후에는 Filebeat 컨테이너도 다시 생성해야 합니다. 일반 앱 재시작은 같은 파일에 이어 쓰므로 이 문제를 피합니다.

색인은 UTC 날짜별로 만들고 로컬 실습에서는 자동 삭제하지 않습니다. 장기 보관 정책·파일 회전·디스크 감시·운영 접근 권한은 운영 단계에서 추가할 항목입니다. 파일 내용을 기반으로 문서 ID를 만들어 전송 재시도에 의한 중복을 줄이지만, 거래 원장 대신 로그를 정확성의 기준으로 사용하지 않습니다.

## 구현 파일과 공식 자료

| 파일 | 역할 |
|---|---|
| dev/observability/compose.yml | 별도 로컬 검색 서비스 |
| dev/observability/filebeat.yml | JSON 해석·숫자 변환·문서 ID·Logstash 전달 |
| dev/observability/logstash | 중앙 처리 규칙·디스크 큐 설정 |
| dev/observability/verify_logstash.py | 경유·중복·복구 확인 |
| dev/observability/template.json | UUID·순번·발생 시각의 검색 타입 |
| dev/observability/setup.py | 스키마와 데이터 보기 생성 |
| dev/observability/verify.py | 실제 로그 대조·새 로그 수집 확인·검색 링크 생성 |

- [Elastic Docker 설치](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/install-elasticsearch-with-docker)
- [Filebeat filestream·JSON 파서](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream)
- [Filebeat 숫자 변환](https://www.elastic.co/docs/reference/beats/filebeat/convert)
- [로그 중복 방지](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)
- [Kibana 데이터 보기 API](https://www.elastic.co/docs/api/doc/kibana/operation/operation-createdataviewdefaultw)

## 검증 기록

소스 `38d3b79` 기준 로컬에서 실제 거래 재시도 흐름의 로그 11건을 확인했습니다. 4개 실행 UUID의 메시지·숫자 순번을 원본과 대조하고, 두 발송 실행의 parent_uuid를 확인했습니다. 새 HTTPS 요청의 시작·종료 로그 수집, Filebeat 재시작 후 동일 흐름의 건수 유지와 새 요청 수집을 검사했습니다. Kibana Discover 화면에서도 11건과 숫자 순번 열을 직접 확인했습니다.

- [거래·로그 수집 통합 자동 검증](https://github.com/kornpro/titan-exchange/actions/runs/38203006738)
- [기존 Java·PostgreSQL 137개 테스트](https://github.com/kornpro/titan-exchange/actions/runs/38203006707)

현재 목표는 로컬 재현입니다. 장시간 부하·장애 중 디스크 포화·보관 정책·운영 권한 검증까지 완료했다는 의미는 아닙니다.

## 2026-10-30 Logstash 경유 전환 검증

기존 거래 11개 로그·4개 실행 UUID와 정기 점검 부모 관계를 다시 대조했고 새 HTTPS 요청의 시작·종료 수집이 통과했습니다. 별도 합성 로그의 재전송·Logstash 강제 종료 후 PQ 복구도 확인했습니다. [조건·한계](logstash-guide.md)를 참고하세요. 과거 브라우저 화면 확인 기록과 이번 API·수집 검증은 구분합니다.
