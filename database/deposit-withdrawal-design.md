# 입출금 DB 상세 설계

상태: V12에 7개 테이블과 기존 원장 제약을 구현했다. 예약 대사는 주문+출금 합계로 변경했다. 모의 입금 관찰·확정 내부 명령은 구현했으며 출금 신청·승인·거절·취소도 내부 명령으로 구현했다. 출금 고객 API와 관리자 화면도 구현했다. 모의 출금 자동 작업자·전송 전이도 구현했다. 모의 입금 수집·확인과 고객/관리자 조회도 구현했다. 실제 외부 연동은 후속이다. [저장 기반 구현 안내](../development/transfer-foundation-guide.md)와 [업무 흐름](../business/deposit-withdrawal-flow.md)을 함께 읽는다.

## 공통 규칙

금액은 기존 decimal_amount, Java BigDecimal을 사용한다. 양수·자산 소수 자릿수·정수부 범위를 저장 전 검증하고 반올림하지 않는다. 시간은 TIMESTAMPTZ, ID는 UUID다. 주소·메모·해시의 정규화는 네트워크 어댑터의 책임이며 임의 소문자 변환은 하지 않는다. SIM만 먼저 지원한다.

아래에서 ?는 NULL 허용이다. 명시하지 않은 컬럼은 NOT NULL이다. id는 PK, 설명에 나온 유일 조건은 DB UNIQUE로 둔다. 현재 상태 행은 날짜 파티션을 하지 않아 전 기간 중복 키를 유지한다.

## 1. transfer_networks — 모의 네트워크 설정

| 컬럼 | 타입 | 의미 |
|---|---|---|
| code | VARCHAR(32), PK | 첫 값 SIM |
| enabled | BOOLEAN | 신규 관찰·신청 허용 |
| created_at | TIMESTAMPTZ | 생성 시각 |

비활성화해도 이미 예약된 출금의 결과 조회·복구는 계속해야 한다. 신규 접수 차단과 복구 차단을 혼동하지 않는다.

## 2. asset_transfer_rules — 자산·네트워크별 불변 규칙

| 컬럼 | 타입 | 의미 |
|---|---|---|
| asset_code | VARCHAR(20), FK assets | 자산 |
| network_code | VARCHAR(32), FK transfer_networks | 네트워크 |
| version | INTEGER > 0 | 규칙 버전 |
| deposit_confirmations | INTEGER > 0 | 모의 입금 확인 기준 |
| withdrawal_confirmations | INTEGER > 0 | 모의 출금 확인 기준 |
| minimum_withdrawal | decimal_amount > 0 | 최소 외부 수령량 |
| maximum_withdrawal | decimal_amount | 최소값 이상인 최대 수령량 |
| withdrawal_fee | decimal_amount >= 0 | 같은 자산으로 청구하는 고정 수수료 |
| created_at | TIMESTAMPTZ | 생성 시각 |

PK(asset_code, network_code, version). 신규 신청은 해당 조합의 최신 버전을 읽고 버전을 고정한다. 이미 관찰·신청한 건에는 새 규칙을 소급하지 않는다. 첫 구현은 규칙 변경 UI 없이 seed로 설정하고 수수료·확인 기준 변경 경합은 이후 관리 기능에서 다룬다.

## 3. deposit_addresses — 입금 주소의 소유자

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | UUID | 주소 배정 ID |
| account_id | UUID, FK accounts | 고객 계정 |
| asset_code | VARCHAR(20), FK assets | 허용 자산 |
| network_code | VARCHAR(32), FK transfer_networks | 네트워크 |
| address | VARCHAR(256) | 정규화된 모의 주소 |
| memo | VARCHAR(128) | 메모 없음은 빈 문자열, NULL 금지 |
| enabled | BOOLEAN | 신규 입금 자동 반영 허용 |
| created_at | TIMESTAMPTZ | 배정 시각 |

