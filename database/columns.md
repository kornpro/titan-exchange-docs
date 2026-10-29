# 데이터베이스 전체 컬럼 사전

테이블은 기록장 한 장, 행은 기록 한 건, 컬럼은 그 기록의 입력칸입니다. 예를 들어 amount는 금액 칸, created_at은 적은 시각 칸입니다. 아래 사전은 궁금한 칸을 찾아볼 때 사용합니다. 처음부터 모두 외울 필요는 없습니다.


생성 SQL과 함께 관리하는 전체 컬럼 설명이다. 정확한 NULL·CHECK·FK·인덱스 정의는 migration SQL이 기준이다.

## principals

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `kind` | `VARCHAR(16)` | 주체 또는 계정 종류 |
| `issuer` | `VARCHAR(300)` | 인증 정보 발급자 |
| `subject` | `VARCHAR(200)` | 발급자 내부의 사용자 식별자 |
| `enabled` | `BOOLEAN` | 활성 여부 |
| `created_at` | `TIMESTAMPTZ` | 최초 생성 시각 UTC |

## accounts

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `principal_id` | `UUID` | 인증 실행 주체 ID |
| `kind` | `VARCHAR(20)` | 주체 또는 계정 종류 |
| `status` | `VARCHAR(24)` | 현재 상태. 허용값은 SQL CHECK 참조 |
| `created_at` | `TIMESTAMPTZ` | 최초 생성 시각 UTC |

## assets

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `code` | `VARCHAR(20)` | 고유 코드 |
| `decimal_places` | `SMALLINT` | 허용 소수 자릿수 |
| `enabled` | `BOOLEAN` | 활성 여부 |

## markets

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `symbol` | `VARCHAR(45)` | 거래쌍 외부 심볼 |
| `base_asset` | `VARCHAR(20)` | 매매 대상 자산 |
| `quote_asset` | `VARCHAR(20)` | 가격 및 수수료의 결제 자산 |
| `status` | `VARCHAR(12)` | 현재 상태. 허용값은 SQL CHECK 참조 |
| `current_rule_version` | `INTEGER` | 현재 적용 규칙 버전 |
| `created_at` | `TIMESTAMPTZ` | 최초 생성 시각 UTC |
| `updated_at` | `TIMESTAMPTZ` | Java 저장 코드에서 갱신하는 최종 변경 시각 |

## market_rules

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `market_id` | `UUID` | 거래쌍 ID |
| `version` | `INTEGER` | 변경하지 않고 보존하는 규칙 버전 |
| `price_tick` | `decimal_amount` | 가격 최소 입력 단위 |
| `quantity_step` | `decimal_amount` | 수량 최소 입력 단위 |
| `min_order_amount` | `decimal_amount` | 최소 주문 대금 |
| `max_order_amount` | `decimal_amount` | 최대 주문 대금 |
| `max_order_quantity` | `decimal_amount` | 최대 주문 수량 |
| `fee_rate` | `decimal_amount` | 수수료율 |
| `created_at` | `TIMESTAMPTZ` | 최초 생성 시각 UTC |

## balances

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `account_id` | `UUID` | 자산 계정 ID |
| `account_kind` | `VARCHAR(20)` | 계정 종류. 복합 FK로 계정 테이블과 일치 |
| `asset_code` | `VARCHAR(20)` | 자산 코드 |
| `available` | `decimal_amount` | 사용 가능 자산량 |
| `reserved` | `decimal_amount` | 예약 자산량 |
| `updated_at` | `TIMESTAMPTZ` | Java 저장 코드에서 갱신하는 최종 변경 시각 |

## commands

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `actor_id` | `UUID` | 명령 실행 주체 ID |
| `request_id` | `VARCHAR(128)` | 실행 주체 범위의 중복 방지 키 |
| `command_type` | `VARCHAR(40)` | 명령 종류 |
| `payload_hash` | `CHAR(64)` | 정규화 명령의 SHA-256 소문자 16진수 |
| `command_sequence` | `BIGINT` | 엔진 명령 처리 순번 |
| `status` | `VARCHAR(12)` | 현재 상태. 허용값은 SQL CHECK 참조 |
| `result_code` | `VARCHAR(64)` | 확정 업무 결과 코드 |
| `result_http_status` | `SMALLINT` | 재요청에 반환할 업무 HTTP 상태 |
| `root_uuid` | `UUID` | 최초 요청 UUID |
| `execution_uuid` | `UUID` | 명령 실행 구간 UUID |
| `parent_uuid` | `UUID` | 상위 실행 구간 UUID. 부모가 HTTP 로그에만 존재할 수 있어 FK 없음 |
| `received_at` | `TIMESTAMPTZ` | 최초 요청 수신 시각 |
| `recorded_at` | `TIMESTAMPTZ` | 명령에서 고정한 UTC 기준 시각 및 파티션 키. 커밋 완료 시각은 아님 |

