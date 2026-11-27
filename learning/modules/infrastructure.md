# 개발 인프라·로그 수집·통합 HA 실습

## 어떤 일을 하나요? 작은 예시부터

앱만 실행하면 인증·DB·로그 화면은 저절로 생기지 않습니다. 개발 도구는 이 주변 서비스를 준비하고 연결합니다. 서비스가 켜진 것과 업무 기능이 활성화된 것은 별개입니다.

## 용어를 쉽게 풀면

컨테이너는 서비스를 격리해 실행하는 단위입니다. VIP는 접근할 대표 주소입니다. Logstash PQ는 로그 수집 중 검색 서버가 쉬어도 잠시 보관하는 디스크 큐입니다.

## 실제 처리 순서

```text
dev/start.sh → 로컬 개발 서비스/앱
앱 JSON → Filebeat → Logstash → Elasticsearch → Kibana
별도 dev/ha/cluster → 복제 인프라 + 앱 + 대표 진입점 통합 실습
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [dev/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/README.md) | 개발 도구의 전체 안내. |
| [dev/start.sh](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/start.sh) | 기존 로컬 환경 시작. |
| [dev/observability/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/observability/README.md) | 로그 수집 구성과 사용법. |
| [dev/ha/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ha/README.md) | HA 실습 안내. |
| [dev/ha/infrastructure/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ha/infrastructure/README.md) | 복제 인프라 실습. |
| [dev/ha/cluster/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ha/cluster/README.md) | 앱을 포함한 통합 장애 실습. |
| [dev/partner/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/partner/README.md) | 모의 회사 API/콜백 실행. |
| [dev/settlement/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/settlement/README.md) | HTTPS 모의 정산 금융기관 실행. |
| [dev/rust/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/rust/README.md) | Rust 비교 실행. |

## 공통 처리와 업무별 처리

서비스 설치·시작·종료는 dev 도구, 실제 거래 판단은 Java 코드입니다. 로그 수집의 Logstash PQ와 거래 엔진 큐, Kafka 토픽은 서로 다른 대기 공간입니다.

## 고장 나거나 중복 요청이 오면?

로그가 안 보이면 앱 파일 → Filebeat → Logstash → Elasticsearch → Kibana 순으로 확인합니다. 컨테이너 재시작 성공을 금융 무손실 증거로 삼지 않습니다. 사용 중인 DB/실행 데이터를 임의로 지우지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

새 서비스 도입 시 포트·환경 변수·시작/종료·로그·장애 재현 안내를 함께 갱신합니다. 기존 앱은 자동 재시작되지 않으며 새 기능 기본값이 false일 수 있습니다. 운영 환경과 로컬 Mac의 장애 영역을 구분합니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [README](../../development/environment/README.md)
- [logstash-guide](../../development/logstash-guide.md)
- [integrated-ha](../../development/performance-ha/integrated-ha.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/README.md)
- [start.sh](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/start.sh)
- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/observability/README.md)
- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ha/README.md)
- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ha/infrastructure/README.md)
- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ha/cluster/README.md)
- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/partner/README.md)
- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/settlement/README.md)
- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/rust/README.md)

## 10단계 Ramp 연결

고정 견적 → 공급자 예약 → 외부 입금 확인 → 교환 → 지급/환불을 추가했습니다. 금융 변경은 엔진에서, 외부 연락은 작업자에서 처리합니다. [쉬운 설명](ramp.md).

- [README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/ramp/README.md)

## 용량과 확장 검증

[dev/scale/README.md](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/dev/scale/README.md)는 임시 DB에서 용량 도구·공유 예약·인계·HTTP 과부하를 실행합니다. 기존 개발 DB를 수정하지 않습니다. 실행 한도와 결과를 설계/실습/운영 검증으로 구분합니다.

모의 심사 전용 DB 검증 진입점: `dev/compliance/README.md`. 기존 개발 DB와 분리하여 실행하고 생성한 컨테이너만 정리합니다.

출금 주소 검증/로컬 키 준비: `dev/withdrawal-security/README.md`. 키 생성은 기존 파일을 덮어쓰지 않으며 전용 DB 검증은 개발 데이터를 건드리지 않습니다.


분석 작업자는 dev/runtime/analytics-logs/*.json에 기록합니다. Filebeat의 titan-analytics-workers 입력이 MDC를 최상위 UUID·순번 필드로 옮기며 기존 Logstash를 거쳐 같은 Elasticsearch 인덱스로 전달합니다. 로컬 CLI trace 로그로 순번 1,2와 titan-logstash 태그를 확인했습니다. [실행 안내](../../development/performance-ha/customer-analytics.md).


## 일반 개발 환경의 통합 진입점

소스 `dev/env.sh`는 `dev/environment.py`를 호출합니다. 구성 선택 → 필수 도구 확인 → 기존 컨테이너 준비 → 선택한 작업자와 앱 실행 순서입니다. 업무 계산을 변경하지 않으며 실행과 설정만 담당합니다. 변경 위치는 `dev/ENVIRONMENT.md`를 참고하세요.

통합 실행기는 JDK 자동 선택, 인증서 복구, 파일 잠금으로 중복 실행 차단, 소켓을 통한 본인 프로세스 종료를 담당합니다. verify는 실제 서비스 연결을 확인하며 분석 예제 한 건을 남깁니다. 소켓과 비밀·결과는 Git 제외 runtime에만 둡니다.
