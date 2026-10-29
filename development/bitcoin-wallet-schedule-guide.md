# Bitcoin 지갑 정기 대사·이력·경보

지갑 잔고 수동 비교를 정기 작업으로 연결했습니다. 결과는 DB에 보관하고, 관리자는 `/admin/reconciliation/bitcoin-wallet/history`에서 최근 저장 순서로 50건씩 조회합니다. 기존 `RECONCILIATION_READ` 권한을 그대로 사용합니다. 현재 잔고 조회는 읽기 전용이며 정기 실행 이력으로 저장하지 않습니다.

## 실행 설정

```sh
export BITCOIN_REGTEST_ENABLED=true
export BITCOIN_WALLET_CHECK_ENABLED=true
export BITCOIN_WALLET_CHECK_INTERVAL_SECONDS=300
export BITCOIN_RPC_COOKIE_FILE="$PWD/dev/runtime/bitcoin-regtest/regtest/.cookie"
./dev/start.sh
```

기존 입금 수집·출금 작업자 설정도 필요에 따라 유지합니다. 시작 자금은 [관리자 설정 화면](bitcoin-opening-guide.md)에서 근거와 함께 기록합니다. 화면 기록이 없을 때만 기존 `BITCOIN_OPENING_WALLET_BALANCE`를 사용합니다. 이 기능에서도 자동으로 차액을 맞추지 않습니다.

정기 작업 기본값은 꺼짐입니다. 실행 간격은 30~86400초이며 기본 300초입니다. 스케줄러가 10초마다 DB의 다음 실행 시각을 확인하고, 결과 저장을 마친 시각에서 간격을 더해 다음 실행을 예약합니다. 정확한 정시 실행이나 초 단위 마감 보장은 아닙니다. 로컬 시작 스크립트는 스키마·개발 계정 준비 단계에서 작업자를 끕니다.

경보 큐 저장은 `titan.alerts.enabled`와 독립입니다. 실제 외부 발송에는 기존 운영 경보 설정과 수신처가 필요합니다. 이번 작업에서 운영 수신처를 새로 등록하거나 외부 사람에게 메시지를 보내지 않습니다.

## 경보 기준

| 결과 | 경보 정책 |
|---|---|
| MISMATCH | 새 문제 상태이면 즉시 큐 등록 |
| REVIEW_REQUIRED | 새 문제 상태이면 즉시 큐 등록 |
| UNAVAILABLE | 연속 3회 관측 후 등록 |
| IN_PROGRESS | 이력만 저장, 경보 없음 |
| BASELINE_REQUIRED | 이력만 저장, 경보 없음 |
| MATCH | 이력 저장 및 이전 문제 상태 해제 |

같은 문제 상태가 이어지면 재시작해도 경보를 다시 등록하지 않습니다. 중간에 IN_PROGRESS나 BASELINE_REQUIRED가 나타나도 정상 복구로 간주하지 않습니다. MATCH를 확인한 뒤 같은 문제가 다시 생기면 새 경보입니다. MISMATCH에서 REVIEW_REQUIRED처럼 문제 종류가 바뀌면 별도 경보입니다. UNAVAILABLE의 연속 횟수는 다른 결과가 나오면 0으로 초기화됩니다.

경보 등록 여부는 이력 화면에 표시합니다. 등록은 외부 전달 완료가 아닙니다. 기존 경보 전송기가 재시도·멱등 키를 담당합니다. 장기간 계속되는 IN_PROGRESS, 기준액 미설정이나 스케줄러 자체의 중단을 새 경보로 감지하는 정책은 아직 없습니다.

## 저장과 중복 방지

V26은 두 테이블을 추가합니다.

- `bitcoin_wallet_check_runs`: 저장 순번, 점검 UUID, 관측 시각, 상태, 결과 JSON, 루트 UUID, 경보 큐 등록 여부.
- `bitcoin_wallet_check_schedule`: 다음 실행 시각, 조회 실패 연속 횟수, 현재 문제 상태, 변경 버전.

