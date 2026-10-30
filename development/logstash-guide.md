# Logstash — 로그를 모아 정리하는 중앙 작업대

2026-10-30 사용자 요구에 따라 **Logstash를 필수 수집 경로**로 추가했습니다. Filebeat에서 Elasticsearch로 직접 보내는 기본 경로는 제거했습니다.

[전체 환경 교육 텍스트](../learning/local-development-environment.txt)에도 이 장을 함께 제공합니다.

## 1. 왜 가운데 하나를 더 두나요?

Filebeat는 각 파일에서 새 기록을 읽어 옮기는 배달 담당자입니다. Logstash는 여러 배달이 모여 같은 규칙으로 처리되는 작업대입니다. 지금 로그가 이미 JSON이어도, 앞으로 서비스별 변환·분류·마스킹 정책을 한곳에 모으기 위한 자리를 마련합니다.

```text
앱 JSON 파일 → Filebeat → Logstash → Elasticsearch → Kibana
                              │
                              ├─ 디스크 대기 큐 (PQ)
                              └─ 처리 불가 이벤트 보관 (DLQ)
```

PQ는 아직 Elasticsearch가 받아 주지 못한 로그를 기다리게 하는 곳입니다. DLQ는 일부 매핑 오류처럼 단순 재시도로 해결되지 않는 이벤트를 따로 보관하는 곳입니다. DLQ를 켰다고 오류가 자동 수정되거나 자동 재전송되지는 않습니다.

## 2. 지금 각자 무엇을 하나요?

| 구성 | 현재 하는 일 |
|---|---|
| 앱 | UUID·부모·루트·실행 순번을 포함한 JSON 작성 |
| Filebeat | JSON 해석, 대상 로그 선택, 숫자 변환, 원본 기반 문서 ID 생성 |
| Logstash | Beats 수신, 숫자 타입 정리, 경유 표식, 디스크 대기, 검색 서버로 전달 |
| Elasticsearch | 일별 titan-logs 인덱스 저장·검색 |
| Kibana | 기존 데이터 보기로 UUID·순번 검색 |

현재 마스킹·다중 목적지 라우팅을 새로 구현한 것은 아닙니다. 필요할 때 Logstash pipeline에 명시적인 규칙을 추가합니다. 개인정보를 앱 로그에 남겨도 중앙에서 무조건 지워 줄 것이라고 가정하지 않습니다.

Filebeat에서 만든 `@metadata._id`를 Logstash의 `document_id`로 전달합니다. 같은 로그가 같은 일별 인덱스로 다시 오면 같은 문서 ID를 사용합니다. 필드가 완전히 같거나 해시 충돌이면 구별하지 못할 수 있으므로 모든 상황의 exactly-once를 뜻하지는 않습니다. ID가 없는 예외 입력은 Elasticsearch의 자동 ID를 쓰며 그 경로에는 동일한 중복 방지 보장이 없습니다. [Elastic의 문서 ID 전달 설명](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)

앱의 시각·UUID·부모 관계를 새로 만들지 않습니다. 현재 Beats 전달에서 시각은 밀리초 정밀도로 직렬화됩니다. 나노초 단위 원본까지 그대로 보존한다고 주장하지 않으며, 같은 시각의 순서는 sequence로 읽습니다. Logstash 작업자는 두 개라 도착 순서를 전역으로 보장하지 않습니다. **Kibana에서 하나의 uuid를 검색하고 sequence 숫자 오름차순으로 읽는 방식은 그대로입니다.** 로그 순번과 거래 엔진의 업무 순번도 서로 다릅니다.

## 3. 설치·시작·확인

기본 거래 앱이 로그 파일을 만든 상태에서 실행합니다.

```sh
./dev/observability/start.sh
```