UNIQUE(network_code, asset_code, address, memo). 첫 구현에서는 동일 자산·네트워크·계정당 주소 하나도 UNIQUE로 제한한다. 소유자를 변경하거나 주소를 다른 고객에게 재배정하지 않는다. 비활성 주소로 들어온 이벤트는 보류한다. 개인키·시드는 저장하지 않는다. 고객 계정 종류 검증은 서비스에서 수행한다.

## 4. deposits — 외부 입금 이벤트와 내부 반영 결과

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | UUID | 입금 ID |
| network_code, asset_code | VARCHAR(32), VARCHAR(20), FK | 이벤트의 네트워크·자산 |
| transaction_hash | VARCHAR(256) | 외부 거래 식별자 |
| event_index | BIGINT >= 0 | 거래 안의 전송 위치 |
| address, memo | VARCHAR(256), VARCHAR(128) | 수신 주소·메모, memo 빈 문자열 허용 |
| deposit_address_id? | UUID, FK deposit_addresses | 확인된 배정 주소 |
| account_id? | UUID, FK accounts | 확인된 고객 |
| rule_version? | INTEGER | 적용 규칙 |
| amount | decimal_amount > 0 | 입금량 |
| confirmations | INTEGER >= 0 | 최근 조회된 확인 횟수 |
| block_reference? | VARCHAR(256) | 최근 관찰된 모의 블록 ID |
| status | VARCHAR(24) | DETECTED, HELD, CREDITED, REVIEW_REQUIRED |
| reason_code? | VARCHAR(64) | 보류·재검토 사유, 원문 응답 저장 안 함 |
| credit_command_id? | UUID, FK commands | 한 번만 확정하는 입금 반영 명령 |
| root_uuid, parent_uuid | UUID | 최초 관찰 흐름·생산자 실행 |
| created_at, updated_at | TIMESTAMPTZ | 등록·최근 변경 |

UNIQUE(network_code, transaction_hash, event_index): 같은 위치에서 자산·주소·금액이 달라진 재통지는 원본 덮어쓰기나 새 입금으로 처리하지 않고 충돌로 기록한다. credit_command_id는 NULL을 제외하고 UNIQUE다. account_id와 주소 배정이 일치하고 복합 규칙 FK(asset_code,network_code,rule_version)가 유효한지 검증한다.

CREDITED/REVIEW_REQUIRED는 credit_command_id가 필수다. DETECTED/HELD는 반영 명령이 없어야 한다. HELD는 잔고 반영 전 보류이며 첫 구현에서는 자동 해제나 수동 강제 반영을 제공하지 않는다. REVIEW_REQUIRED도 자동 잔고 차감은 없다. 주소 미확인은 HELD로 보존한다. 허용하지 않은 자산·잘못된 형식은 입금 행에 억지로 저장하지 않고 어댑터에서 거절·진단 기록한다.

## 5. withdrawals — 출금 신청과 현재 상태

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | UUID | 출금 ID |
| account_id | UUID, FK accounts | 고객 |
| asset_code, network_code, rule_version | VARCHAR(20), VARCHAR(32), INTEGER | 복합 FK로 적용 규칙 고정 |
| address, memo | VARCHAR(256), VARCHAR(128) | 변경 불가능한 수령 주소·메모 |
| amount | decimal_amount > 0 | 외부 수령량 |
| fee | decimal_amount >= 0 | 고객 수수료 스냅샷 |
| reserved_amount | decimal_amount >= 0 | 이 출금에 묶인 잔고 |
| status | VARCHAR(24) | REQUESTED, APPROVED, SENDING, UNKNOWN, BROADCAST, CONFIRMED, CANCELED, REJECTED, FAILED |
| request_command_id | UUID, UNIQUE, FK commands | 신청과 고객 중복 요청의 연결 |
| last_command_id | UUID, FK commands | 최근 상태 변경 명령 |
| transfer_key | UUID, UNIQUE | 모의 지갑 전송의 고정 중복 키 |
| provider_transaction_id? | VARCHAR(256) | 외부 거래 ID |
| attempt_count | INTEGER >= 0 | 전송 확보 횟수 |
| lease_owner? | UUID | 현재 전송 작업 소유자 |
| lease_until? | TIMESTAMPTZ | 확보 만료 |
| next_check_at | TIMESTAMPTZ | 다음 전송·조회 후보 시각 |
| root_uuid, parent_uuid | UUID | 최초 신청과 생산자 실행 |
| created_at, updated_at | TIMESTAMPTZ | 생성·최근 상태 변경 |
| completed_at? | TIMESTAMPTZ | 종결 상태 확정 시각 |