## command_results

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `command_id` | `UUID` | 확정 명령 ID |
| `response_body` | `JSONB` | 확정 응답 본문. 현재 호출 추적값은 응답 조립 시 별도 주입 |

## engine_state

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `SMALLINT` | 단일 엔진 상태 행. 값은 1 |
| `epoch` | `BIGINT` | 엔진 소유 세대 |
| `owner_uuid` | `UUID` | 현재 엔진 소유 인스턴스 |
| `last_command_sequence` | `BIGINT` | 마지막으로 확정 처리한 명령 순번 |
| `updated_at` | `TIMESTAMPTZ` | Java 저장 코드에서 갱신하는 최종 변경 시각 |

## orders

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `account_id` | `UUID` | 자산 계정 ID |
| `market_id` | `UUID` | 거래쌍 ID |
| `market_rule_version` | `INTEGER` | 주문에 적용한 규칙 버전 |
| `created_command_id` | `UUID` | 주문 생성 명령 |
| `last_command_id` | `UUID` | 주문 상태의 최종 변경 명령 |
| `side` | `VARCHAR(4)` | BUY 또는 SELL |
| `limit_price` | `decimal_amount` | 지정가 |
| `original_quantity` | `decimal_amount` | 원래 주문 수량 |
| `filled_quantity` | `decimal_amount` | 누적 체결 수량 |
| `canceled_quantity` | `decimal_amount` | 취소 수량 |
| `remaining_quantity` | `decimal_amount` | 미체결 잔여 수량 |
| `reserved_asset` | `VARCHAR(20)` | 주문 예약 자산. 매수는 결제 자산, 매도는 판매 자산 |
| `reserved_amount` | `decimal_amount` | 해당 주문의 현재 예약 자산량 |
| `priority_sequence` | `BIGINT` | 주문 접수 우선순위. Java에서 생성 명령 순번 사용 |
| `status` | `VARCHAR(24)` | 현재 상태. 허용값은 SQL CHECK 참조 |
| `created_at` | `TIMESTAMPTZ` | 최초 생성 시각 UTC |
| `updated_at` | `TIMESTAMPTZ` | Java 저장 코드에서 갱신하는 최종 변경 시각 |

## trades

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `recorded_at` | `TIMESTAMPTZ` | 명령에서 고정한 UTC 기준 시각 및 파티션 키. 커밋 완료 시각은 아님 |
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `command_id` | `UUID` | 확정 명령 ID |
| `match_index` | `INTEGER` | 명령 내 체결 순번 |
| `market_id` | `UUID` | 거래쌍 ID |
| `buyer_order_id` | `UUID` | 매수 주문 ID. BUY 방향은 Java에서 검증 |
| `seller_order_id` | `UUID` | 매도 주문 ID. SELL 방향은 Java에서 검증 |
| `maker_side` | `VARCHAR(4)` | 주문장에 먼저 있던 주문의 방향 |
| `price` | `decimal_amount` | 체결 가격 |
| `quantity` | `decimal_amount` | 체결 수량 |
| `quote_amount` | `decimal_amount` | 가격과 수량을 곱한 정확한 대금 |
| `buyer_fee` | `decimal_amount` | 매수자 결제 자산 수수료 |
| `seller_fee` | `decimal_amount` | 매도자 결제 자산 수수료 |

## account_trades

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `recorded_at` | `TIMESTAMPTZ` | 명령에서 고정한 UTC 기준 시각 및 파티션 키. 커밋 완료 시각은 아님 |
| `trade_id` | `UUID` | 체결 ID. 외래 키에는 기준 시각을 함께 사용 |
| `account_id` | `UUID` | 자산 계정 ID |
| `side` | `VARCHAR(4)` | BUY 또는 SELL |

