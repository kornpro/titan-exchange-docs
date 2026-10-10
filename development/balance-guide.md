# 본인 잔고 조회

## 코드 흐름

`BalanceController → BalanceQueryService → BalanceMapper.xml` 순서입니다.

Controller는 검증된 JWT의 issuer/subject로 고객을 찾습니다. Service는 페이지 크기와 커서를 검사하고, SQL에서 한 행 더 읽어 다음 페이지를 계산합니다. SQL은 본인 계정과 활성 고객 주체를 다시 확인합니다. 계정 ID를 요청에서 받지 않습니다.

## API

```text
GET /v1/balances?size=50
GET /v1/balances?size=50&cursor=BTC
```

`balances:read` scope가 필요합니다. 기존 `orders:read`만으로는 잔고를 조회할 수 없습니다. 고객 API 활성화와 JWT 설정은 [인증 안내](order-api-guide.md)를 따릅니다.

응답 예시:

```json
{
  "items": [
    {"asset":"BTC","available":"0.600000000000000000","reserved":"0.400000000000000000","total":"1.000000000000000000"}
  ],
  "nextCursor": null,
  "hasNext": false
}
```

available은 사용 가능한 금액, reserved는 주문에 예약한 금액, total은 두 값을 더한 같은 자산의 합계입니다. 금액은 문자열이며 시세 환산 평가액이 아닙니다. 서로 다른 자산의 total을 단순 합산하지 않습니다.

## 페이징

자산 코드는 오름차순입니다. 기본 50, 최대 200건이며, 다음 조건은 `asset_code > cursor`입니다. cursor는 반환한 마지막 자산 코드입니다. COUNT와 OFFSET을 사용하지 않고 size+1건을 조회합니다. 기존 balances 기본키 `(account_id, asset_code)`를 사용하며 새 migration은 없습니다.

커서는 권한 증명이 아닙니다. 다른 계정에서 가져온 자산 코드를 사용해도 SQL은 인증된 본인 계정만 조회합니다. 잔고 검색에는 기간이나 변경 가능한 필터가 없으므로 별도 커서 해시를 추가하지 않았습니다.

## 포함되는 자산과 읽기 기준

본인 balances에 존재하는 행만 반환합니다. 0원 행도 포함하며, 잔고 행이 없는 자산을 임의로 0원으로 생성하지 않습니다. 비활성 자산이나 TRADING_BLOCKED 계정의 잔고도 조회할 수 있습니다. 비활성 principal과 등록되지 않은 고객은 접근할 수 없습니다.

주 DB의 커밋된 값을 한 SELECT로 읽습니다. 엔진이 꺼져 있어도 조회할 수 있습니다. 각 페이지는 조회 시점의 값이므로 여러 페이지 전체가 고정 스냅샷은 아닙니다. 조회 중 주문·체결·취소로 금액이 바뀔 수 있습니다. 확정 시점의 정산 보고서는 별도 기능입니다.

## 검증

주문 시 사용 가능 금액 감소·예약 증가, 부분 체결 후 예약 감소, 잔여 취소 후 예약 해제와 합계 보존을 실제 DB에서 확인합니다. 자산별 페이징, 0원 행, 빈 결과, 비활성 고객 차단, 거래 차단 계정 조회, 비활성 자산 조회도 검증합니다.

실제 JWT HTTP 테스트로 balances:read 권한, 미등록 고객 차단, 금액 문자열, 다음 페이지, 잘못된 입력, 엔진 중지 중 조회를 확인합니다.

검증 완료: 단위 41개 + DB·HTTP 통합 54개 = 총 95개, 실패·건너뜀 0개. 로컬 PostgreSQL 16.14와 GitHub Actions PostgreSQL 18.1에서 전체 빌드·테스트를 통과했습니다. 소스 커밋 `1702993`. [CI 결과](https://github.com/kornpro/titan-exchange/actions/runs/38022003520).