미종결 상태의 reserved_amount는 amount+fee, 종결 상태는 0이어야 한다. completed_at도 종결 여부와 일치한다. BROADCAST/CONFIRMED는 provider_transaction_id 필수다. first version은 출금 한 건당 외부 거래 한 건이며 (network_code,provider_transaction_id)는 NULL 제외 UNIQUE다. 외부 묶음 전송은 후속이다. lease_owner와 lease_until은 함께 NULL 또는 함께 존재한다.

V12에서는 (account_id,asset_code)가 balances를 참조하도록 FK를 추가했다. 출금 상태를 만들기 전에 잔고 행이 존재해야 한다.

계정 상태 ACTIVE, 본인 소유, 허용 자산·네트워크, 주소 형식, 최소/최대 수령량과 잔고를 신청 명령에서 검증한다. TRADING_BLOCKED 상태에서는 신규 출금도 차단하는 보수적인 초기 정책을 택하며 기존 출금의 조회·취소·복구는 허용한다. 실제 출금 제한 상태는 별도 정책 확정 후 분리한다.

## 6. withdrawal_attempts — HTTP 실행별 기록

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | UUID, PK | 실행 UUID |
| withdrawal_id | UUID, FK withdrawals | 출금 |
| attempt_number | INTEGER > 0 | 전송 확보 시도 번호 |
| operation | VARCHAR(16) | SEND 또는 LOOKUP |
| root_uuid, parent_uuid | UUID | 신청 흐름 연결 |
| started_at | TIMESTAMPTZ | 시도 시작 |
| completed_at? | TIMESTAMPTZ | 시도 결과 저장 |
| outcome | VARCHAR(16) | RUNNING, ACCEPTED, CONFIRMED, NOT_FOUND, REJECTED, UNKNOWN |
| http_status? | SMALLINT | 응답 코드 |
| error_code? | VARCHAR(64) | 정해진 오류 코드 |
| provider_transaction_id? | VARCHAR(256) | 조회·접수 결과 거래 ID |

UNIQUE(withdrawal_id,attempt_number). 조회도 새로운 시도 번호를 확보한다. RUNNING만 completed_at NULL을 허용한다. UNKNOWN은 전송 실패 확정이 아니다. 토큰·개인키·응답 원문·전체 주소는 실행 로그에 넣지 않는다. 정상화된 주소는 권한 있는 DB·상세 화면에서만 조회한다.

## 7. transfer_events — 업무 전이의 감사 증거

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | UUID | 이벤트 ID |
| deposit_id? | UUID, FK deposits | 입금인 경우 |
| withdrawal_id? | UUID, FK withdrawals | 출금인 경우 |
| command_id | UUID, UNIQUE, FK commands | 전이를 확정한 명령 |
| from_status? | VARCHAR(24) | 최초 등록은 NULL |
| to_status | VARCHAR(24) | 확정한 상태 |
| reason_code | VARCHAR(64) | 전이 원인 |
| occurred_at | TIMESTAMPTZ | 명령 기준 시각 |

정확히 한 입금 또는 출금을 가리키도록 CHECK한다. 첫 구현은 명령 한 개당 상태 전이 한 건이다. HTTP의 단순 조회 결과는 attempts에, 실제 업무 상태 변경은 events에 남긴다. 관리자 승인·거절은 기존 admin_audit_logs도 같은 트랜잭션에 남긴다.

