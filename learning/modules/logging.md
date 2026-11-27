# UUID·MDC·실행 순서 로그

## 어떤 일을 하나요? 작은 예시부터

한 주문에서 엔진 처리와 비동기 알림이 이어집니다. 각 실행에 이름표를 붙이고 부모를 남기면 어느 주문에서 시작된 작업인지 찾을 수 있습니다.

## 용어를 쉽게 풀면

MDC는 현재 스레드의 로그에 붙는 부가 정보입니다. uuid는 이번 실행, rootUuid는 최초 흐름, parentUuid는 바로 앞 실행입니다. sequence는 그 실행 안의 로그 순번입니다.

## 실제 처리 순서

```text
HTTP Filter → TraceContext/MdcScope → 엔진 또는 비동기 자식 실행
→ TraceSequenceFilter → JSON 파일 → Filebeat → Logstash → Elasticsearch → Kibana
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [Slf4jMDCFilter](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-servlet/src/main/java/com/titanexchange/logging/Slf4jMDCFilter.java) | HTTP 요청의 추적 범위를 열고 정리합니다. |
| [Slf4jMDCFilterConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-servlet/src/main/java/com/titanexchange/logging/Slf4jMDCFilterConfiguration.java) | HTTP 필터 등록. |
| [TraceContext](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/TraceContext.java) | 루트·실행·부모 UUID와 실행별 증가 순번. |
| [MdcScope](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/MdcScope.java) | try-with-resources 범위에서 MDC 설정/복원. |
| [TracedTask](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/TracedTask.java) | 부모를 제출 시점에 잡아 자식 Runnable로 실행합니다. |
| [TraceSequenceFilter](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/TraceSequenceFilter.java) | 로그 이벤트에 실행 순번을 붙이는 필터. |

## 공통 처리와 업무별 처리

추적 정보 생성/정리는 공통입니다. “주문 접수”, “외부 지급 불명확” 같은 업무 사건 메시지는 각 업무 클래스가 남깁니다. 유틸에서 업무 의미를 추측하지 않습니다.

## 고장 나거나 중복 요청이 오면?

스레드가 달라지면 MDC가 저절로 전달된다고 가정하지 않습니다. TracedTask 래퍼를 재실행하지 않고 재시도마다 새 실행 UUID를 만듭니다. 병렬 자식 전체를 한 sequence로 정렬하면 업무 전체 순서를 보장할 수 없습니다.

## 어디를 고치고 무엇을 확인하나요?

새 비동기 작업은 부모 추적을 전달하고 실행 범위가 끝나면 정리합니다. 단일 uuid 검색은 sequence 오름차순, 여러 실행의 관계는 rootUuid/parentUuid로 봅니다. 토큰·개인키·민감 본문은 로그에 넣지 않습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [uuid-mdc](../../logging/uuid-mdc.md)
- [logstash-guide](../../development/logstash-guide.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [MdcScope.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/MdcScope.java)
- [Slf4jMDCFilter.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-servlet/src/main/java/com/titanexchange/logging/Slf4jMDCFilter.java)
- [Slf4jMDCFilterConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-servlet/src/main/java/com/titanexchange/logging/Slf4jMDCFilterConfiguration.java)
- [TraceContext.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/TraceContext.java)
- [TraceSequenceFilter.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/TraceSequenceFilter.java)
- [TracedTask.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/modules/foundation-logging/src/main/java/com/titanexchange/logging/TracedTask.java)

## 독립 사용

추적 본체는 foundation-logging, 웹 필터는 foundation-servlet로 분리했습니다. HTTP 클라이언트만 쓰는 프로젝트는 servlet 모듈이 필요 없습니다. examples/reuse/logging은 부모/자식 UUID와 MDC 정리를, servlet 예제는 설정 Bean 생성을 확인합니다. 자세한 설정·실패 규칙은 [공통 라이브러리 안내](../../development/performance-ha/reusable-modules.md)를 보세요.
