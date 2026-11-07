# 엔진 내부 큐·소유권·고가용성

## 어떤 일을 하나요? 작은 예시부터

서버 두 대가 같은 주문을 동시에 확정하면 돈이 두 번 움직일 수 있습니다. 여러 서버가 떠 있어도 현재 금융 기록을 진행할 담당자는 하나로 정해야 합니다.

## 용어를 쉽게 풀면

큐는 처리할 명령의 대기줄, Disruptor는 같은 프로세스 안의 전달 도구입니다. fencing은 예전 담당자가 늦게 돌아와도 기록을 못 바꾸게 막는 장치입니다.

## 실제 처리 순서

```text
CommandQueue(array 또는 disruptor) → TradingEngine
EngineLease/EngineToken → DB 소유권·순번 검사
EngineFailoverCoordinator → 대기 → 인수 시도 → 복구 → 활성
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [CommandQueue](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/CommandQueue.java) | 큐 교체를 위한 작은 공통 계약. |
| [ArrayCommandQueue](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/ArrayCommandQueue.java) | 기존 배열 기반 제한 큐. |
| [DisruptorCommandQueue](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/DisruptorCommandQueue.java) | RingBuffer/EventPoller 기반 선택형 큐 어댑터. |
| [EngineLease](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/EngineLease.java) | DB 기반 엔진 소유권 관리. |
| [EngineToken](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/EngineToken.java) | 업무 트랜잭션에서 검사할 소유권 정보. |
| [EngineFailoverCoordinator](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/EngineFailoverCoordinator.java) | 한 JVM에서 인수 시도를 조율합니다. |
| [TradingMetrics](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/main/java/com/titanexchange/trading/TradingMetrics.java) | 큐 대기·계산·저장 등 구간별 시간 관찰. |

## 공통 처리와 업무별 처리

큐 API는 공통이고 구현만 선택합니다. Kafka는 서버 간 결과 전달, Disruptor는 엔진 내부 전달입니다. 현재 Disruptor 어댑터는 잠금도 사용하므로 전체 Lock-Free라고 표현하지 않습니다.

## 고장 나거나 중복 요청이 오면?

대기열이 가득 차면 명확히 거절하고 무한히 쌓지 않습니다. 소유권/DB 연결이 불명확하면 처리를 계속하지 않습니다. 복구 완료 전 활성 상태로 주문을 받지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

큐 선택 변경과 시장별 엔진 분할은 다른 변경입니다. 공유 잔고·소유권을 설계하지 않고 소비자 스레드 수만 늘리지 않습니다. 단일 Mac의 통합 장애 실습과 독립 호스트 장애 보장은 다릅니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [disruptor-command-queue](../../development/performance-ha/disruptor-command-queue.md)
- [stage6-completion](../../development/performance-ha/stage6-completion.md)
- [scale-design](../../development/performance-ha/scale-design.md)