## 기존 스키마·코드 변경 목록

- accounts.kind에 EXTERNAL_CLEARING 추가. balances의 음수 available 허용을 TEST_FUNDING과 이 계정으로 제한한다. 비고객 reserved=0 원칙은 유지한다. TradingMapper.moveBalance의 비음수 조건도 이 계정 종류에 한해 수정한다. 고객 음수 허용으로 넓히지 않는다.
- commands.command_type과 TradingRequest에 관찰·입금 반영·출금 신청/승인/거절/취소·전송 확보/결과 반영 명령을 추가한다. HTTP 응답에서 곧바로 잔고를 수정하지 않는다.
- SYSTEM principal이 외부 관찰·작업 명령을 실행한다. 고객·관리자 명령에는 기존 actor_id+request_id+payload_hash 중복 규칙을 적용한다. 같은 키 다른 본문은 거절한다. SYSTEM도 관찰/시도별 안정적인 키를 사용하고 입금 자연 키의 UNIQUE를 최종 방어선으로 둔다.
- LedgerWriter는 유지하고 type CHECK에 DEPOSIT_CREDIT, WITHDRAWAL_RESERVE, WITHDRAWAL_RELEASE, WITHDRAWAL_SETTLE을 추가한다. 원장 행은 기존 명령 시각 파티션을 사용한다. 입출금 테이블의 command_id로 원장과 연결한다.
- TradingMapper의 복구 예약 대사, 관리자 대사, 테스트의 주문 예약 합계를 주문+출금 합계로 변경한다. BalanceMapper의 total=available+reserved는 유지한다.
- 기존 ORDER_RESULT Outbox에 입출금 본문을 넣지 않는다. 고객 알림 연동은 별도 destination 계약 후 추가한다. 이번 출금 작업자는 withdrawals와 attempts를 사용한다.
- V13의 관리자 변경 권한은 기존 명명 방식에 맞춰 WITHDRAWAL_APPROVE, WITHDRAWAL_REJECT로 구현했다. V14에서 WITHDRAWAL_READ 조회 권한을 추가했다. 고객 취소·조회는 소유자와 scope를 검증한다. 계정 생성·주소 배정은 첫 실습 seed로 제공한다.

## 트랜잭션 경계와 복구

동일 거래 큐에 모든 상태 변경 명령을 보낸다. 엔진 소유권·순번 확인 → 중복 확인 → 입출금 행 잠금 → 전이 검증 → 필요하면 원장·잔고 변경 → 상태·명령 결과·events·감사 저장 → 커밋 순서다. 기존 엔진의 FAILED 시 후속 거래 중단 규칙을 유지한다.

작업자는 후보 ID를 읽고 ClaimWithdrawal 명령을 보낸다. 다른 작업자와 경합해도 명령 내부 상태·lease 검증으로 한 시도만 확보한다. 확보 결과가 불명확하면 HTTP를 시작하지 않고 같은 명령 키로 확정 결과를 확인한다. 외부 호출 뒤 결과도 별도 명령으로 넣는다. 완료 저장은 attempt_number+lease_owner를 확인한다. 만료 후 이전 결과를 무조건 적용하지 않고 고정 transfer_key 조회로 복구한다.

전송 lease 만료는 환불 조건이 아니다. 모의 지갑이 보관하는 키·거래 결과도 재시작 후 유지해야 한다. 원장과 잔고를 변경한 명령의 DB 커밋이 불명확하면 기존 commands 조회로 확인한다.

## 조회와 대용량 준비