기존 Elasticsearch·Kibana → 템플릿·기존 인덱스의 tags 매핑 → Logstash → Filebeat 순서입니다. Logstash와 Filebeat는 설정 파일 변경을 반영하기 위해 컨테이너를 다시 만들지만, 큐·읽기 위치·검색 데이터 volume은 유지합니다. 같은 시점에 다른 로그 설정 작업을 병행하지 않습니다.

| 항목 | 설정 |
|---|---|
| Logstash 이미지 | 공식 9.5.5, 나머지 Elastic 서비스와 같은 버전 |
| Beats 입력 | Docker 내부 logstash:5044, Mac 외부 공개 없음 |
| 상태 API | http://localhost:19600 (localhost 전용) |
| JVM 힙 / 직접 메모리 상한 | 512MB / 256MB |
| 컨테이너 메모리 상한 | 1536MB |
| PQ 최대 / 페이지 크기 | 256MB / 16MB |
| PQ 체크포인트 | 매 이벤트 쓰기마다 갱신 |
| DLQ 최대 | 128MB |
| 저장 위치 | logstash-data Docker volume |

Logstash Docker 이미지에는 자체 JDK가 들어 있습니다. 앱의 JDK 25와 별개이므로 Mac에 Logstash용 Java를 하나 더 설치하지 않습니다.

메모리 상한은 항상 그만큼 쓴다는 뜻이 아닙니다. Docker 전체 8GB 환경에서 여유를 관찰하고, 부족하면 자원을 늘리거나 사용하지 않는 서비스부터 중지합니다. 매 이벤트 체크포인트는 내구성을 우선한 로컬 기준이며 추가 디스크 쓰기 비용이 있습니다. 운영 처리량 수치로 해석하지 않습니다.

```sh
./dev/observability/services.sh ps
curl --fail http://localhost:19600/_node/stats/pipelines/main
./dev/observability/services.sh logs --tail=50 logstash filebeat
```

상태 응답의 `queue.type`은 persisted입니다. `events_count`는 아직 읽지 않은 큐 상태를 보는 지표이며 출력 재시도 중인 이벤트나 Filebeat까지 포함한 모든 미수집 로그의 수가 아닙니다. `events.in`과 `events.out`의 차이도 함께 확인합니다. 큐 크기·처리 건수·DLQ 증가·오류를 함께 봅니다. Kibana에서는 `tags : "titan-logstash"`로 새 경유 로그를 찾습니다. 전환 전 기존 문서에는 이 표식이 없습니다.

## 4. 검색 서버가 잠깐 멈추면

1. Logstash가 받은 로그는 한도 안에서 PQ에 머뭅니다.
2. Elasticsearch가 돌아오면 다시 전송합니다.
3. PQ가 가득 차면 더 받는 속도를 제한하고 대기가 Filebeat 쪽으로 이어질 수 있습니다.
4. 이때 원본 파일이 삭제되거나 디스크가 차면 별도의 유실 위험이 있습니다.

