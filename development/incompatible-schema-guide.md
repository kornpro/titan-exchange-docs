# readiness 성공과 스키마 업무 호환성 실패

readiness는 Spring 요청 수락 상태·DB 연결·엔진 RUNNING을 확인합니다. 앞으로 들어올 모든 주문이 새 제약을 만족하는지는 검사하지 않습니다. 이번에는 시작이 성공해도 거래가 실패하는 부정 사례를 검증합니다.

## 테스트 변경

```sh
python3 dev/recovery/deployment_rehearsal.py --incompatible-schema
```

새 버전의 임시 JAR에만 다음 테스트 V21을 추가합니다. 운영 migration은 변경하지 않으며 외부 DB를 입력받지 않습니다.

```sql
ALTER TABLE exchange.orders ADD CONSTRAINT rehearsal_min_quantity
    CHECK (original_quantity >= 0.4);
```

초기 합성 주문 수량은 0.4와 1이므로 migration 적용은 성공합니다. 이후 이전 앱이 정상 업무 규칙에 따라 제출하는 0.2 주문은 이 추가 제약을 위반합니다. 실제 최소 주문 정책을 변경하는 개발이 아니라 호환성 실패를 재현하는 시험입니다.

## 검증 순서

1. 이전 JAR·V20에서 초기 부분 체결과 기존 요청 결과를 확인합니다.
2. 새 파생 JAR이 V21을 적용하고 시작·readiness·기존 결과 조회를 확인한 뒤 종료합니다. 이 준비 단계에는 새 주문을 보내지 않습니다.
3. 이전 JAR을 V21 DB에서 시작합니다. readiness 200과 기존 응답 보존을 먼저 확인합니다.
4. 0.2개 매도를 제출하고 SQLSTATE 23514와 rehearsal_min_quantity라는 정확한 제약 이름을 확인합니다. 일반 오류나 시간 초과를 예상한 실패로 취급하지 않습니다.
5. 엔진이 FAILED로 전환되는지 확인하고 종료를 기다립니다. 이후 readiness가 503인지 확인합니다.
6. 실패 전후 commands·orders·trades·balances·ledger_entries·ledger_transactions·outbox·outbox_payloads 전체 행 내용을 비교합니다. 마지막 확정 명령 순번도 2로 유지되어야 합니다.
7. 종료 후 소유자 표시 해제, V21 이력과 제약의 존재를 확인합니다.

최종 명령 2건·체결 1건·Outbox 2건만 남아야 합니다. 잘못된 새 주문으로 예약·체결·원장이 일부만 저장되는 것도 실패입니다. 이 전체 행 비교는 작은 합성 DB에서만 수행하며 운영 대용량 조회 도구가 아닙니다.

## 결과 읽기

PASS_EXPECTED_REJECTION은 부정 시험이 의도대로 작동했다는 뜻입니다. compatibility는 INCOMPATIBLE로 기록합니다. 프로세스 종료 코드 0을 ‘이 버전으로 배포해도 됨’으로 사용하면 안 됩니다.

readiness 200은 요청을 처리할 준비 상태이지 모든 스키마 업무 계약의 보증이 아닙니다. 이 경우 실제 주문 실패 후에야 엔진 상태가 FAILED가 되어 readiness가 실패합니다. 현재 예기치 않은 DB 오류 정책에 따른 것으로, 이런 제약 위반을 일반 고객 거절 응답으로 바꾼 것은 아닙니다.

새 앱의 거래 로직도 이 제약에 맞게 바꾸지 않았습니다. 새 앱은 준비 단계에서 migration만 적용하므로 새 앱의 0.2 주문 성공을 검증했다고 해석하지 않습니다. 이전·새 앱의 호환성은 각자의 실제 쓰기 경로를 시험해야 합니다.

## 한계와 다음 작업

테스트 전용 내부 엔진 명령과 실제 HTTP readiness를 사용합니다. 인증 HTTP 주문·운영 설정·프록시·실제 데이터는 포함하지 않습니다. Flyway 검증을 끄거나 이력을 고치지 않습니다. --expand-schema와 동시 실행은 거절합니다.

다음은 이 정상·부정 사례를 배포 전 검증 묶음으로 정리하고 실행 결과에서 ‘시험 성공’과 ‘배포 호환’을 명확하게 구분하는 작업입니다.

## 2026-10-23 검증 결과

부정 모드는 PASS_EXPECTED_REJECTION / INCOMPATIBLE로 완료됐습니다. 실행 ID는 titan-release-47c5728d0af14831a1b2a3d48d1bb086, 이전 기준 1181d53·새 기준 2379d50입니다. epoch 2→3→4, 최종 명령 2·체결 1·Outbox 2, SQLSTATE 23514와 readiness 200→503을 확인했습니다.

nullable 컬럼 확장 모드도 다시 실행해 PASS를 확인했습니다(실행 ID titan-release-12bc98ae01cb45e3bcab46c599deab29). 두 모드 각각 데이터 준비 시험 1건·세 JVM 단계를 실행했으며 모드 동시 지정 거절도 확인했습니다. 전체 DB 회귀·부하 시험은 이번에 다시 실행하지 않았습니다. 운영 DB·migration·업무 로직은 변경하지 않았습니다.