## ledger_transactions

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `recorded_at` | `TIMESTAMPTZ` | 명령에서 고정한 UTC 기준 시각 및 파티션 키. 커밋 완료 시각은 아님 |
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `command_id` | `UUID` | 확정 명령 ID |
| `operation_index` | `INTEGER` | 명령 내 원장 이동 묶음 순번 |
| `trade_id` | `UUID` | 체결 ID. 외래 키에는 기준 시각을 함께 사용 |
| `order_id` | `UUID` | 관련 주문 ID |
| `type` | `VARCHAR(32)` | 업무 종류. SQL CHECK 참조 |

## ledger_entries

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `recorded_at` | `TIMESTAMPTZ` | 명령에서 고정한 UTC 기준 시각 및 파티션 키. 커밋 완료 시각은 아님 |
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `ledger_transaction_id` | `UUID` | 원장 이동 묶음 ID |
| `entry_index` | `INTEGER` | 원장 묶음 내 항목 순번 |
| `account_id` | `UUID` | 자산 계정 ID |
| `asset_code` | `VARCHAR(20)` | 자산 코드 |
| `bucket` | `VARCHAR(12)` | AVAILABLE 또는 RESERVED |
| `amount` | `decimal_amount` | 부호 있는 자산 증감량. 0은 저장하지 않음 |

## transaction_events

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `recorded_at` | `TIMESTAMPTZ` | 명령에서 고정한 UTC 기준 시각 및 파티션 키. 커밋 완료 시각은 아님 |
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `command_id` | `UUID` | 확정 명령 ID |
| `transaction_sequence` | `INTEGER` | 명령 내 확정 업무 이력 순번. 로그 sequence와 별개 |
| `event_type` | `VARCHAR(64)` | 업무 이벤트 이름 |
| `root_uuid` | `UUID` | 최초 요청 UUID |
| `uuid` | `UUID` | 현재 실행 구간 UUID |
| `parent_uuid` | `UUID` | 상위 실행 구간 UUID. 부모가 HTTP 로그에만 존재할 수 있어 FK 없음 |
| `details` | `JSONB` | 허용된 업무 상세. 비밀값 제외 |

## outbox

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `event_recorded_at` | `TIMESTAMPTZ` | 원인 이벤트의 파티션 기준 시각 |
| `event_id` | `UUID` | 원인 업무 이벤트 ID |
| `destination` | `VARCHAR(100)` | 설정에서 해석하는 발송 대상 코드. 임의 URL 입력 금지 |
| `delivery_key` | `UUID` | 외부 재시도 간 유지하는 중복 방지 키 |
| `root_uuid` | `UUID` | 최초 요청 UUID |
| `parent_uuid` | `UUID` | 상위 실행 구간 UUID. 부모가 HTTP 로그에만 존재할 수 있어 FK 없음 |
| `status` | `VARCHAR(16)` | 현재 상태. 허용값은 SQL CHECK 참조 |
| `attempt_count` | `INTEGER` | 확보한 발송 시도 수 |
| `max_attempts` | `INTEGER` | 누적 시도 상한. 수동 재예약 시 현재 횟수+1로 설정 |
| `next_attempt_at` | `TIMESTAMPTZ` | 다음 시도가 가능한 시각 |
| `lease_owner` | `UUID` | 현재 발송 실행 소유 토큰 |
| `lease_until` | `TIMESTAMPTZ` | 소유권 만료 시각 |
| `created_at` | `TIMESTAMPTZ` | 최초 생성 시각 UTC |
| `completed_at` | `TIMESTAMPTZ` | 종료 시각 |

## outbox_payloads

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `outbox_id` | `UUID` | 발송 작업 ID |
| `body` | `JSONB` | 발송 본문. 인증 비밀은 별도 설정에서 제공 |

## outbox_attempts

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `outbox_id` | `UUID` | 발송 작업 ID |
| `attempt_number` | `INTEGER` | 작업 내 시도 순번 |
| `uuid` | `UUID` | 현재 실행 구간 UUID |
| `root_uuid` | `UUID` | 최초 요청 UUID |
| `parent_uuid` | `UUID` | 상위 실행 구간 UUID. 부모가 HTTP 로그에만 존재할 수 있어 FK 없음 |
| `started_at` | `TIMESTAMPTZ` | 실행 시작 시각 |
| `completed_at` | `TIMESTAMPTZ` | 종료 시각 |
| `outcome` | `VARCHAR(16)` | 실행 결과 또는 RUNNING |
| `http_status` | `SMALLINT` | 외부 HTTP 응답 코드. 응답 없으면 NULL |
| `error_code` | `VARCHAR(64)` | 안전한 오류 분류 코드 |

