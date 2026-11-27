# PostgreSQL·MyBatis·스키마

## 어떤 일을 하나요? 작은 예시부터

주문 한 건이 잔고·원장·체결·발송 대기에 걸쳐 저장됩니다. 테이블 이름을 외우기 전에 무엇을 함께 확정해야 하는지부터 봅니다.

## 용어를 쉽게 풀면

트랜잭션은 함께 성공하거나 되돌릴 저장 묶음입니다. 마이그레이션은 DB 구조 변경 이력입니다. 인덱스는 조건/정렬에 맞춰 찾기 위한 자료구조입니다.

## 실제 처리 순서

```text
업무 Service/Processor → Mapper → XML 또는 애너테이션 SQL → PostgreSQL
애플리케이션 시작 → Flyway 버전 순서로 미적용 마이그레이션 실행
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [TradingMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingMapper.java) | 주문·엔진 상태의 주요 SQL 계약. |
| [TradingRows](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingRows.java) | DB와 주고받는 거래 자료형. |
| [HistorySearch](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/HistorySearch.java) | 조회 범위/조건을 표현합니다. |
| [HistoryCursor](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/api/HistoryCursor.java) | 이력의 이어 읽기 위치. |
| [SettlementMapper](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/settlement/SettlementMapper.java) | 애너테이션 SQL을 쓰는 정산 예시. |
| [FinancialStateReader](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/replay/FinancialStateReader.java) | 큰 상태를 나누어 읽는 예시. |

## 공통 처리와 업무별 처리

Mapper마다 금융 규칙을 중복 구현하지 않습니다. 공통 트랜잭션은 업무 서비스에서 묶고 SQL은 실제 조건·정렬·LIMIT가 보이게 작성합니다. 모든 Mapper가 XML만 쓰는 것은 아닙니다.

## 고장 나거나 중복 요청이 오면?

DB 장애와 커밋 응답 유실은 다릅니다. 성공 응답을 못 받았다고 새 요청 번호로 재실행하지 않습니다. 파티션이 있다고 조회가 자동으로 빨라지지 않으며 조건/인덱스/기간 제한을 함께 봅니다.

## 어디를 고치고 무엇을 확인하나요?

스키마는 src/main/resources/db/migration, XML은 src/main/resources/mappers입니다. 적용된 마이그레이션을 덮어쓰지 말고 새 버전을 추가합니다. 날짜+ID/자산 코드 등 실제 조회별 커서 규칙을 읽습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [overview](../../database/overview.md)
- [erd](../../database/erd.md)
- [conventions](../../development/conventions.md)

## Ramp 연결

V42는 ramp_profiles·ramps·ramp_attempts·ramp_checks·ramp_audit를 추가합니다. 예약금 합산에는 고객과 공급자 예약을 모두 반영합니다. [업무와 코드 설명](ramp.md).


분석 Outbox: src/main/resources/db/migration/V45__analytics_outbox.sql에서 수집 스위치(기본 꺼짐)와 확정 업무 트리거를 추가합니다. 네트워크 호출은 없습니다. 수집 ON/OFF와 저장 공간 영향은 [고객 분석](analytics.md)을 참고하세요.


V47 대용량 이력: 원본 체결과 전달 대기표를 함께 저장하고 고객별 조회 사본에 전달합니다. 실제 읽기 복제본과 사본 조회 선택, 완료 대기표 제거, 부모 통계와 보관/복원은 [history 모듈](history.md)을 함께 읽으세요.
