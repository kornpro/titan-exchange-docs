# 주문을 전달하는 통로를 바꾸기

## 무엇이 달라졌나요?

고객 요청을 받은 스레드가 직접 잔고를 바꾸지 않고 거래 담당 스레드에게 주문을 건넵니다. 지금까지는 ArrayBlockingQueue라는 대기함을 사용했습니다. 이제 같은 위치에 Disruptor의 RingBuffer를 선택할 수 있습니다. 매칭·정산·DB 커밋·주문장 갱신은 기존 거래 담당 스레드가 그대로 수행합니다.

이번 구현의 목표는 **전달 방식만 바꾸어도 금융 결과와 실패 처리가 유지되는 것**입니다. 성능 향상이나 전체 무할당을 달성했다는 뜻은 아닙니다. 기본값은 기존 array입니다.

## 돌아가는 선반으로 생각하기

칸이 4개인 원형 선반이 있다고 합시다. 생산자는 빈 칸에 요청을 넣고 “사용 가능”이라고 게시합니다. 소비자는 게시된 순서대로 한 칸씩 꺼냅니다. 네 칸이 모두 차면 새 요청은 기다리며 무한히 쌓이지 않고 QUEUE_FULL로 거절됩니다.

소비자가 요청 참조를 가져가면 슬롯의 참조를 지웁니다. 슬롯은 다음 요청에 재사용하지만, 꺼낸 불변 요청은 거래 처리가 끝날 때까지 따로 살아 있습니다. 따라서 슬롯 재사용으로 처리 중 주문의 내용이 바뀌지 않습니다.

- RingBuffer: 미리 만든 슬롯을 돌아가며 쓰는 공간입니다.
- 게시 순번: 어느 슬롯까지 요청을 공개했는지 나타냅니다.
- 소비 순번: 어느 슬롯까지 꺼냈는지 나타냅니다. 생산자가 아직 안 꺼낸 칸을 덮어쓰지 못하게 합니다.
- EventPoller: 기존 거래 스레드가 직접 다음 항목을 꺼낼 수 있게 해주는 Disruptor API입니다.

이 슬롯 순번은 **DB 명령 순번·Kafka offset·로그 sequence와 다릅니다.** 엔진을 다시 만들면 슬롯 순번은 새로 시작하지만 금융 상태는 DB에서 복구합니다. RingBuffer는 디스크 보관소가 아닙니다.

## 실제 코드 흐름

1. `TradingEngine.submit`이 요청·추적 정보·결과 티켓을 기존 접수 잠금 아래 묶습니다.
2. `CommandQueue.offer`로 넣습니다. 기존 상태 검사·포화 거절은 유지합니다.
3. 거래 스레드가 `CommandQueue.poll`로 한 건을 꺼냅니다.
4. 기존 트랜잭션을 실행하고, 커밋 후 메모리 주문장을 갱신하며 결과 티켓을 완료합니다.

`ArrayCommandQueue`는 기존 ArrayBlockingQueue를 감쌉니다. `DisruptorCommandQueue`는 LMAX Disruptor 4.0.0의 RingBuffer·EventPoller를 사용합니다. poller의 소비 순번을 gating sequence로 등록하고 `tryNext`로 빈 슬롯이 있는 경우에만 게시합니다. 슬롯 내용 기록과 게시 사이에 외부 함수나 DB 호출을 넣지 않습니다.

