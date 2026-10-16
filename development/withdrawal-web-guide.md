# 출금 고객 API와 관리자 화면

이번 단계에서 내부 출금 명령을 고객 JWT API와 관리자 OIDC 화면에 연결했습니다. 실제 외부 전송은 여전히 없습니다. APPROVED는 예약 유지 상태입니다. 현재 실행 중인 예전 앱이 자동 갱신되는 것은 아니므로 새 빌드로 재시작한 뒤 이용합니다.

## 고객 API

CUSTOMER_API_ENABLED 설정과 기존 JWT issuer·audience·서명 검증을 사용합니다. actorId·accountId는 HTTP 본문에서 받지 않고 인증 주체에서 찾습니다.

| 메서드·경로 | 필요한 scope | 의미 |
|---|---|---|
| POST /v1/withdrawals | withdrawals:write | 모의 출금 신청 |
| POST /v1/withdrawals/{id}/cancel | withdrawals:write | 본인 REQUESTED 출금 취소 |
| GET /v1/withdrawals | withdrawals:read | 본인 목록 |
| GET /v1/withdrawals/{id} | withdrawals:read | 본인 상세 |
| GET /v1/withdrawals/results/{requestId} | withdrawals:read | 본인의 확정 요청 결과 |

신청 본문 예:

```json
{"requestId":"demo-withdraw-001","asset":"TQUOTE","address":"sim-recipient","memo":"","amount":"10"}
```

취소 본문은 `{"requestId":"demo-cancel-001"}`입니다. 금액은 지수 표기 없는 문자열이며 반올림하지 않습니다. 네트워크는 SIM으로 고정합니다. 메모 없음은 빈 문자열을 보냅니다.

200은 해당 요청의 성공 결과, 202는 처리 대기, 404는 본인 대상 또는 확정 결과 없음, 409는 상태·중복 키 충돌, 422는 업무 규칙 거절입니다. 형식 오류는 400, 인증·권한 오류는 401/403, 접수 불가 또는 결과 불명확은 503입니다. 결과 조회 자체가 성공하면 200이며 원래 업무 거절 여부는 code로 구분합니다.

202 뒤에는 같은 requestId로 결과를 조회합니다. 아직 404여도 실패나 취소를 뜻하지 않습니다. 503도 동일 키·동일 본문으로 결과를 확인합니다. 원래 신청 키의 결과는 처리 당시 상태이고 최신 상태는 상세 API에서 확인합니다.

다른 고객의 상세·취소·요청 결과는 404로 숨깁니다. 주문 scope로 출금을 조회·변경할 수 없습니다. 기존 `/v1/commands/by-request-id/{requestId}`는 고객 주문·취소 명령만 조회하도록 제한했습니다. 출금 명령은 전용 결과 경로를 사용합니다.

## 목록과 커서

from/to는 UTC Instant이며 [from,to), 최대 31일, 마이크로초까지 허용합니다. status는 선택 항목이고 허용된 출금 상태만 받습니다.

```text
GET /v1/withdrawals?from=2026-10-01T00:00:00Z&to=2026-10-02T00:00:00Z&status=REQUESTED
```

응답은 items, nextCursor, hasNext입니다. 51건을 읽어 50건을 반환합니다. 다음 요청은 같은 from/to/status와 nextCursor를 보냅니다. 순서는 created_at DESC, UUID id DESC입니다. SQL에서 문자열로 변환한 별칭이 아닌 실제 UUID 컬럼으로 정렬합니다. OFFSET·전체 COUNT·Spring Pageable은 사용하지 않습니다.

커서는 호출 주체·고객/관리자 구분·기간·상태에 묶입니다. 다른 고객이나 변경한 조건으로 사용하면 400입니다. 서명된 권한 토큰은 아니며 모든 고객 조회 SQL이 소유권을 다시 검사합니다. 상태가 페이지 사이에 바뀔 수 있으므로 고정 스냅샷은 아닙니다.

## 관리자 화면

기존 관리자 로그인 후 ‘출금 관리’ 메뉴를 선택합니다.

- `/admin/withdrawals`: 기간·상태 검색, 50건 목록, 다음 페이지. 기본은 최근 24시간입니다.
- `/admin/withdrawals/{id}`: 계정·자산·주소·메모·수령량·수수료·예약금·상태.
- REQUESTED 상세에서 권한에 따라 승인·거절 사유 입력과 버튼 표시.
- `/admin/withdrawals/result?requestId=...`: 현재 로그인한 관리자가 실행한 해당 요청의 확정 결과 조회.

