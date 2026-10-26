# 공개키 조회 장애 로그

고객 API의 401만으로는 토큰이 잘못됐는지 공개키 서버에 문제가 생겼는지 구분하기 어렵습니다. 공개키 조회용 HTTP 클라이언트에 작은 인터셉터를 추가해 실제 조회 결과를 기록합니다. 고객 응답이나 캐시·재시도 정책은 변경하지 않습니다.

## 기록하는 내용

| 로그 | 의미 |
|---|---|
| `JWKS_FETCH_HTTP_SUCCEEDED status=200 duration_ms=...` | 공개키 서버가 HTTP 성공 응답을 반환함 |
| `JWKS_FETCH_FAILED reason=HTTP_STATUS status=503 duration_ms=...` | 공개키 서버가 HTTP 비성공 응답을 반환함 |
| `JWKS_FETCH_FAILED reason=TRANSPORT_ERROR duration_ms=...` | 연결·TLS·응답 대기 등 통신 중 IOException 발생 |

성공 응답은 INFO, 실패는 WARN입니다. HTTP 성공은 공개키 JSON의 유효성이나 고객 토큰 인증 성공을 보증하지 않습니다. 통신 오류를 모두 타임아웃으로 표시하지 않습니다. 현재 단계에서는 오류 원인의 세부 분류를 추가하지 않습니다.

`JwksRequestLoggingInterceptor`는 주소·헤더·요청/응답 본문·예외 메시지·스택을 로그 인수로 전달하지 않습니다. 원래 응답과 예외를 그대로 호출자에게 돌려주고 본문을 읽지 않습니다. 이 보장은 새 인터셉터의 로그에 관한 것으로 외부 라이브러리 전체 로그의 보장은 아닙니다.

## UUID로 확인하기

공개키 조회는 고객 요청 안에서 동기 실행되므로 새로운 UUID를 만들지 않습니다. 기존 MDC의 uuid·root_uuid와 sequence가 이어집니다. 캐시가 적중하면 네트워크 조회가 없어 이 로그도 생기지 않습니다.

Kibana Discover에서 기존 애플리케이션 로그 데이터 뷰를 선택하고 검색합니다.

```text
message : "JWKS_FETCH_FAILED"
```

선택한 로그의 uuid를 복사해 해당 실행 전체를 조회합니다.

```text
uuid : "복사한 UUID"
```

sequence를 오름차순 정렬하면 `HTTP_STARTED` → `JWKS_FETCH_FAILED` → `HTTP_DISPATCH_FINISHED status=401`을 확인할 수 있습니다. 현재 reason·status·duration_ms는 message 안의 값이며 별도 Elasticsearch 필드를 추가한 것은 아닙니다. 비동기 실행은 기존 root/parent 관계와 실행별 UUID 규칙을 그대로 따릅니다.

## 검증 방법과 한계

```sh
python3 dev/staging/role_rehearsal.py
```

격리 HTTPS 환경에서 실제 503·응답 지연·복구를 만들고 앱 JSON 로그를 분석합니다. 성공·HTTP 오류·통신 오류가 모두 기록되는지, UUID와 요청 내 sequence가 연결되는지, 실패 요청이 401로 끝나는지 검사합니다. 최초 실행과 재시작 실행에서 모두 수행합니다. 금융 데이터 불변·거래·재요청 검사도 유지합니다.

Java 단위 테스트는 응답 보존·본문 미접근·예외 동일성 및 예외 메시지/스택 비기록을 확인합니다. Python 테스트는 로그 누락·잘못된 UUID·잘못된 순서·실패 뒤 200을 검증 성공으로 오인하지 않는지 검사합니다.

이번 검증은 앱이 생성한 JSON 로그까지입니다. 실제 Elasticsearch 수집과 Kibana 화면 검색을 다시 확인한 것은 아닙니다. 경보 규칙·오류율 지표·로그 폭주 제한도 이번 범위에 포함하지 않습니다. 다음 단계는 이 로그의 로컬 수집과 Kibana 검색 확인입니다.

## 2026-10-26 증거

- `dev/runtime/staging/roles-746cc0dd068e4ce8ad9d6b3551bfb50b/result.json`: PASS, 컨테이너 REMOVED.
- `jwks-logs-trade`, `jwks-logs-restart-replay`: UUID·sequence 및 조회 실패→401 연결 PASS.
- Java 테스트 53개, 스테이징 Python 테스트 24개 통과. 전체 databaseTest와 실제 305초 만료 옵션은 이번에 재실행하지 않았습니다.
- 기준 커밋 `bb06004`의 작업 중 변경으로 빌드했습니다. 결과에 JAR·도구·검증 코드 해시를 기록합니다.

2026-10-26 후속: [로컬 Filebeat 수집과 Kibana 화면 검색](jwks-kibana-guide.md)을 확인했습니다. 오류 재디스패치의 중간 500과 최종 401은 같은 UUID에서 구분해야 합니다. 운영 수집·경보 연결은 별도입니다.