EventPoller는 기존 스레드의 실행 흐름에 맞추기 위한 poll API이며 공식 소스에는 experimental로 설명되어 있습니다. 그래서 사용을 작은 어댑터 안에 한정하고 버전을 고정했습니다. [공식 EventPoller 소스](https://github.com/LMAX-Exchange/disruptor/blob/4.0.0/src/main/java/com/lmax/disruptor/EventPoller.java), [공식 사용 안내](https://lmax-exchange.github.io/disruptor/user-guide/index.html).

## 종료·실패·대기 방식

거래 스레드와 종료 스레드가 대기함을 동시에 비울 수 있습니다. 하나의 poller를 동시에 사용하지 않도록 짧은 synchronized 구간에서 요청을 꺼냅니다. 이 잠금 안에서 DB 거래를 실행하지 않습니다. 기존 접수·종료 gate 잠금도 유지합니다. **전체 경로가 Lock-Free라고 주장하지 않습니다.**

종료 시 새 접수와 아직 대기 중인 요청을 거절하고, 진행 중인 거래는 결과를 확인한 뒤 엔진 소유권을 반환합니다. DB/메모리 정합성이 불확실한 실패는 기존처럼 엔진을 중단하고 재시작 시 DB에서 복구합니다.

빈 큐는 같은 모니터 잠금 안에서 확인한 뒤 `timedWait`로 쉽니다. 게시자는 `publish`를 끝낸 뒤 같은 잠금에서 `notifyAll`로 깨웁니다. wait는 잠금을 놓으므로 게시와 종료 시 대기 요청 비우기가 진행될 수 있습니다. 깨어나면 큐와 남은 시간을 다시 확인합니다. 게시가 확인 직후에 일어나도 알림이 잠들기보다 먼저 사라지지 않습니다. OS 스케줄링 때문에 즉시 실행은 보장하지 않습니다. RingBuffer 기본 WaitStrategy가 이 EventPoller 대기를 대신하지 않습니다. 초기 최대 1ms park 방식과 새 방식의 비교는 [측정 기록](queue-comparison.md)에 남깁니다.

## IntelliJ에서 선택하기

새 서버나 Docker 컨테이너를 설치하지 않습니다. Gradle이 `com.lmax:disruptor:4.0.0`을 받으며 의존성 잠금 파일에 버전을 고정합니다.

- 기존 방식: `TRADING_QUEUE_TYPE=array`. 기존 기본 용량은 1000입니다.
- Disruptor: `TRADING_QUEUE_TYPE=disruptor`, **`TRADING_QUEUE_CAPACITY=1024`를 함께 설정**합니다.

Disruptor 용량은 1, 2, 4, 8, … 같은 2의 거듭제곱이어야 합니다. 1000이나 알 수 없는 큐 이름은 앱 시작 시 실패시킵니다. 몰래 용량을 늘리지 않습니다. IntelliJ 실행 환경 변수를 바꾼 뒤 앱을 재시작하세요. 실행 중 큐 교체는 지원하지 않습니다. 되돌리려면 정상 종료 후 array로 바꾸어 재시작합니다.

두 방식을 성능 비교할 때는 array도 1024로 맞추고 같은 입력·부하·JVM·DB 조건을 사용해야 합니다. 기본 1000 대 Disruptor 1024 비교를 공정한 비교로 쓰지 않습니다.

## 무엇을 확인했나요?

두 구현에 같은 단위 테스트를 적용하여 슬롯 순환·포화 거절·순서·빈 큐 대기·인터럽트를 확인합니다. 4개 입력 스레드의 800개 요청이 누락 없이 전달되고 각 생산자 순서를 지키는지 검사합니다.

`TradingEngineDatabaseTest`의 기존 거래·정산·재조회·큐 포화·종료·소유권·오류 후 복구 검증을 `DisruptorTradingEngineDatabaseTest`에도 적용합니다. 테스트의 작은 용량 1·2는 그대로 사용하고 기존 10 용량 시나리오는 Disruptor에서는 16으로 실행합니다. 이것은 정확성 검증이며 동일 용량 성능 비교가 아닙니다.

초기 구현 검증 후 [전달 구간 비교 측정](queue-comparison.md)을 추가했습니다. 실제 거래 전체의 처리량·p99·GC 비교는 아직 하지 않았습니다. 슬롯은 재사용하지만 Pending·티켓·추적 정보·SQL·문자열 객체는 계속 생성합니다. 다중 서버 HA나 Journal 복구를 새로 만든 것도 아닙니다. 다음은 실제 거래 구간의 객체 할당·GC 비용을 조사하는 작업입니다.
