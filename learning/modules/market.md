# 공개 시세와 Redis

## 어떤 일을 하나요? 작은 예시부터

많은 사용자가 같은 시장 화면을 열면 같은 시세를 DB에서 반복해서 읽게 됩니다. 최근 조회 결과를 잠시 공유하면 DB 부담을 줄일 수 있습니다.

## 용어를 쉽게 풀면

캐시는 다시 만들 수 있는 조회 복사본입니다. TTL은 복사본의 유효 시간, 순번은 어느 거래까지 반영했는지 비교하는 번호입니다.

## 실제 처리 순서

```text
MarketController → MarketSnapshotCache → Redis 사용 시 RedisMarketSnapshotCache
→ Redis 조회 → 필요하면 제한된 DB 조회 → 최신 순번만 Redis에 저장
Kafka 결과 수신 → KafkaMarketRefresh → 시세 갱신
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [MarketController](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketController.java) | 시장 목록과 시세 조회의 HTTP 입구. |
| [MarketQueryService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketQueryService.java) | 시장 목록 검색과 페이징. |
| [MarketSnapshotService](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketSnapshotService.java) | DB에서 공개 시세 사진을 만듭니다. |
| [MarketSnapshotCache](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketSnapshotCache.java) | Redis 사용 여부를 연결하며 미사용 시 최대 1초 로컬 캐시를 사용합니다. |
| [RedisMarketSnapshotCache](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/RedisMarketSnapshotCache.java) | 캐시 조회와 제한된 DB 대체 조회를 조율합니다. |
| [RedisMarketSnapshotStore](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/RedisMarketSnapshotStore.java) | Redis 접속·JSON·순번 비교 저장만 담당합니다. |

## 공통 처리와 업무별 처리

Redis 연결/직렬화/순번 비교와 “언제 DB를 읽을지” 정책을 나눴습니다. 고객 잔고·주문 가능 금액의 최종 판단에 이 캐시를 쓰지 않습니다.

## 고장 나거나 중복 요청이 오면?

Redis가 고장 나면 DB 대체 조회를 제한합니다. 한도가 찼다고 무제한 대기열을 만들지 않습니다. 오래된 이벤트가 늦게 와도 더 최신 시세를 덮어쓰지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

공개 조회 필드 추가는 Snapshot과 SQL, JSON 호환성을 함께 봅니다. 금융 판단 코드는 Redis에서 값을 가져오도록 바꾸지 않습니다. 실제 활성화는 MARKET_REDIS_ENABLED 설정을 확인합니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [redis-market-cache](../../development/performance-ha/redis-market-cache.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [MarketController.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketController.java)
- [MarketMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketMapper.java)
- [MarketPage.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketPage.java)
- [MarketQueryService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketQueryService.java)
- [MarketSnapshotCache.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketSnapshotCache.java)
- [MarketSnapshotMapper.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketSnapshotMapper.java)
- [MarketSnapshotService.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketSnapshotService.java)
- [MarketSummary.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/MarketSummary.java)
- [RedisMarketSnapshotCache.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/RedisMarketSnapshotCache.java)
- [RedisMarketSnapshotStore.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/market/RedisMarketSnapshotStore.java)

## 이번 공통 모듈 적용 (2026-11-11)

- RedisMarketSnapshotStore: JsonSupport, RedisStore를 사용합니다.

업무 순서·상태·SQL·트랜잭션 판단은 이 모듈에 남깁니다. [공통 도구별 호출 순서와 장애 처리](common.md)를 함께 읽으세요.