## admins

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `principal_id` | `UUID` | 인증 실행 주체 ID |
| `display_name` | `VARCHAR(100)` | 관리자 표시 이름 |
| `enabled` | `BOOLEAN` | 활성 여부 |
| `created_at` | `TIMESTAMPTZ` | 최초 생성 시각 UTC |

## admin_roles

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `code` | `VARCHAR(40)` | 고유 코드 |
| `name` | `VARCHAR(100)` | 이름 또는 처리기 식별자 |

## admin_permissions

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `code` | `VARCHAR(64)` | 고유 코드 |
| `description` | `VARCHAR(200)` | 기능 권한 설명 |

## admin_role_members

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `admin_id` | `UUID` | 관리자 ID. 인증 전 실패는 NULL 허용 |
| `role_id` | `UUID` | 역할 ID |

## admin_role_permissions

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `role_id` | `UUID` | 역할 ID |
| `permission_code` | `VARCHAR(64)` | 기능 권한 코드 |

## admin_audit_logs

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `occurred_at` | `TIMESTAMPTZ` | 감사 발생 시각 UTC 및 파티션 키 |
| `id` | `UUID` | 행 식별자. 파티션 테이블에서는 기준 시각과 복합 PK |
| `admin_id` | `UUID` | 관리자 ID. 인증 전 실패는 NULL 허용 |
| `command_id` | `UUID` | 확정 명령 ID |
| `action` | `VARCHAR(64)` | 관리자 작업 코드 |
| `target_type` | `VARCHAR(40)` | 작업 대상 종류 |
| `target_id` | `VARCHAR(128)` | 작업 대상 식별자 |
| `reason` | `VARCHAR(1000)` | 조치 사유. 변경 작업의 필수 여부는 Java에서 검사 |
| `outcome` | `VARCHAR(16)` | 실행 결과 또는 RUNNING |
| `before_values` | `JSONB` | 허용된 변경 전 값 |
| `after_values` | `JSONB` | 허용된 변경 후 값 |
| `error_code` | `VARCHAR(64)` | 안전한 오류 분류 코드 |
| `root_uuid` | `UUID` | 최초 요청 UUID |
| `uuid` | `UUID` | 현재 실행 구간 UUID |
| `parent_uuid` | `UUID` | 상위 실행 구간 UUID. 부모가 HTTP 로그에만 존재할 수 있어 FK 없음 |
| `client_ip` | `INET` | 신뢰된 프록시 정책으로 확인한 접속 IP |

## market_daily_stats

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `day_utc` | `DATE` | UTC 집계 기준 일자 |
| `market_id` | `UUID` | 거래쌍 ID |
| `trade_count` | `BIGINT` | 체결 건수 |
| `base_volume` | `decimal_amount` | 기준 자산 거래량 합 |
| `quote_volume` | `decimal_amount` | 결제 자산 거래 대금 합 |
| `fee_total` | `decimal_amount` | 결제 자산 양측 수수료 합 |
| `updated_at` | `TIMESTAMPTZ` | Java 저장 코드에서 갱신하는 최종 변경 시각 |

## projection_checkpoints

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `name` | `VARCHAR(100)` | 이름 또는 처리기 식별자 |
| `last_command_sequence` | `BIGINT` | 마지막으로 확정 처리한 명령 순번 |
| `updated_at` | `TIMESTAMPTZ` | Java 저장 코드에서 갱신하는 최종 변경 시각 |

## admin_outbox_retries

V5에서 추가한 관리자 재시도 결과입니다. PK는 `(admin_id,request_id)`입니다.

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `admin_id` | `UUID` | 요청 관리자. admins FK |
| `request_id` | `VARCHAR(128)` | 관리자별 중복 방지 키 |
| `outbox_id` | `UUID` | 재예약 대상. 없는 대상의 거절도 보존하므로 FK 없음 |
| `reason` | `VARCHAR(1000)` | 필수 변경 사유 |
| `code` | `VARCHAR(40)` | 확정 결과. RETRY_PENDING은 트랜잭션 내부에서만 사용 |
| `root_uuid` | `UUID` | 관리자 요청 흐름 UUID |
| `uuid` | `UUID` | 재예약 실행 UUID |
| `created_at` | `TIMESTAMPTZ` | 요청 기록 시각 |


