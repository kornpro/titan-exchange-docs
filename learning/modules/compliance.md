# 심사와 보안 업무 모듈

## 어떤 일을 하나요?
100개 출금을 신청했는데 고객 확인을 안 했다면 잔고를 건드리지 않고 심사할 서류를 남깁니다. 자료 준비자와 승인자를 나눕니다. 실제 규제기관·신원 확인 사업자를 호출하는 모듈은 아닙니다.

## 용어를 쉽게 풀면
subject는 고객의 현재 확인 상태, case는 한 심사 서류, fingerprint는 승인 대상 요청을 구별하는 지문, revision은 수정 번호입니다. 모의 참조는 sim-으로 시작합니다.

## 실제 처리 순서
금융 서비스 → ComplianceGate → ComplianceCases.prepare(별도 트랜잭션으로 사건 유지) → 보류 → 관리자 자료 준비 → 다른 관리자 승인 → 원래 금융 요청 재전송 → 상태/승인 재검사 → 금융 커밋입니다. 주문은 신원 확인, 출금·정산·Ramp 수락은 거래별 확인까지 거칩니다. 기존 요청 결과 재조회와 취소는 유지합니다.

## 주요 클래스는
| 클래스 | 맡은 일 |
|---|---|
| ComplianceGate | 승인·만료·정책·고객 수정 번호 확인, 금융 커밋까지 고객 공유 잠금 |
| ComplianceCases | 같은 사건 재사용, 별도 트랜잭션 생성, 감사 기록 공통 입력 |
| ComplianceReviewService | 자료 유효성·권한·다른 승인자 확인, 차단/재확인 |
| ComplianceMapper | 사건/상태/감사 SQL, 행 잠금과 100건 커서 조회 |
| ComplianceController | 관리자 세션에서 담당자를 읽고 화면·API로 연결 |

## 공통 처리와 업무별 처리
이 모듈은 심사 상태와 감사만 맡습니다. 주문·출금·정산·Ramp는 자신의 요청/계약 지문을 만들고 실제 잔고 처리를 담당합니다. 승인 기록은 실제 송금 성공 기록이 아닙니다. Kafka/Redis에는 승인 판단을 맡기지 않습니다.

## 고장 나거나 중복 요청
자료 불명확·승인 만료·차단이면 새 금융 접수를 거절합니다. 금융 롤백 후에도 사건은 남습니다. 같은 요청 식별자로 내용을 바꾸면 거절합니다. 서로 다른 관리자가 동시에 결정해도 행 잠금·수정 번호로 한 결정만 확정됩니다. 감사 기록 실패 시 승인도 롤백합니다. 이미 접수된 출금이나 주문장 주문을 자동 중단하지 않습니다.

## 어디를 고치고
정책은 ComplianceReviewService/ComplianceGate/ComplianceCases, SQL은 Mapper 및 새 Flyway migration, 화면은 templates/admin/compliance*.html에서 바꿉니다. 전체 업무·실행 설정·운영 경계는 [상세 안내](../../development/performance-ha/vasp-security.md)에 있습니다. COMPLIANCE_ENABLED는 기본 false이며 모든 금융 인스턴스를 일치시킵니다.

## 검증 범위
ComplianceDatabaseTest는 전용 DB 금융 경로·자료 변경·만료·중복 승인을, AdminDatabaseTest는 화면/권한/CSRF를 확인합니다. 실제 신원/트래블룰 제공자, 규제 인증, 전체 자산 동결은 구현 범위가 아닙니다.

## 소스 위치
- `src/main/java/com/titanexchange/compliance/ComplianceCases.java`
- `src/main/java/com/titanexchange/compliance/ComplianceController.java`
- `src/main/java/com/titanexchange/compliance/ComplianceGate.java`
- `src/main/java/com/titanexchange/compliance/ComplianceMapper.java`
- `src/main/java/com/titanexchange/compliance/ComplianceReviewService.java`

## 이번 공통 모듈 적용 (2026-11-11)

- ComplianceController: JsonSupport를 사용합니다.
- ComplianceReviewService: JsonSupport를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