`BitcoinWalletCheckSchedule.runOnce`는 전용 DB 연결에서 advisory lock을 잡습니다. 다른 앱이 같은 DB를 사용해도 한 번에 한 정기 작업만 관측하도록 합니다. 잠금 연결은 별도로 유지하고, 노드·DB 대사는 Spring 저장 트랜잭션 밖에서 실행합니다. 따라서 대사 서비스가 DB를 두 번 읽을 때 동일 MyBatis 세션 캐시에 의존하지 않습니다. 연결 풀은 잠금과 업무 조회에 최소 두 연결을 제공해야 합니다.

결과를 얻으면 짧은 새 트랜잭션에서 이력·경보·다음 실행 상태를 함께 저장합니다. 경보 저장이 실패하면 이력과 일정도 롤백합니다. 저장 전 종료되면 기존 일정이 남아 다시 실행합니다. 커밋 후 재시작하면 DB의 다음 실행 시각과 문제 상태를 이어받습니다.

일정 변경 버전도 비교합니다. 잠금 연결 문제 등으로 뒤늦게 완료된 작업이 오래된 상태를 저장하려 하면 전체 저장을 롤백합니다. RPC와 DB 저장 중간에 돈이나 원장을 수정하지 않습니다.

DB 자체가 중단되어 이력을 쓸 수 없으면 UNAVAILABLE 결과조차 저장할 수 없습니다. 이때 실패 로그를 남기고 다음 실행에서 재시도합니다. DB 밖에서 서비스·스케줄러의 생존을 감시하는 운영 체계는 별도로 필요합니다.

## 쉬운 이력 페이징

숫자 순번을 커서로 사용합니다. 첫 페이지는 순번 내림차순으로 51건을 읽고 50건을 표시합니다. 51번째가 있으면 마지막으로 표시한 순번을 다음 커서로 넘깁니다.

다음 SQL은 `sequence < before ORDER BY sequence DESC LIMIT 51`입니다. OFFSET이나 전체 건수 COUNT를 사용하지 않습니다. 새 이력이 생겨도 이전 페이지에 이미 본 이력이 밀려 들어오지 않습니다. 자동 이력 삭제·보존 기간은 이번 범위에 포함하지 않았습니다.

## 로그와 경보 추적

점검마다 새 루트 UUID를 만들며 점검 이력 ID도 같은 값입니다. `BITCOIN_WALLET_CHECK_STORED`는 결과 저장 트랜잭션이 반환된 뒤 기록합니다. 경보의 sourceId가 해당 점검 ID를 가리킵니다.

Bitcoin 지갑 경보 전송은 점검의 root_uuid와 부모 UUID를 이어받고, 발송·재시도마다 새 실행 UUID를 만듭니다. 경보 ID와 Idempotency-Key는 재시도에도 같습니다. Kibana에서는 root_uuid로 전체 흐름을 찾고, 각 실행 uuid 내부의 sequence로 순서를 확인합니다. 서로 다른 실행 전체에 하나의 숫자 순서를 보장하지는 않습니다.

## 검증

`python3 dev/bitcoin_wallet_check_smoke.py`는 격리 regtest·DB에서 실제 지갑 대사, 정기 작업 중복 방지, 재시작 후 문제 상태 유지, 조회 실패 연속 3회, 경보 실패 시 이력·일정 롤백, 오래된 결과 차단, 커서 페이지 중복 방지와 기존 경보 회귀를 검증합니다. 시험용 로컬 HTTP 수신기로 경보 재전송의 멱등 키 유지와 실행 UUID 분리도 확인합니다. 운영 HTTPS 수신처를 이번에 새로 검증한 것은 아닙니다.

`python3 dev/bitcoin_wallet_check_web_smoke.py`는 로컬 앱에서 정기 작업을 켠 상태로 실제 관리자 OIDC 로그인·현재 결과·저장된 이력 표시·잘못된 커서 거절·고객 접근 차단을 확인합니다. 시각적 화면 배치 자동 검증과 대규모 장기 이력 부하 검증은 포함하지 않습니다.

이번 변경은 단위 검증 74개, 실제 노드·DB 및 경보 검증 14개를 통과했습니다. 로컬 앱에서 정기 작업을 300초 간격으로 활성화하고 첫 BASELINE_REQUIRED 결과 저장과 관리자 이력 HTML 표시·권한 검증을 확인했습니다. 기존 데모 초기 자금 기준액은 임의로 설정하지 않았습니다.