## balance_reconciliation_runs (V7)

수동 잔고 대사의 당시 비교값을 보존합니다. 결과의 일치 여부는 저장 금액으로 계산합니다.

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 보고서 PK |
| `admin_id` | `UUID` | 실행 관리자 FK |
| `request_id` | `UUID` | 실행자별 중복 방지 요청 ID |
| `account_id` | `UUID` | 점검 계정 FK |
| `asset_code` | `VARCHAR(20)` | 점검 자산 FK |
| `checked_at` | `TIMESTAMPTZ` | 비교 스냅샷 트랜잭션 기준 시각 |
| `recorded_at` | `TIMESTAMPTZ` | 저장 시각, DB clock_timestamp() |
| `entry_count` | `BIGINT` | 비교에 포함된 원장 항목 수, 0 이상 |
| `expected_available` | `NUMERIC` | 사용 가능 원장 누적액 |
| `actual_available` | `NUMERIC` | 당시 사용 가능 잔고 |
| `expected_reserved` | `NUMERIC` | 예약 원장 누적액 |
| `actual_reserved` | `NUMERIC` | 당시 예약 잔고 |
| `root_uuid` | `UUID` | 전체 로그 흐름 |
| `uuid` | `UUID` | 저장 실행 로그 |

`(admin_id,request_id)` UNIQUE와 `(account_id,asset_code,recorded_at,id)` 검색 인덱스를 사용합니다. 수정·삭제 API는 제공하지 않습니다.


## balance_check_batches (V8)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `UUID` | 회차 PK |
| `status` | `VARCHAR(20)` | RUNNING / COMPLETED / WITH_ERRORS |
| `started_at` | `TIMESTAMPTZ` | 회차 시작 |
| `completed_at` | `TIMESTAMPTZ` | 회차 종료, 진행 중 NULL |
| `upper_account` | `UUID` | 시작 시 잔고 키 상한 계정 |
| `upper_asset` | `VARCHAR(20)` | 시작 시 잔고 키 상한 자산 |
| `after_account` | `UUID` | 마지막 커밋한 계정 |
| `after_asset` | `VARCHAR(20)` | 마지막 커밋한 자산 |
| `checked_count` | `BIGINT` | 처리 건수, 실패 포함 |
| `mismatch_count` | `BIGINT` | 금액 불일치 건수 |
| `error_count` | `BIGINT` | 비교 실패 건수 |
| `root_uuid` | `UUID` | 회차 전체 로그 루트 |

진행 중 회차는 부분 UNIQUE 인덱스로 하나만 허용합니다. 시작 시각·ID와 최근 종료 시각 검색 인덱스를 사용합니다.

## balance_check_issues (V8)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `batch_id` | `UUID` | 회차 FK, 복합 PK |
| `account_id` | `UUID` | 당시 계정, 복합 PK |
| `asset_code` | `VARCHAR(20)` | 당시 자산, 복합 PK |
| `outcome` | `VARCHAR(20)` | MISMATCH / ERROR |
| `checked_at` | `TIMESTAMPTZ` | 점검 기준 또는 오류 기록 시각 |
| `entry_count` | `BIGINT` | 원장 항목 수, ERROR이면 NULL |
| `expected_available` | `NUMERIC` | 사용 가능 원장 합계, ERROR이면 NULL |
| `actual_available` | `NUMERIC` | 당시 사용 가능 잔고, ERROR이면 NULL |
| `expected_reserved` | `NUMERIC` | 예약 원장 합계, ERROR이면 NULL |
| `actual_reserved` | `NUMERIC` | 당시 예약 잔고, ERROR이면 NULL |
| `error_code` | `VARCHAR(100)` | 오류 유형, MISMATCH이면 NULL |
| `uuid` | `UUID` | 개별 실행 로그 UUID |


### balance_check_batches 추가 컬럼 (V9)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `last_progress_at` | `TIMESTAMPTZ`, NULL 가능 | 시작·진행·종료를 기록한 DB 시각. 커서와 함께 커밋하며 과거 진행 중 회차는 NULL 유지 |


