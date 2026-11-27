# 고객 인증과 공통 통신 제한

## 어떤 일을 하나요? 작은 예시부터

주문 요청에 토큰이 붙어 있어도 서명·발급자·대상이 틀리면 받으면 안 됩니다. 외부 통신 주소도 허용한 HTTPS 형식인지 확인해야 합니다.

## 용어를 쉽게 풀면

JWT는 서명된 인증 정보, JWKS는 그 서명을 확인할 공개키 묶음입니다. issuer는 발급자, audience는 이 토큰을 사용할 대상입니다.

## 실제 처리 순서

```text
고객 요청 → SecurityConfiguration → CustomerJwtConfiguration의 JWT 검사
공개키 조회 → JwksRequestLoggingInterceptor → 추적/실패 관찰
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [SecurityConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/SecurityConfiguration.java) | 기본 HTTP 보안과 고객 API의 Bearer 토큰 경계. |
| [CustomerJwtConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/CustomerJwtConfiguration.java) | 발급자·대상·서명 검증과 공개키 조회 클라이언트 구성. |
| [JwksRequestLoggingInterceptor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/JwksRequestLoggingInterceptor.java) | 공개키 요청의 추적 로그/장애 관찰 연결. |
| [HttpsEndpoint](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/HttpsEndpoint.java) | 외부 주소가 허용한 HTTPS 형식인지 검사하는 공통 도구. |

## 공통 처리와 업무별 처리

HTTPS 주소 검사처럼 여러 모듈에서 같은 규칙인 부분은 공통화합니다. 관리자 OIDC, 고객 브라우저, 파트너 키의 정책은 각각 해당 모듈의 SecurityConfiguration에 있습니다.

## 고장 나거나 중복 요청이 오면?

공개키 조회가 실패해도 인증을 건너뛰지 않습니다. 대기 시간을 제한하고 장애를 관찰합니다. 주소 형식 검사가 외부 금융기관의 업무 신뢰나 모든 네트워크 보안을 대신하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

새 외부 클라이언트는 시간 제한·TLS 검증·리다이렉트 정책을 명시합니다. 인증 방식이 다른 경로를 기존 고객 JWT 경로에 무작정 합치지 않습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [jwks-rotation-guide](../../development/jwks-rotation-guide.md)
- [role-jwt-http-guide](../../development/role-jwt-http-guide.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [CustomerJwtConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/CustomerJwtConfiguration.java)
- [HttpsEndpoint.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/HttpsEndpoint.java)
- [JwksRequestLoggingInterceptor.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/JwksRequestLoggingInterceptor.java)
- [SecurityConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/SecurityConfiguration.java)


## 외래 키 없는 관계 점검

[ReferenceAudit](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/config/ReferenceAudit.java)는 업무 돈을 수정하지 않고 참조 누락을 찾아냅니다. 5초마다 관계 하나를 고르고 상태 행을 잠근 뒤 PK 기준1000건을 검사합니다. SQL 제한3초·잠금 대기1초입니다. 성공하면 커서를 저장하고 실패하면 savepoint로 되돌려 ERROR를 기록합니다. 전체 순회가 끝나야 OK이며 관리자 capacity 화면에서 마지막 완료 시각도 확인합니다. 같은 페이지의 중복 작업은 SKIP LOCKED로 방지합니다. 입력 검증은 LedgerWriter 등 업무 서비스에 남습니다. 설정은 titan.reference-audit, SQL은 V46, 상태는 reference_audit_state입니다. 이는 커밋 전 DB 외래 키를 트리거로 재구현한 장치가 아닙니다.
