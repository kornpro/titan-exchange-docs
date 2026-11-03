# 출력하지 않는 로그에도 일을 하고 있었나요?

## 업무 예시

운영자가 INFO 이상의 로그만 보도록 설정했다고 생각해 보세요. DEBUG는 출력하지 않습니다. 그런데 이전 순번 필터는 DEBUG 호출에도 다음 줄 번호를 만들고 MDC에 넣었습니다. 버릴 메모에도 일련번호 스티커를 붙인 셈입니다.

이제 현재 로그 레벨보다 낮은 호출은 순번 작업을 생략합니다. 출력할 로그의 UUID, 부모·자식 관계, JSON 형식, 업무 메시지는 그대로 유지합니다.

## 용어

- MDC: 현재 실행의 UUID 같은 정보를 로그에 붙이도록 보관하는 공간입니다.
- TurboFilter: Logback이 실제 로그를 만들기 전 호출하는 필터입니다. `isDebugEnabled()` 같은 확인에도 호출됩니다.
- effective level: 상위 로거에서 물려받은 설정까지 반영한 현재 로그 레벨입니다.
- NEUTRAL: 이 필터가 로그 허용·차단을 결정하지 않고 기존 Logback 판단에 맡긴다는 뜻입니다.

## 무엇을 확인했나요?

이전 실제 HTTP 거래 JFR 원본의 문자 배열 표본을 따라가니 다음 호출이 보였습니다.

`StructuredLogEncoder.encode → JsonWriterStructuredLogFormatter.formatAsBytes → WritableJson.toByteArray → AppendableByteArray.append`

이는 Spring Boot JSON 인코더 경로입니다. 앱의 로그 한 줄 위치가 보인다고 그 줄에서 직접 문자 배열을 생성하는 것은 아닙니다. 이번에는 프레임워크 JSON 인코더를 복제하거나 교체하지 않았습니다. 이 주요 비용은 남아 있습니다.

대신 앱의 `logging/TraceSequenceFilter.decide`에서 출력되지 않을 로그까지 `Long.toString`과 `MDC.put`을 수행하는 작은 낭비를 줄였습니다.

## 실제 동작

1. 호출의 레벨과 로거의 effective level을 비교합니다.
2. 낮은 레벨이면 NEUTRAL을 반환합니다. UUID나 순번을 건드리지 않습니다.
3. 출력 대상 레벨이면 기존대로 실행의 순번을 증가시키고 MDC에 넣습니다.
4. Logback이 기존 설정에 따라 로그를 기록합니다.

현재 설정은 이 순번 TurboFilter만 사용합니다. 앞으로 낮은 레벨 로그를 강제로 ACCEPT하는 다른 TurboFilter를 추가한다면 이 빠른 경로와 함께 재검토해야 합니다. 앱이 사용하는 로그 필터 구성에 대한 전제입니다.

활성 여부 확인 호출은 메시지가 null일 수 있고, 실제 `logger.info((String) null)`도 null입니다. 둘을 추측으로 구분하면 실제 로그의 순번이 중복될 수 있습니다. 따라서 활성 레벨 확인 호출은 기존 순번 갱신을 유지합니다. **순번은 증가하지만 빈 번호가 있을 수 있습니다.** UUID 안에서 순서를 확인하는 용도이며 로그 개수 자체가 아닙니다.

단위 검증은 상위 INFO 설정 상속, 꺼진 DEBUG 확인·호출, null 메시지, 자식 실행 UUID, 부모 복원, DEBUG 활성화 후 출력까지 다룹니다. 기존 병렬 실행·재사용 스레드의 MDC 정리 검증도 유지합니다.

## 직접 비교하는 방법

JDK25를 준비하고 다른 Gradle 실행이 없는 상태에서 다음을 실행합니다.

```sh
./gradlew traceFilterAllocation
```

결과는 `build/reports/trace-filter/allocation.json`입니다. `-PtraceReport=build/reports/trace-filter/other.json`으로 경로를 바꿀 수 있습니다. 반복하면 같은 파일을 덮어씁니다. 별도 서비스나 Docker는 필요 없습니다.

이 도구는 JSON 출력 없이 **필터만 직접 호출**합니다. 세 종류별 워밍업10만 회 뒤 100만 회를 측정하며 JDK의 스레드 할당 카운터 차이를 기록합니다. JVM은512MiB/G1입니다. 정확한 전체 서비스 할당량이나 HTTP 처리량 실험이 아닙니다. 켜진 로그도 실제 이벤트 객체·JSON을 만들지 않으므로 그 비용을 포함하지 않습니다.

## 2026-11-03 관측

Apple M3 Pro/12논리코어/36GiB, Java25.0.3, 기존과 개선 후 각1회 별도 JVM 실행. 다른 로컬 서비스는 중단하지 않았습니다. [원본 숫자와 소스 해시](measurements/trace-filter-2026-11-03.json)

| 필터 호출 종류 | 개선 전 B/호출 | 개선 후 B/호출 |
|---|---:|---:|
| 활성 INFO 여부 확인 | 48 | 48 |
| 꺼진 DEBUG | 48 | 0 |
| 활성 INFO 메시지 | 48 | 48 |

이번 조건에서 꺼진 DEBUG 100만 회의 측정 스레드 할당은48MB에서0으로 줄었습니다. 이는 이 필터 호출 구간의 관측이며 앱 전체 Zero-allocation을 뜻하지 않습니다. 각 실행의 시간도 원본에 있지만 단일 미세 측정으로 일반적인 속도 개선 비율을 주장하지 않습니다.

JSON 인코딩의 문자 배열 비용, 활성 로그 이벤트·MDC 스냅샷 비용은 여전히 남습니다. Filebeat → Logstash → Elasticsearch → Kibana 경로와 정렬 필드는 바꾸지 않았습니다. 실제 수집 경로 전체의 재검증은 별도이며 이번 변경의 범위에 포함하지 않습니다.


단위104개·bootJar 통과, 격리 PostgreSQL 실제 HTTP 거래1회와 최종 잔고·원장 검사 통과. 테스트 출력의 JSON11,629줄을 파싱하여3,490개 UUID 안에서 순번 중복 없음·증가 순서를 확인했고, 부모 UUID가 있는 로그는6,375줄이었습니다. 이는 앱이 출력한 JSON 검증이며 Kibana까지 새로 수집해 확인한 것은 아닙니다. 개발 앱도 재시작하지 않았습니다.

4단계의 할당·GC 최적화는 계속 개선할 수 있는 영역으로 남겨 둡니다. 다음은5단계 Journal·Snapshot 첫 구현입니다. 먼저 DB를 최종 기준으로 유지하면서 기록 재생을 비교하는 방향으로 진행하며, 이번 변경에 그 복구 기능이 포함된 것은 아닙니다.
