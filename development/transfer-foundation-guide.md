# 입출금 저장 기반과 기존 거래의 호환성

V12에 입출금 테이블 7개와 원장 유형을 추가했습니다. 이번 단계는 저장 기반과 기존 거래 호환성 구현입니다. 고객 입출금 API, 관리자 승인 화면, 모의 지갑, 전송 작업자는 아직 없습니다. 네트워크·주소·규칙 데이터도 자동 등록하지 않습니다.

## 구현한 것

- transfer_networks, asset_transfer_rules: 네트워크와 버전별 불변 규칙을 담을 구조.
- deposit_addresses, deposits: 소유 주소와 외부 이벤트 위치에 따른 입금 중복 방지.
- withdrawals, withdrawal_attempts: 예약량·상태·고정 전송 키·실행 시도 저장.
- transfer_events: 명령과 입출금 상태 전이 연결.
- 기존 원장에 DEPOSIT_CREDIT, WITHDRAWAL_RESERVE, WITHDRAWAL_RELEASE, WITHDRAWAL_SETTLE 허용.
- EXTERNAL_CLEARING 계정만 외부 이동 반대 원장을 기록할 수 있도록 음수 잔고 허용. 기존 TEST_FUNDING 허용도 유지하며 고객과 FEE는 음수 불가.

기존 migration을 수정하지 않았습니다. V12가 기존 CHECK를 교체하고 새 테이블을 생성합니다. 운영 대용량 DB 적용 시 ALTER TABLE 검증과 잠금 시간을 사전 측정해야 합니다. 이 문서는 운영 DB에 적용했다는 뜻이 아닙니다.

## 가장 중요한 변경: 예약 대사

이전: 예약 잔고 = 활성 주문 예약금 합.

이후: 예약 잔고 = 활성 주문 예약금 합 + 진행 중 출금 예약금 합.

TradingMapper.hasReservationMismatch는 엔진 복구 전에 두 합계를 확인합니다. OrderCheckMapper.reservedFunds도 두 합계를 읽으므로 관리자 대사에 정상적인 출금 예약이 불일치로 표시되지 않습니다. 화면의 항목명도 ‘같은 자산의 주문과 출금’으로 변경했습니다. 잔고와 누적 원장을 비교하는 BalanceCheckMapper는 이미 AVAILABLE/RESERVED별로 합산하므로 변경하지 않았습니다.

withdrawals는 계정·자산의 balances 행을 FK로 참조합니다. 미종결 출금 예약량은 amount+fee, 종결 출금 예약량은 0이어야 합니다. DB CHECK는 한 행의 숫자·상태 조합을 검증하며 과거 상태에서 새 상태로의 합법적인 전이는 후속 Java 서비스에서 검증해야 합니다.

## 원장 사용 예

LedgerWriter 자체는 수정하지 않았습니다. 같은 트랜잭션 안에서 기존의 자산별 합계 0 검증과 원장·잔고 동시 기록을 사용합니다. TradingMapper.moveBalance만 계정 종류를 확인해 EXTERNAL_CLEARING/TEST_FUNDING의 음수 AVAILABLE을 허용합니다. 고객의 부족 잔고는 여전히 변경 실패이며 트랜잭션이 롤백됩니다.

예: 입금 20은 고객 +20, 외부 이동 반대 계정 -20. 출금 확정 10+수수료 1은 고객 RESERVED -11, 외부 이동 반대 계정 +10, 수수료 계정 +1입니다. 이는 테스트 fixture로 검증한 저장 동작이며 실제 입출금 API가 제공된다는 의미는 아닙니다.

## 테스트 읽기

TransferFoundationDatabaseTest의 명령·상태 생성 메서드는 전용 DB에 테스트 상황을 만드는 코드입니다. 인증·승인·외부 확인을 거친 실제 업무 서비스가 아니므로 운영 코드로 사용하지 않습니다.

1. 출금 예약만 있는 상태와 주문 예약이 섞인 상태에서 실제 엔진 시작·종료. 잘못된 예약 잔고는 대사에서 탐지.
2. 외부 이동 반대 계정 음수 허용, 고객 음수 및 비고객 예약 잔고 차단.
3. 출금 확정 시 예약·외부 이동·수수료와 자산별 원장 합계 확인.
4. 종결 상태와 예약량을 잘못 저장하면 원장·잔고·명령까지 함께 롤백.
5. 입금 해시+이벤트 위치 중복 차단, 같은 해시의 다른 위치 허용, 소유자 없는 입금 확정 차단.

실제 전송 중복 방지·UNKNOWN 복구·고객/관리자 권한·확인 횟수 판단·전이 순서는 후속 서비스 테스트에서 검증합니다.

## 검증 기록

2026-10-16 Java 25 / PostgreSQL 16 전용 DB에서 build + databaseTest 통과: 일반 45개, DB 153개(신규 5개), 실패·오류·건너뜀 0개. 실제 DB 메타데이터로 V1~V12의 39개 업무 테이블·334개 컬럼을 확인했습니다.

별도로 새 PostgreSQL 18.1 컨테이너에서 V1~V12를 처음부터 적용하고 TransferFoundationDatabaseTest 5개 통과를 확인했습니다. 테스트 후 해당 컨테이너와 익명 볼륨은 제거했습니다. 이 검증은 실제 입출금 API나 전송 서비스 검증을 포함하지 않습니다.