PQ는 같은 volume이 살아 있는 프로세스 재시작을 돕습니다. 노드·디스크 전체 손실을 견디는 복제 저장소는 아닙니다. 지금은 Logstash 한 개, Elasticsearch 한 개이며 자동 장애 인수·운영 HA 완료가 아닙니다. [Elastic PQ의 보장 범위와 제한](https://www.elastic.co/docs/reference/logstash/persistent-queues)

확장할 때에는 로그량·허용 중단 시간으로 큐 용량을 정하고 Logstash 다중 인스턴스, Filebeat 분산 연결, 실패 이벤트 조치, 인증·TLS·보관 정책과 경보를 추가합니다. 거래 결과 전달용 Kafka와 진단 로그 수집 경로는 별도 설계입니다.

## 5. 직접 확인하는 두 수준

기본 확인은 주문·잔고를 바꾸지 않고 합성 로그를 `dev/runtime/jwks-logs`에 추가합니다.

```sh
python3 dev/observability/verify_logstash.py
```

루트 한 개·자식 실행 두 개의 총 6개 로그를 보내 UUID·부모·숫자 순번·시각·경유 표식을 확인합니다. 같은 로그를 다시 써도 문서 수와 ID가 유지되는지 봅니다. 결과는 `dev/runtime/logstash-verification.json`에 기록합니다. 새 검증마다 별도 UUID를 사용하며 합성 로그도 검색 결과에 남습니다.

장애 실습은 로그 검색을 잠시 중단하므로 용도를 알고 별도로 실행합니다.

```sh
python3 dev/observability/verify_logstash.py --recovery
```

로컬 Elasticsearch 중단 → 로그 수신·PQ 대기 확인 → Filebeat 일시 중지 → Logstash 강제 종료 → 동일 volume으로 재시작 → Elasticsearch 재개 → 기록 복구를 확인한 뒤 Filebeat도 재개합니다. Filebeat 재전송을 PQ 복구로 잘못 판단하지 않도록 분리한 절차입니다. 거래 앱·DB는 중단하지 않습니다. 실패한 경우에도 도구는 검색 서버와 Logstash를 다시 시작하도록 시도합니다. 오류가 나면 최종 `services.sh ps`로 복구 여부를 확인합니다.

## 6. 종료와 수정

`./dev/observability/services.sh stop`으로 로그 서비스 전체를 멈춥니다. PQ의 남은 이벤트는 volume에 유지하고 다음 시작에서 이어 처리합니다. `down -v`나 logstash-data 삭제는 일반 종료 절차가 아닙니다. DLQ는 원인 수정·별도 재처리 절차가 필요하며 이 변경에서 자동 재처리 도구를 제공하지 않습니다.

설정 파일은 `logstash/logstash.yml`, 처리 규칙은 `logstash/pipeline/titan.conf`입니다. 해당 경로는 소스의 `dev/observability` 아래입니다. 변경 후 다시 start.sh를 실행해 반영합니다. 구조가 단순할 때부터 업무 로그와 진단 로그, 대기와 오류를 구분해 두는 것이 확장할 때 도움이 됩니다.

## 검증 기록

macOS ARM64의 Docker 환경, Elastic 9.5.5에서 확인했습니다.

- 공식 Logstash 이미지의 `--config.test_and_exit`: Configuration OK.
- Filebeat output 검사: 대상 logstash:5044에 연결 성공. 로컬 내부 연결은 TLS 미설정입니다.
- 합성 로그 6개: 루트 1개·자식 2개 실행의 UUID·부모·숫자 순번·메시지와 발생 시각(밀리초), 경유 표식 일치.
- 동일 6개 로그 재전송: 문서 수 6개와 문서 ID 유지.
- Elasticsearch 중단 중 별도 6개 로그 수신, Filebeat 정지, Logstash SIGKILL, 동일 volume 재시작: Filebeat를 재개하기 전에 6개 로그 복구 확인.
- 기존 재시도 거래의 11개 로그·4개 실행 UUID, 정기 점검 부모 관계, 새 실제 HTTPS 요청의 시작·종료 수집도 통과했습니다. Kibana 데이터 보기 API는 준비 상태이며 이번 변경에서 브라우저 화면을 다시 조작한 것은 아닙니다.
- 검증 결과 파일: `dev/runtime/logstash-verification.json` (Git 제외).

처음 검증에서 PQ의 읽기 전 건수만 보아 출력 재시도 중인 기록을 놓쳤습니다. 도구를 입력/출력 건수와 Filebeat 정지 상태의 복구 결과를 확인하도록 수정한 뒤 위 장애 시나리오를 통과했습니다. 실제 프로세스 강제 종료는 확인했으나 디스크 손실·다중 노드 HA·PQ 포화·DLQ 재처리·운영 부하는 검증하지 않았습니다. DLQ 활성화는 설정 완료이며 오류 주입·재처리 검증 완료를 의미하지 않습니다.
