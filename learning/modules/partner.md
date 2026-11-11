# 회사 API와 서명 콜백

## 어떤 일을 하나요? 작은 예시부터

다른 회사가 자기 계정으로 주문하고 결과를 자기 서버에서 받고 싶습니다. 고객 개인의 로그인과 구분되는 회사 식별·API 키·권한이 필요합니다.

## 용어를 쉽게 풀면

API 키는 회사 프로그램의 출입증입니다. 콜백은 Titan이 회사 서버로 보내는 결과 통지입니다. HMAC은 약속한 비밀값으로 본문이 바뀌지 않았는지 확인하는 서명입니다.

## 실제 처리 순서

```text
PartnerApiFilter → 회사/키/권한/한도 확인 → PartnerController → 공통 OrderGateway
확정 통지 저장 → PartnerCallbackWorker → 서명된 HTTPS → 결과/재시도 기록
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [PartnerApiFilter](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerApiFilter.java) | 키 해시·만료·회사 활성·요청 한도를 확인하고 권한을 구성합니다. |
| [PartnerSecurityConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerSecurityConfiguration.java) | 조회·주문·정산 권한을 요청 경로에 적용합니다. |
| [PartnerController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerController.java) | 회사 주문·취소·본인 데이터 조회. |
| [PartnerManagementService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerManagementService.java) | 회사 설정과 키 발급/폐기 등 관리자 업무. |
| [PartnerCallbackStore](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackStore.java) | 콜백 확보·시도·완료 상태 저장. |
| [PartnerCallbackWorker](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackWorker.java) | 제한된 동시 실행과 재처리. |
| [PartnerCallbackSender](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackSender.java) | 회사 수신처에 HTTPS 서명 통지를 보냅니다. |
| [PartnerSignature](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerSignature.java) | 콜백과 정산 HTTP에서 재사용하는 서명 계산/검증. |
| [PartnerCallbackKeys](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackKeys.java) | 콜백 서명 키 설정과 선택. |

## 공통 처리와 업무별 처리

주문 접수는 고객 API와 OrderGateway를 공유합니다. 키 인증·회사별 제한·콜백 주소와 서명 계약은 파트너 업무입니다. 정산 권한은 기존 주문 키에 자동으로 추가하지 않습니다.

## 고장 나거나 중복 요청이 오면?

콜백 응답 유실은 같은 이벤트 번호로 재시도합니다. 수신기는 번호를 영속 보관해 중복을 처리해야 합니다. 키 폐기·권한 변경은 업무 접근에 영향을 주며 키 원문을 로그/DB에 그대로 보관하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

회사별 기능을 늘릴 때 Controller를 복사해 금융 규칙을 두 벌로 만들지 않습니다. 새 권한과 회사 소유자 조건, 키 교체/폐기 동작을 함께 봅니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [stage8-partner-api](../../development/performance-ha/stage8-partner-api.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [PartnerAdminController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerAdminController.java)
- [PartnerAdminPage.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerAdminPage.java)
- [PartnerApiFilter.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerApiFilter.java)
- [PartnerCallbackConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackConfiguration.java)
- [PartnerCallbackKeys.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackKeys.java)
- [PartnerCallbackSender.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackSender.java)
- [PartnerCallbackStore.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackStore.java)
- [PartnerCallbackWorker.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerCallbackWorker.java)
- [PartnerController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerController.java)
- [PartnerIdentity.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerIdentity.java)
- [PartnerManagementService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerManagementService.java)
- [PartnerMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerMapper.java)
- [PartnerSecurityConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerSecurityConfiguration.java)
- [PartnerSignature.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/partner/PartnerSignature.java)

## Ramp 연결

Ramp 전용 키 권한은 기존 주문·정산 권한과 별개입니다. 키 발급 시 관리자 RAMP_MANAGE도 확인합니다. [업무와 코드 설명](ramp.md).


## 신규 접수의 심사 연결

[compliance 모듈](compliance.md)이 신원/거래 승인을 확인합니다. 주문·Ramp 견적·쓰기 키 발급은 신원 확인, 출금·정산 생성·Ramp 수락은 거래별 승인까지 확인합니다. 기존 완료 요청 재조회와 취소는 유지합니다. 이미 접수된 거래를 자동 중단하지 않습니다. 금융 판단 전에 승인 자료를 다시 검사하고 권한은 화면뿐 아니라 서비스에서도 확인합니다.

## 이번 공통 모듈 적용 (2026-11-11)

- PartnerApiFilter: CryptoSupport를 사용합니다.
- PartnerCallbackConfiguration: RestClients를 사용합니다.
- PartnerCallbackKeys: JsonSupport를 사용합니다.
- PartnerCallbackSender: TraceHeaders를 사용합니다.
- PartnerCallbackStore: DeliveryStatus, RetryDelay를 사용합니다.
- PartnerController: JsonSupport를 사용합니다.
- PartnerSignature: CryptoSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
