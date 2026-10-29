# 데이터베이스 관계도

업무상 관계를 표시합니다. 최소 행 개수 등은 모두 DB 제약으로 강제되는 것은 아니며 상세 제약은 소스 migration을 확인합니다.

```mermaid
erDiagram
    admins ||--o{ bitcoin_wallet_openings : records
    accounts ||--o{ bitcoin_wallet_openings : compares
    balance_check_issues ||--o{ balance_issue_notes : reviewed
    admins ||--o{ balance_issue_notes : writes
    balance_check_batches ||--o{ balance_check_issues : records
    principals ||--o| accounts : owns
    principals ||--o| admins : authenticates
    principals ||--o{ commands : submits
    accounts ||--o{ balances : holds
    assets ||--o{ balances : denominates
    assets ||--o{ markets : base_or_quote
    markets ||--|{ market_rules : versions
    market_rules ||--o{ orders : governs
    accounts ||--o{ orders : places
    commands ||--o| command_results : returns
    commands ||--o| orders : creates
    orders ||--o{ trades : buyer_or_seller
    commands ||--o{ trades : executes
    trades ||--|{ account_trades : indexes
    accounts ||--o{ account_trades : finds
    commands ||--o{ ledger_transactions : causes
    trades o|--o{ ledger_transactions : settles
    orders o|--o{ ledger_transactions : reserves_or_releases
    ledger_transactions ||--|{ ledger_entries : contains
    balances ||--o{ ledger_entries : changes
    commands ||--o{ transaction_events : records
    transaction_events ||--o{ outbox : delivers
    outbox ||--o| outbox_payloads : body
    outbox ||--o{ outbox_attempts : retries
    admins ||--o{ balance_reconciliation_runs : checks
    accounts ||--o{ balance_reconciliation_runs : compared
    assets ||--o{ balance_reconciliation_runs : denominates
    admins ||--o{ admin_outbox_retries : requests
    admins ||--o{ admin_role_members : assigned
    admin_roles ||--o{ admin_role_members : includes
    admin_roles ||--o{ admin_role_permissions : grants
    admin_permissions ||--o{ admin_role_permissions : permits
    admins o|--o{ admin_audit_logs : performs
    commands o|--o{ admin_audit_logs : tracks
    markets ||--o{ market_daily_stats : aggregates
    transfer_networks ||--o{ asset_transfer_rules : configures
    assets ||--o{ asset_transfer_rules : defines
    accounts ||--o{ deposit_addresses : owns
    deposit_addresses o|--o{ deposits : receives
    asset_transfer_rules ||--o{ withdrawals : governs
    accounts ||--o{ withdrawals : requests
    withdrawals ||--o{ withdrawal_attempts : attempts
    deposits o|--o{ transfer_events : records
    withdrawals o|--o{ transfer_events : records
    commands ||--o| transfer_events : commits
    operational_alerts {
        uuid id PK
        string kind
        uuid source_id
        timestamp sent_at
        timestamp next_attempt_at
        int attempt_count
    }
    engine_state {
        smallint id PK
        bigint epoch
        bigint last_command_sequence
    }
    projection_checkpoints {
        string name PK
        bigint last_command_sequence
    }
```

admin_outbox_retries.outbox_id는 업무상 Outbox를 가리키지만, 없는 ID에 대한 거절 결과도 보존하므로 FK가 없습니다.

operational_alerts.source_id는 kind에 따라 balance_check_batches 또는 outbox를 가리키는 논리 참조이며 FK는 없습니다.

## 입출금 점검 이력 (V18)

```mermaid
erDiagram
    admins ||--o{ transfer_check_batches : requests
    transfer_check_batches ||--o{ transfer_check_results : preserves
```

transfer_check_results.transfer_id는 회차의 kind에 따라 deposits 또는 withdrawals를 가리키는 논리 참조다. report는 검사 당시의 비교값이며 실제 입출금 행을 수정하지 않는다.

## 입출금 점검 운영 기록 (V20)

```mermaid
erDiagram
    admins ||--o{ transfer_result_notes : writes
    transfer_check_results ||--o{ transfer_result_notes : has
```

결과 참조는 (batch_id,transfer_id) 복합 FK이며, 메모는 결과의 정상·실패 판정을 수정하지 않는다.
