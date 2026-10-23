# 테스트 확장 스키마에서 이전 앱 복귀

이번 실험은 기존 앱이 모르는 nullable 컬럼을 추가한 DB에서 시작·읽기·쓰기·재요청이 가능한지 확인합니다. 운영 migration은 그대로이며 테스트용 새 JAR에만 V21을 추가합니다.

## 실행과 변경 범위

```sh
python3 dev/recovery/deployment_rehearsal.py --expand-schema
```

이전 기준 커밋은 1181d53, 새 기준은 실행 시 HEAD입니다. 두 원본 커밋의 migration 파일은 같아야 합니다. V21 이상이 이미 있으면 이 실험은 중단합니다. 임의 SQL·외부 DB를 입력받지 않습니다.

새 버전의 임시 소스에만 다음 fixture를 추가하고 JAR을 빌드합니다.

```sql
ALTER TABLE exchange.orders ADD COLUMN rehearsal_note TEXT;
```

기존 데이터는 NULL이며 NOT NULL·기본값·기존 컬럼 삭제·이름 변경은 없습니다. 새 JAR은 순수 Git 커밋 빌드가 아니라 fixture를 더한 파생 빌드입니다. result.json에 test_migration_added와 fixture 이름·SHA-256을 기록합니다. 기본 모드의 동일 스키마 제한은 바꾸지 않았습니다.

## 순서

1. V20 DB에 기존 합성 부분 체결 데이터를 준비합니다.
2. 이전 JAR이 V20에서 시작하고 원래 요청 결과·잔고를 확인합니다.
3. 새 파생 JAR의 Flyway가 테스트 V21을 적용합니다. readiness·기존 결과·추가 0.2개 체결을 확인합니다.
4. 도구가 테스트 SQL로 현재 주문 3건에 test-preserved 메모를 저장합니다. 이것은 앱의 새 업무 기능이 아닙니다.
5. V21을 삭제하거나 DB를 복원하지 않고 이전 JAR을 시작합니다. Flyway 검증을 끄거나 이력을 수정하는 옵션을 추가하지 않습니다.
6. 이전 앱이 새 버전 거래를 읽고 남은 0.4개를 체결하며 동일 키 재요청 결과를 보존하는지 확인합니다.
7. V21 적용 이력·nullable 컬럼이 유지되고 기존 메모 3건과 새 주문의 NULL 1건이 남는지 확인합니다.

거래는 JAR의 실제 엔진·SQL을 사용하지만 테스트 진입점의 내부 명령으로 호출합니다. HTTP는 readiness만 확인합니다. 실제 인증 주문·프록시 전환·java -jar 진입점은 기존 리허설과 마찬가지로 이 범위에 포함하지 않습니다.

## 판단 기준

추가 컬럼 자체만 보고 성공으로 판단하지 않습니다. 이전 앱의 실제 시작과 거래 수행, 확정 명령·체결·Outbox 수, 잔고·원장·예약, 이전 요청의 commandId·orderId·추적 UUID와 저장 응답을 대조합니다.

최종 명령 4건·체결 3건·Outbox 4건, 매수 quote 904/base 1, 매도 quote 96/base 9, 예약 0이 기준입니다. epoch는 각 실행에서 증가하고 종료 후 소유자 표시가 해제되어야 합니다.

이전 앱의 시작 성공은 이번 Flyway 버전·설정에서 더 높은 migration 버전이 있는 이 DB를 받아들였다는 관측입니다. 모든 Flyway 설정에서 미래 버전이 허용된다는 보장이 아닙니다. 운영의 validate·ignore 정책과 실제 적용 이력을 별도로 확인해야 합니다.

## 증거와 한계

기존 result.json·execution-record.txt·단계별 로그·상태 결과에 더해 upgrade-expanded.txt와 rollback-expanded.txt를 보존합니다. migration_sha256은 두 원본 커밋의 목록이며, 테스트로 추가한 파일은 test_migration에 별도로 기록합니다.

이번 메모 값은 거래 금액·업무 상태에 영향을 주지 않습니다. 새 상태값·새 필수 컬럼·제약·타입 변경·삭제·대량 backfill·장시간 DDL 잠금을 검증한 것은 아닙니다. 운영 스키마 변경을 자동 승인하지 않습니다.

다음은 이전 쓰기를 실제로 거절하는 테스트 제약을 추가해, 시작/readiness가 성공해도 업무 호환성 검사가 실패해야 함을 확인하는 부정 사례입니다.

## 2026-10-23 관측 결과

기준 1181d53과 새 기준 44a4299에서 확장 모드가 통과했습니다. 이전 앱의 Flyway 로그는 21개 migration 검증 완료, 현재 DB 버전 21, 앱의 최신 migration 20보다 새 DB 버전이라는 경고, 추가 migration 불필요 순서였습니다. 경고 자체를 실패로 처리하지 않았으며 이후 거래 검증까지 통과했습니다.

epoch 2→3→4, 최종 명령 4·체결 3·Outbox 4, 기존 메모 3·NULL 1을 확인했습니다. 실행 ID는 titan-release-a33e072dcd264343ad5a238a95ab679a이며 관련 JAR·해시·Flyway 로그·결과 파일을 로컬 무시 경로에 보관합니다. 실제 운영 DB는 변경하지 않았습니다.

기본 동일 스키마 모드도 새 격리 DB에서 다시 실행해 통과했습니다(실행 ID titan-release-97efda65e3894bdbac36d328dbc3b395). 두 모드 각각 합성 데이터 준비 시험 1건과 세 JVM 거래 단계가 성공했습니다. 전체 DB 회귀·부하 시험은 이번에 다시 실행하지 않았습니다.