V14는 WITHDRAWAL_READ를 VIEWER/OPERATOR/SUPERADMIN에 부여하고 관리자 기간 검색용 인덱스를 추가합니다. 변경 권한은 V13의 WITHDRAWAL_APPROVE/REJECT입니다. 버튼 숨김과 별도로 서버에서 매 요청 권한을 검사하고 엔진 안에서도 다시 검사합니다. POST에는 CSRF가 필수입니다. HTTP에서 거절된 변경 시도도 기존 감사 저장 경로에 연결했습니다.

메모 등 사용자 입력은 Thymeleaf th:text로 출력합니다. 주소와 메모는 권한 있는 상세 화면에서만 표시하며 로그·감사 요약에는 복사하지 않습니다. 목록 API는 소유자에게 주소·메모를 포함한 상세 항목을 반환하지만 관리자 목록 화면은 이를 표시하지 않습니다.

처리 응답이 늦거나 결과가 불명확하면 화면에 요청 ID와 재조회 링크를 표시합니다. 새 상세 페이지를 열어 새 요청 ID로 다시 승인하는 대신 기존 요청의 결과부터 확인합니다. 이미 처리된 출금의 새로운 변경은 상태 충돌로 거절됩니다.

## 개발 환경에서 실행

최신 앱으로 재시작한 뒤 `https://localhost:18443/admin/withdrawals`에 접속합니다. 기존 관리자 역할은 Flyway V14 적용으로 조회 권한을 얻습니다. 이번 작업은 실행 중인 데모 프로세스를 재시작하지 않았습니다.

가상 TQUOTE/SIM 규칙은 소스 저장소의 `dev/withdrawal-rules.sql`을 titan_demo에 명시적으로 실행합니다. 최소 수령량 1, 최대 1000000, 고객 수수료 1의 실습 규칙입니다. 실제 코인 정책이 아닙니다. 기존 규칙·잔고는 덮어쓰지 않습니다. 주소 예시는 sim-recipient입니다. 개인키나 외부 지갑이 필요하지 않습니다.

새 Keycloak 개발 설정에는 withdrawals:read/write가 포함됩니다. 이미 생성한 realm은 import 파일 변경이나 재시작만으로 갱신되지 않습니다. 기존 realm의 OpenID Connect client scopes에 두 scope를 추가하고 ‘Include in token scope’를 켠 후 titan-demo-cli의 default client scopes에 연결합니다. 다시 발급한 토큰의 scope를 확인합니다. 기존 데이터를 삭제하는 초기화는 하지 않습니다. 인증 환경 변경은 이번 자동 검증에 포함하지 않았습니다.

## 코드와 테스트

WithdrawalController는 고객 입력·응답, WithdrawalQueryService는 페이지 구성, WithdrawalQueryMapper.xml은 명시적인 SQL, AdminWithdrawalController는 관리자 모델·처리 결과를 담당합니다. 업무 금액 계산은 기존 WithdrawalProcessor에 그대로 있습니다.

실제 서명 JWT HTTP 테스트에서 인증·scope·소유자·결과 경로 분리·취소·202→결과 조회→동일 키 재전송을 확인합니다. 관리자 MockMvc에서는 실제 보안 필터와 Thymeleaf 렌더링으로 목록·상세·결과, 권한, CSRF, HTML 이스케이프, 거절 감사 기록을 확인합니다. 같은 시각 53개 행을 만들어 50+3건 커서 순서·고객 격리·조건 변경·기간 끝 경계도 확인합니다.

브라우저 화면 캡처 검증, 운영 인증 공급자 scope 설정, 대량 출금 조회 성능 측정과 실제 지갑 전송은 후속입니다. 이후 모의 지갑의 전송·조회·응답 유실 복구를 구현했으며 아래 후속 안내에서 확인합니다.

## 검증 기록 (2026-10-16)

격리된 PostgreSQL 18.1에서 Gradle build와 databaseTest를 실행했습니다. 단위 테스트 45개와 DB 통합 테스트 175개, 총 220개가 실패·오류·건너뜀 없이 통과했습니다. 이번에 추가한 4개 테스트는 고객 HTTP 인증·소유권·취소, 지연 응답 결과 복구, 관리자 권한·CSRF·템플릿 출력, 동일 시각 커서 페이징을 검증합니다. 별도 부하·강제 종료·백업 복구 시나리오를 이번에 다시 실행한 것은 아닙니다.

2026-10-16 후속 구현: [모의 지갑 전송·조회·정산·복구](../development/withdrawal-transfer-guide.md)를 추가했습니다. 실제 외부 지갑 연동은 포함하지 않습니다.
