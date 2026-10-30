# 공개키 조회 로그를 Kibana에서 확인하기

현재 경로는 Filebeat → Logstash → Elasticsearch입니다. 아래 2026-10-26 기록은 직결 경로 당시의 검증이며, [Logstash 검증](logstash-guide.md)은 별도로 확인합니다.

2026-10-26 로컬 Filebeat → Elasticsearch → Kibana 경로를 확인했습니다. 완료된 격리 역할 검증의 실제 로그를 재수집한 실험입니다. 새 거래 요청을 현재 개발 서버에 보낸 실험과 구분합니다.

## 준비와 실행

기존 로컬 관측 환경을 준비합니다. Elasticsearch·Kibana는 로컬 주소에만 연결됩니다.

```sh
./dev/observability/start.sh
python3 dev/observability/verify_jwks.py dev/runtime/staging/roles-746cc0dd068e4ce8ad9d6b3551bfb50b
```

다른 검증을 실행했다면 그 PASS 디렉터리를 지정합니다. 도구는 로컬 `dev/runtime/staging/roles-*`만 허용하며 trade.log와 restart-replay.log에서 공개키 조회가 발생한 요청의 로그 전체를 선택합니다. 임시 키·DB 파일은 복사하지 않습니다.

선택한 JSON은 `dev/runtime/jwks-logs/`에 기록합니다. Filebeat가 읽어 기존 `titan-logs-*` 색인에 보냅니다. 도구가 Elasticsearch에 직접 문서를 넣지는 않습니다. 기존 app.log는 그대로 수집하고 덮어쓰지 않습니다. 같은 내용의 수집 파일은 다시 쓰지 않으며 기존 fingerprint 문서 ID 정책을 유지합니다.

`dev/runtime/jwks-kibana-result.json`에 원본 파일 해시·UUID별 로그 수·Kibana 검색 링크가 생성됩니다. 원본과 색인의 uuid·sequence·message 일치, 숫자 순서·중복 여부, 시작/조회/최종 종료 연결을 검사합니다. 전체 JSON 바이트 일치 검사는 아닙니다. 현재 수집 경로에서 시각은 밀리초 정밀도로 보이므로 같은 실행 내 정렬에는 sequence를 사용합니다.

## 직접 보는 순서

1. [Kibana Discover](http://localhost:15601/app/discover)를 엽니다.
2. 데이터 보기 `Titan 로컬 거래 로그`를 선택합니다.
3. 시간 범위를 로그 발생일이 포함되도록 지정합니다. 생성된 링크는 최근 7일이므로 오래된 기록은 시간 범위를 넓혀야 합니다.
4. `uuid : "c42349ef-bc17-4350-b695-5ba408d3f5a7"`로 검색합니다.
5. sequence를 오름차순 정렬합니다. 숫자는 연속일 필요가 없으며 실행 내 순서를 나타냅니다.

확인한 통신 오류 요청에는 다음 6개 로그가 표시됐습니다.

| sequence | 내용 |
|---|---|
| 1 | 최초 POST 요청 시작 |
| 21 | 공개키 조회 TRANSPORT_ERROR, 약 3초 |
| 28 | AuthenticationServiceException |
| 29 | 최초 디스패치 종료, 중간 상태 500 |
| 30 | 같은 UUID로 ERROR 디스패치 시작 |
| 66 | 최종 디스패치 종료, 401 |

`HTTP_DISPATCH_FINISHED`는 디스패치 단위 로그입니다. 중간 500을 고객에게 전달된 최종 상태라고 단정하면 안 됩니다. 같은 UUID의 오류 디스패치와 마지막 종료를 함께 봅니다. 원래 HTTPS 검증 클라이언트도 최종 401을 확인했습니다.

## 검증 결과와 범위

- 원본: `roles-746cc0dd068e4ce8ad9d6b3551bfb50b`의 실제 HTTPS 역할 검증 로그.
- 최초 실행과 재시작 실행을 합쳐 14개 UUID·60개 로그가 Filebeat를 거쳐 수집됐습니다.
- UUID·sequence·message 대조 및 숫자 정렬·최종 401 검사 통과. 같은 명령 재실행도 같은 수량으로 통과했습니다.
- Kibana Discover에서 위 UUID의 실제 6개 행과 sequence 오름차순 표시를 확인했습니다.
- 관측 도구 테스트 5개와 스테이징 도구 테스트 24개 통과. Java 코드는 변경하지 않았고 Java/DB 테스트는 이번에 재실행하지 않았습니다.

첫 대조에서는 오류 재디스패치로 시작/종료가 두 번 나타나는 것을 발견했습니다. 최종 종료 기준으로 검사하도록 수정하고 이 사례를 단위 테스트에 추가했습니다. 기존 금융 처리나 인증 응답은 변경하지 않았습니다.

실제 운영 수집 환경·경보 발송·보존 정책을 확인한 것은 아닙니다. 다음은 공개키 조회 실패를 운영 경보로 연결할 조건과 중복 알림 제한을 기존 경보 구조에 맞춰 정리하는 작업입니다.