## balance_issue_notes (V10)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| `id` | `BIGINT IDENTITY` | 기록 PK, 항목별 커서 |
| `admin_id` | `UUID` | 로그인한 작성자 FK |
| `request_id` | `UUID` | 작성자별 중복 방지 요청 |
| `batch_id` | `UUID` | 원래 점검 회차 |
| `account_id` | `UUID` | 원래 점검 계정 |
| `asset_code` | `VARCHAR(20)` | 원래 점검 자산 |
| `kind` | `VARCHAR(20)` | ACKNOWLEDGED 또는 ACTION_NOTE |
| `memo` | `VARCHAR(2000)` | 일반 텍스트 확인·조치 설명 |
| `created_at` | `TIMESTAMPTZ` | DB 저장 시각 |
| `root_uuid` | `UUID` | 기록 요청 전체 로그 |
| `uuid` | `UUID` | 기록 실행 로그 |

문제 테이블의 (batch_id,account_id,asset_code)를 참조하는 복합 FK, (admin_id,request_id) UNIQUE와 항목·id 검색 인덱스를 사용합니다. 변경·삭제 API는 없습니다.

## operational_alerts (V11)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | UUID | 경보 PK, 수신 중복 방지 키, 경보 로그 root_uuid |
| kind | VARCHAR(40) | 불일치·점검 오류·정체·Outbox 실패 종류 |
| source_id | UUID | 원인 점검 회차 또는 Outbox ID, kind와 함께 UNIQUE |
| created_at | TIMESTAMPTZ | 경보 등록 시각 |
| sent_at | TIMESTAMPTZ NULL | 수신 서버 2xx 응답 후 완료 기록 시각 |
| next_attempt_at | TIMESTAMPTZ | 다음 확보 가능 시각, 확보 후 60초 뒤로 변경 |
| attempt_count | INTEGER | 확보한 시도 번호, 오래된 시도의 완료 차단에 사용 |

## V12 입출금 저장 기반

아래는 테스트 DB에 적용한 실제 컬럼입니다. 상태 전이 서비스는 후속 구현입니다.

### transfer_networks

| 컬럼 | 타입 | NULL 허용 | 의미 |
|---|---|---|---|
| code | character varying(32) | 아니오 | 네트워크 코드 |
| enabled | boolean | 아니오 | 신규 접수 허용 |
| created_at | timestamp with time zone | 아니오 | 생성 시각 |

### asset_transfer_rules

| 컬럼 | 타입 | NULL 허용 | 의미 |
|---|---|---|---|
| asset_code | character varying(20) | 아니오 | 자산 코드 |
| network_code | character varying(32) | 아니오 | 네트워크 코드 |
| version | integer | 아니오 | 불변 규칙 버전 |
| deposit_confirmations | integer | 아니오 | 입금 확인 횟수 기준 |
| withdrawal_confirmations | integer | 아니오 | 출금 확인 횟수 기준 |
| minimum_withdrawal | exchange.decimal_amount | 아니오 | 최소 수령량 |
| maximum_withdrawal | exchange.decimal_amount | 아니오 | 최대 수령량 |
| withdrawal_fee | exchange.decimal_amount | 아니오 | 고객 출금 수수료 |
| created_at | timestamp with time zone | 아니오 | 생성 시각 |

### deposit_addresses

| 컬럼 | 타입 | NULL 허용 | 의미 |
|---|---|---|---|
| id | uuid | 아니오 | 행 식별자 |
| account_id | uuid | 아니오 | 고객 계정 |
| asset_code | character varying(20) | 아니오 | 자산 코드 |
| network_code | character varying(32) | 아니오 | 네트워크 코드 |
| address | character varying(256) | 아니오 | 정규화된 주소 |
| memo | character varying(128) | 아니오 | 메모, 없음은 빈 문자열 |
| enabled | boolean | 아니오 | 신규 접수 허용 |
| created_at | timestamp with time zone | 아니오 | 생성 시각 |

### deposits

