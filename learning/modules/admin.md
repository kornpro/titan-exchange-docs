# 관리자 화면·권한·감사

## 어떤 일을 하나요? 작은 예시부터

관리자가 주문을 취소하거나 시장을 멈추려면 로그인만으로 충분하지 않습니다. 해당 조치 권한과 사유가 있어야 하고 누가 무엇을 했는지 기록해야 합니다.

## 용어를 쉽게 풀면

OIDC는 로그인 연동, 세션은 로그인 상태, CSRF 보호는 브라우저가 의도하지 않은 변경 요청을 막는 장치입니다. 감사는 관리자 조치의 근거 기록입니다.

## 실제 처리 순서

```text
관리자 로그인 → AdminAuthorization의 DB 권한 확인
→ 업무 Controller → 업무 Service/거래 명령 → 결과·감사 → Thymeleaf 화면
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [AdminSecurityConfiguration](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminSecurityConfiguration.java) | 관리자 경로의 로그인·권한·CSRF 정책. |
| [AdminAuthorization](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAuthorization.java) | 현재 DB의 관리자/권한을 확인하는 공통 경계. |
| [AdminNavigationAdvice](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminNavigationAdvice.java) | 선택 기능의 활성화 여부를 화면에 전달합니다. 메뉴는 활성화 여부와 권한을 함께 검사합니다. |
| [AdminAccess](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAccess.java) | 이번 요청에서 확인한 관리자 정보. |
| [AdminController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminController.java) | 기본 관리자 페이지/조회 입구. |
| [AdminOperationController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOperationController.java) | 주문·시장 등 관리 조치의 입구. |
| [AdminAuditService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAuditService.java) | 조치 감사 이력 검색. |
| [AdminOutboxService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOutboxService.java) | 실패 알림 조회/재시도 업무. |
| [AdminKafkaService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminKafkaService.java) | Kafka 발송 대기·수신/소비 상태 조회. |
| [AdminFinancialReplayController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminFinancialReplayController.java) | 금융 재생/복구 업무로 연결. |
| [AdminBitcoinOpeningController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminBitcoinOpeningController.java) | 지갑 시작 자금 기준 등록 화면과 조치. |

## 공통 처리와 업무별 처리

권한·감사 검색·화면 layout은 공통입니다. 실제 거래 변경은 trading, 점검은 reconciliation, 정산 화면은 settlement, 회사 관리는 partner에 둡니다. admin 폴더만 읽으면 모든 관리자 업무가 끝나는 것은 아닙니다.

## 고장 나거나 중복 요청이 오면?

권한이 없으면 조치를 실행하지 않습니다. 금융 변경은 엔진 안에서 다시 권한/상태를 검사하는 경로를 사용합니다. 감사·사유를 생략하거나 GET 조회에 변경 부작용을 넣지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

새 관리자 기능은 권한 코드, 경로 보안, 조치 사유, 중복 요청, 감사 기록과 화면을 함께 연결합니다. 화면에서 버튼을 숨기는 것만으로 권한 검사를 대신하지 않습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [admin-guide](../../development/admin-guide.md)
- [spec](../../admin/spec.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [AdminAccess.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAccess.java)
- [AdminAuditMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAuditMapper.java)
- [AdminAuditRow.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAuditRow.java)
- [AdminAuditSearch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAuditSearch.java)
- [AdminAuditService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAuditService.java)
- [AdminAuthorization.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminAuthorization.java)
- [AdminBalanceBatchController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminBalanceBatchController.java)
- [AdminBalanceCheckController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminBalanceCheckController.java)
- [AdminBitcoinOpeningController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminBitcoinOpeningController.java)
- [AdminBitcoinWalletController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminBitcoinWalletController.java)
- [AdminController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminController.java)
- [AdminDeniedAudit.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminDeniedAudit.java)
- [AdminDepositController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminDepositController.java)
- [AdminEngineTimingController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminEngineTimingController.java)
- [AdminFailoverController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminFailoverController.java)
- [AdminFinancialArchiveController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminFinancialArchiveController.java)
- [AdminFinancialReplayController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminFinancialReplayController.java)
- [AdminFinancialReplayPageController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminFinancialReplayPageController.java)
- [AdminIssueNoteController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminIssueNoteController.java)
- [AdminKafkaController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminKafkaController.java)
- [AdminKafkaMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminKafkaMapper.java)
- [AdminKafkaRetentionController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminKafkaRetentionController.java)
- [AdminKafkaService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminKafkaService.java)
- [AdminMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminMapper.java)
- [AdminMarketMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminMarketMapper.java)
- [AdminOperationController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOperationController.java)
- [AdminOrder.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOrder.java)
- [AdminOrderReplayController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOrderReplayController.java)
- [AdminOutboxController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOutboxController.java)
- [AdminOutboxMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOutboxMapper.java)
- [AdminOutboxSearch.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOutboxSearch.java)
- [AdminOutboxService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminOutboxService.java)
- [AdminReconciliationController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminReconciliationController.java)
- [AdminReplayPageController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminReplayPageController.java)
- [AdminSecurityConfiguration.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminSecurityConfiguration.java)
- [AdminTransferBatchController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminTransferBatchController.java)
- [AdminTransferCheckController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminTransferCheckController.java)
- [AdminTransferResultNoteController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminTransferResultNoteController.java)
- [AdminWithdrawalController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminWithdrawalController.java)
- [AdminWithdrawalHistory.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminWithdrawalHistory.java)
- [AdminWithdrawalHistoryMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminWithdrawalHistoryMapper.java)
- [AdminWithdrawalMonitorController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminWithdrawalMonitorController.java)

## Ramp 연결

RAMP_MANAGE 권한으로 /admin/ramps/ui에서 모의 계약 승인·재개·환불·대사를 조치합니다. 사유와 감사 기록을 남깁니다. [업무와 코드 설명](ramp.md).

## 증설 전에 예산 확인하기

앱10대가 각각 DB연결12개를 쓰면120개입니다. DB에서80개만 쓸 수 있다면 단순 증설은 실패합니다. 가정 계산과 실제 관측을 분리해 보여 줍니다. 입력 숫자는 측정 성능이 아닙니다.

호출 순서: AdminCapacityController → CapacityPlanner(순수 계산), 또는 CapacityInventory → CapacityMapper(카탈로그 조회)입니다. 공통 로그인·ORDER_READ·CSRF를 사용하며 금융 쓰기를 호출하지 않습니다. DB 실패는 UNAVAILABLE,30초 캐시로 반복 부하를 억제합니다.

| 클래스 | 역할과 수정 위치 |
|---|---|
| [AdminCapacityController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/AdminCapacityController.java) | JSON·폼 입력과 관리자 화면을 연결합니다. 권한은 AdminSecurityConfiguration에서 제한합니다. |
| [CapacityPlanner](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/CapacityPlanner.java) | DB연결·외부슬롯·단일엔진·큐·저장·복구 예산을 계산합니다. 공식 변경은 여기와 경계 검증을 함께 수정합니다. |
| [CapacityInventory](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/CapacityInventory.java) | 관측 시각·실패 상태·앱별30초 캐시를 관리합니다. 실패를 빈 정상 데이터로 숨기지 않습니다. |
| [CapacityMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/admin/CapacityMapper.java) | 추정 행수 상위50개와 향후18개 파티션의 연결/실제범위를 읽습니다. 금융행 COUNT와 생성/삭제를 하지 않습니다. |

[숫자 예시·적용 범위·실제 검증·운영 절차](../../development/performance-ha/scale-completion.md). 파티션 이름만으로 범위가 올바르다고 보장하지 않으며 현재 앱 설정을 자동 변경하지 않습니다.


## 신규 접수의 심사 연결

[compliance 모듈](compliance.md)이 신원/거래 승인을 확인합니다. 주문·Ramp 견적·쓰기 키 발급은 신원 확인, 출금·정산 생성·Ramp 수락은 거래별 승인까지 확인합니다. 기존 완료 요청 재조회와 취소는 유지합니다. 이미 접수된 거래를 자동 중단하지 않습니다. 금융 판단 전에 승인 자료를 다시 검사하고 권한은 화면뿐 아니라 서비스에서도 확인합니다.

## 이번 공통 모듈 적용 (2026-11-11)

- AdminCapacityController: JsonSupport를 사용합니다.
- AdminOperationController: JsonSupport를 사용합니다.
- AdminOutboxService: JsonSupport를 사용합니다.
- AdminWithdrawalController: JsonSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.


고객 분석 화면은 /admin/analytics입니다. ORDER_READ 권한이 필요하고 AnalyticsController가 ClickHouse에서 분석 결과만 조회합니다. 저장소 실패는 503으로 표시합니다. [연결 모듈](analytics.md).

## 메뉴가 보이는 조건

가게 문이 닫혔는데 간판만 켜져 있으면 고객이 헛걸음합니다. 관리자 메뉴도 같습니다. Ramp 기능을 끈 상태에서는 Ramp 메뉴를 숨깁니다. 기능을 켜도 해당 관리자에게 RAMP_MANAGE 권한이 있어야 메뉴가 보입니다.

AdminNavigationAdvice가 설정을 읽어 adminFeatures로 전달하고, layout.html이 설정과 adminAccess 권한을 함께 확인합니다. 주소를 직접 입력하는 경우에는 AdminSecurityConfiguration이 여전히 권한을 검사합니다. 메뉴 숨김은 보안 검사를 대체하지 않습니다.

변경 확인: AdminNavigationTest는 기능 꺼짐·권한 없음·둘 다 충족하는 세 경우의 실제 HTML을 확인합니다. dev/admin_pages_smoke.py는 실행 중 앱에 관리자로 로그인해 화면 링크를 GET으로 방문하고 실패 주소를 남깁니다. 이 검사는 버튼을 눌러 주문을 변경하지 않습니다.


## V46 이후 참조 정합성

AdminCapacityController는 reference_audit_state의 상태만 읽어 관계 점검 목록을 표시합니다. 전체 이력 스캔을 화면 요청에서 실행하지 않습니다. PENDING/SCANNING/OK/BROKEN/ERROR와 마지막 전체 순회 완료 시각을 구분합니다.


로그인 진입은 /admin/login입니다. 고객 전용 /trade/login과 구분하며, 관리자 인증은 기존 고객 SSO만으로 건너뛰지 않도록 다시 로그인합니다. 이전 계정이 표시되면 계정 변경 링크를 사용합니다. 자세한 시작 방법·테마·검사는 customer.md의 고객과 관리자 로그인 시작하기를 참고하세요.


## 공통 화면·메뉴 정리 (2026-12-14)
고객 공통 메뉴와 영역 바로가기, 관리자 업무별 접기 메뉴와 조회 카드를 제공합니다. 메뉴 표시는 권한 검사를 대체하지 않습니다. 기존 폼/요소 ID와 금융 계산은 유지합니다. 사용 순서·코드 경계·검증은 [화면 읽기 안내](../customer-admin-screens.txt)를 참고하세요.