- 고객 입출금 목록: (account_id,created_at DESC,id DESC), 기간+마지막 시각/ID 커서, LIMIT 51로 50건 반환.
- 관리자 상태 목록: (status,created_at,id), 기간 필수. 실제 사용 조건에 맞춰 SQL을 분리한다.
- 출금 작업 후보: (next_check_at,id) 부분 인덱스, APPROVED/SENDING/UNKNOWN/BROADCAST만 대상으로 한다. REQUESTED는 운영 대기 목록에서 별도 점검한다.
- 입금 확인 후보: (updated_at,id) 부분 인덱스, DETECTED 대상. 반복 전체 스캔을 피하도록 소규모 배치 조회와 재조회 간격을 둔다. HELD/REVIEW_REQUIRED는 자동 재반영하지 않는다.
- 출금 시도: (withdrawal_id,attempt_number DESC). 업무 이력은 (deposit_id,occurred_at,id) 및 (withdrawal_id,occurred_at,id).
- 예약 대사: (account_id,asset_code) 부분 인덱스 WHERE reserved_amount > 0.

COUNT/OFFSET, 목록에서 큰 본문 조인, 임의 정렬 문자열을 사용하지 않는다. 상태 필터의 커서 조회는 고정 스냅샷이 아니며 페이지 사이 상태가 바뀔 수 있다. 이 인덱스 설계는 성능 검증 완료를 뜻하지 않는다. 중복 키의 보존 계약 없이 이력을 삭제하지 않는다.

## 구현 완료를 판단할 테스트

1. 동일 입금 반복·동시 관찰 → 잔고와 원장 반영 1회. 같은 해시의 다른 event_index는 별도 입금.
2. 주소·메모·자산 불일치, 부족한 확인 횟수 → 잔고 변화 없음. 동일 자연 키의 다른 금액 → 충돌 처리.
3. 반영 전 확인 횟수 감소 → 미반영. 반영 후 외부 무효 관찰 → 검토 상태, 자동 차감 없음.
4. 잔고 100에서 출금 80과 주문 80 동시 신청 → 둘 다 성공할 수 없음.
5. 출금 10+수수료 1의 신청·취소·거절·확정 원장과 잔고 수치 검증. 수수료 0, 부족 잔고, 최소 단위 오류 포함.
6. 승인/취소 경합 → 합법적인 전이 한 개, 예약 중복 해제 없음.
7. 수신 저장 후 응답 유실·작업자 종료 → 같은 transfer_key 조회/재전송, 모의 지갑 실제 전송 1회.
8. UNKNOWN/NOT_FOUND → 자동 환불 없음. 확정적인 미전송 거절만 해제.
9. SENDING/BROADCAST 중 재시작 → 주문+출금 예약 합으로 엔진 복구 성공. 만료한 시도의 완료 덮어쓰기 차단.
10. 각 금액 변경 직전/직후 장애 → 명령·입출금 상태·원장·잔고의 원자성. 관리자 감사 실패도 전체 롤백.
11. 고객 간 조회·취소 차단, 관리자 권한·CSRF 확인, 주소·토큰 로그 노출 없음.
12. 100만 건 조회 측정, 동률 시각·기간 경계·깊은 커서 검증, 중단 상태 재처리와 학습용 결과 설명.

V12 migration과 원장·예약 호환성은 구현했다. 모의 입금 관찰·확정 내부 명령도 구현했다. 출금 신청·승인·거절·취소 내부 명령도 구현했다. 출금 고객 API·관리자 화면은 구현했다. 모의 출금 자동 작업자·지갑·전송 전이도 구현했다. 모의 입금 수집·확인과 고객/관리자 조회도 구현했다. 실제 외부 연동은 후속이다.

2026-10-16 후속 구현: [모의 지갑 전송·조회·정산·복구](../development/withdrawal-transfer-guide.md)를 추가했습니다. 실제 외부 지갑 연동은 포함하지 않습니다.

V17의 [모의 입금 수집과 조회](../development/deposit-collection-guide.md)는 simulated_wallet 원천의 revision을 사용합니다. 실제 외부 수집 경계와는 구분합니다.