| 컬럼 | 타입 | NULL 허용 | 의미 |
|---|---|---|---|
| id | uuid | 아니오 | 행 식별자 |
| network_code | character varying(32) | 아니오 | 네트워크 코드 |
| asset_code | character varying(20) | 아니오 | 자산 코드 |
| transaction_hash | character varying(256) | 아니오 | 외부 거래 해시 |
| event_index | bigint | 아니오 | 거래 내 이벤트 위치 |
| address | character varying(256) | 아니오 | 정규화된 주소 |
| memo | character varying(128) | 아니오 | 메모, 없음은 빈 문자열 |
| deposit_address_id | uuid | 예 | 배정 입금 주소 |
| account_id | uuid | 예 | 고객 계정 |
| rule_version | integer | 예 | 적용 규칙 버전 |
| amount | exchange.decimal_amount | 아니오 | 입금량 또는 외부 수령량 |
| confirmations | integer | 아니오 | 최근 확인 횟수 |
| block_reference | character varying(256) | 예 | 최근 모의 블록 ID |
| status | character varying(24) | 아니오 | 업무 상태, 허용 값은 SQL CHECK 참조 |
| reason_code | character varying(64) | 예 | 정해진 업무 사유 코드 |
| credit_command_id | uuid | 예 | 입금 반영 명령 |
| root_uuid | uuid | 아니오 | 최초 업무 흐름 UUID |
| parent_uuid | uuid | 아니오 | 생산자 실행 UUID |
| created_at | timestamp with time zone | 아니오 | 생성 시각 |
| updated_at | timestamp with time zone | 아니오 | 최근 변경 시각 |

### withdrawals

| 컬럼 | 타입 | NULL 허용 | 의미 |
|---|---|---|---|
| id | uuid | 아니오 | 행 식별자 |
| account_id | uuid | 아니오 | 고객 계정 |
| asset_code | character varying(20) | 아니오 | 자산 코드 |
| network_code | character varying(32) | 아니오 | 네트워크 코드 |
| rule_version | integer | 아니오 | 적용 규칙 버전 |
| address | character varying(256) | 아니오 | 정규화된 주소 |
| memo | character varying(128) | 아니오 | 메모, 없음은 빈 문자열 |
| amount | exchange.decimal_amount | 아니오 | 입금량 또는 외부 수령량 |
| fee | exchange.decimal_amount | 아니오 | 고객 수수료 스냅샷 |
| reserved_amount | exchange.decimal_amount | 아니오 | 현재 출금 예약금 |
| status | character varying(24) | 아니오 | 업무 상태, 허용 값은 SQL CHECK 참조 |
| request_command_id | uuid | 아니오 | 최초 출금 신청 명령 |
| last_command_id | uuid | 아니오 | 최근 상태 변경 명령 |
| transfer_key | uuid | 아니오 | 전 기간 외부 전송 중복 방지 키 |
| provider_transaction_id | character varying(256) | 예 | 외부 거래 ID |
| attempt_count | integer | 아니오 | 확보 시도 번호 |
| lease_owner | uuid | 예 | 현재 작업 소유자 |
| lease_until | timestamp with time zone | 예 | 작업 확보 만료 |
| next_check_at | timestamp with time zone | 아니오 | 다음 전송·조회 후보 시각 |
| root_uuid | uuid | 아니오 | 최초 업무 흐름 UUID |
| parent_uuid | uuid | 아니오 | 생산자 실행 UUID |
| created_at | timestamp with time zone | 아니오 | 생성 시각 |
| updated_at | timestamp with time zone | 아니오 | 최근 변경 시각 |
| completed_at | timestamp with time zone | 예 | 종결 또는 시도 완료 시각 |

### withdrawal_attempts

| 컬럼 | 타입 | NULL 허용 | 의미 |
|---|---|---|---|
| id | uuid | 아니오 | 행 식별자 |
| withdrawal_id | uuid | 아니오 | 관련 출금 ID |
| attempt_number | integer | 아니오 | 전송·조회 시도 번호 |
| operation | character varying(16) | 아니오 | SEND 또는 LOOKUP |
| root_uuid | uuid | 아니오 | 최초 업무 흐름 UUID |
| parent_uuid | uuid | 아니오 | 생산자 실행 UUID |
| started_at | timestamp with time zone | 아니오 | 시도 시작 시각 |
| completed_at | timestamp with time zone | 예 | 종결 또는 시도 완료 시각 |
| outcome | character varying(16) | 아니오 | 시도 결과, UNKNOWN은 실패 확정 아님 |
| http_status | smallint | 예 | HTTP 응답 코드 |
| error_code | character varying(64) | 예 | 정해진 오류 코드 |
| provider_transaction_id | character varying(256) | 예 | 외부 거래 ID |

### transfer_events

| 컬럼 | 타입 | NULL 허용 | 의미 |
|---|---|---|---|
| id | uuid | 아니오 | 행 식별자 |
| deposit_id | uuid | 예 | 관련 입금 ID |
| withdrawal_id | uuid | 예 | 관련 출금 ID |
| command_id | uuid | 아니오 | 전이를 확정한 명령 |
| from_status | character varying(24) | 예 | 이전 상태 |
| to_status | character varying(24) | 아니오 | 확정 상태 |
| reason_code | character varying(64) | 아니오 | 정해진 업무 사유 코드 |
| occurred_at | timestamp with time zone | 아니오 | 명령 기준 시각 |

## transfer_check_batches (V18~V19)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | uuid | 회차 ID |
| admin_id | uuid | 요청 관리자 FK |
| request_id | uuid | 관리자별 중복 방지 키 |
| kind | varchar(12) | DEPOSIT 또는 WITHDRAWAL |
| from_time | timestamptz | 대상 생성 기간 시작 포함 |
| to_time | timestamptz | 대상 생성 기간 종료 제외 |
| status | varchar(20) | QUEUED/RUNNING/COMPLETED/WITH_ERRORS |
| created_at | timestamptz | 요청 저장 시각 |
| completed_at | timestamptz | 미완료 시 NULL |
| after_time | timestamptz | 마지막 처리 대상 생성 시각, 시작 전 NULL |
| after_id | uuid | 마지막 처리 대상 UUID, 시작 전 NULL |
| checked_count | bigint | 실패 포함 처리 수 |
| mismatch_count | bigint | 불일치 수 |
| error_count | bigint | 검사 실패 수 |
| root_uuid | uuid | 일괄 점검 로그 루트 |
| last_progress_at | timestamptz | 마지막 결과·커서 저장 시각, 없으면 NULL (V19) |

## transfer_check_results (V18)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| batch_id | uuid | 회차 FK, transfer_id와 복합 PK |
| transfer_id | uuid | 입출금 ID, 논리 참조 |
| target_created_at | timestamptz | 당시 대상 생성 시각, 페이지 정렬 |
| outcome | varchar(12) | MATCH/MISMATCH/ERROR |
| checked_at | timestamptz | 항목 검사 시각 |
| report | jsonb | TransferCheck 비교값, ERROR 시 NULL |
| error_code | varchar(100) | 예외 유형, 성공 시 NULL |
| uuid | uuid | 항목 실행 UUID |

## transfer_result_notes (V20)

| 컬럼 | 타입 | 의미 |
|---|---|---|
| id | bigint identity | 기록 번호 PK, 간격이 있을 수 있음 |
| admin_id | uuid | 작성 관리자 FK |
| request_id | uuid | 관리자별 중복 방지 요청 키 |
| batch_id | uuid | 점검 회차, transfer_id와 결과 복합 FK |
| transfer_id | uuid | 저장 결과의 입출금 ID |
| kind | varchar(20) | ACKNOWLEDGED 또는 ACTION_NOTE |
| memo | varchar(2000) | 확인·조치 내용, 공백만 저장 불가 |
| created_at | timestamptz | 기록 저장 시각 |
| root_uuid | uuid | 메모 요청 로그 루트 |
| uuid | uuid | 메모 저장 실행 UUID |


## bitcoin_wallet_openings (V27)

| 입력칸 | 타입 | 쉬운 설명 |
|---|---|---|
| id | bigint identity | 기록 번호. 클수록 최근 기록 |
| wallet_key | varchar(300) | 어떤 regtest 지갑인지 구분하는 RPC 주소 |
| clearing_account_id | uuid | 내부 비교 계정. accounts 참조 |
| previous_id | bigint | 화면에서 확인했던 직전 번호. 최초는 0 |
| amount | numeric(28,8) | 확인한 시작 자금 총액. 0 이상 |
| evidence | varchar(2000) | 어디에서 그 금액을 확인했는지 |
| reason | varchar(1000) | 왜 등록하거나 정정했는지 |
| admin_id | uuid | 기록한 관리자. admins 참조 |
| request_id | uuid | 같은 저장을 다시 보내도 중복 기록하지 않게 하는 번호 |
| created_at | timestamptz | 기록한 시각 |
| root_uuid | uuid | 전체 요청 흐름의 로그 번호 |
| uuid | uuid | 이번 저장 작업의 로그 번호 |

관리자+요청 번호는 유일합니다. 지갑 주소+청산 계정+기록 번호의 인덱스로 최신값과 이전 50건을 읽습니다. previous_id의 최신 여부는 저장 서비스가 DB 잠금 안에서 검사합니다.
