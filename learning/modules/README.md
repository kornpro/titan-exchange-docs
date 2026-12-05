# 코드 모듈을 업무 흐름으로 읽기

“Kafka 공통 클래스는 어디 있나요?”라는 질문에 답하듯 모든 모듈을 같은 깊이로 설명합니다.
기존 업무 문서는 있었지만 패키지별 역할·공통부·실패 처리의 설명 수준이 일정하지 않았습니다. 이 안내서가 그 사이를 연결합니다.

기존 업무 모듈은 한 Spring Boot 앱 안의 Java 패키지별 역할입니다. 새 고객 분석은 실제 독립 Gradle 하위 프로젝트 7개로 분리되어 별도 JAR로 사용할 수 있습니다.
제품 Java 패키지는 모두 아래 목록에 포함합니다. 큰 trading 패키지의 큐/HA는 별도 안내로 나눴습니다.
`TitanExchangeApplication`은 앱을 시작하는 루트 진입점이며 자체 금융 업무를 갖지 않습니다.

## 먼저 한 주문을 따라 읽으세요

```text
config / customer / partner : 누구의 요청인가?
api                         : 무엇을 요청했는가?
trading + matching          : 어떤 순서로 계산하고 돈을 기록하는가?
market                      : 화면에는 무엇을 보여 주는가?
outbox / kafka / partner    : 확정 결과를 어디에 전달하는가?
reconciliation / replay     : 맞는지 확인하고 어떻게 복구하는가?
logging / alert / admin     : 사람이 어떻게 추적하고 조치하는가?
```

입출금은 deposit·withdrawal·bitcoin, 회사 외부 정산은 settlement를 이어 읽습니다.
공통 유틸이 많을수록 좋은 구조는 아닙니다. 같은 규칙은 공유하고, 서로 다른 금융 업무의 판단은 이름과 흐름이 보이게 남깁니다.

## 모듈 목록

| 모듈 | 쉽게 읽는 설명 |
|---|---|
| `starter-kit` | [프리랜서용 Spring Boot 스타터](starter-kit.md) |
| `history` | [대용량 이력 분산 조회](history.md) |
| `api` | [고객 API와 페이징](api.md) |
| `trading` | [거래 엔진·잔고·원장](trading.md) |
| `matching` | [순수 Java 매칭 계산](matching.md) |
| `market` | [공개 시세와 Redis](market.md) |
| `kafka` | [Kafka 주문 결과 전달](kafka.md) |
| `outbox` | [일반 HTTP 결과 알림](outbox.md) |
| `partner` | [회사 API와 서명 콜백](partner.md) |
| `ramp` | [돈과 코인을 바꾸는 Ramp](ramp.md) |
| `settlement` | [파트너 T+0 정산](settlement.md) |
| `deposit` | [모의 입금 관찰](deposit.md) |
| `withdrawal` | [출금 실행과 지갑 경계](withdrawal.md) |
| `bitcoin` | [Bitcoin regtest 주소·입출금·지갑 점검](bitcoin.md) |
| `reconciliation` | [주문·잔고·입출금 대사](reconciliation.md) |
| `replay` | [기록 재생·스냅샷·복구](replay.md) |
| `admin` | [관리자 화면·권한·감사](admin.md) |
| `customer` | [고객 거래·입출금 화면](customer.md) |
| `config` | [고객 인증과 공통 통신 제한](config.md) |
| `logging` | [UUID·MDC·실행 순서 로그](logging.md) |
| `alert` | [운영 장애·복구 경보](alert.md) |
| `trading-runtime` | [엔진 내부 큐·소유권·고가용성](trading-runtime.md) |
| `database` | [PostgreSQL·MyBatis·스키마](database.md) |
| `infrastructure` | [개발 인프라·로그 수집·통합 HA 실습](infrastructure.md) |
| `rustlab` | [Java–Rust 비교 실습](rustlab.md) |

## 모든 설명이 갖추는 항목

1. 작은 업무 예시: 왜 이 모듈이 필요한가?
2. 처음 나오는 용어의 쉬운 뜻.
3. 실제 처리 순서: 누가 누구를 호출하고 어디에서 저장하는가?
4. 주요 클래스별 역할 표와 실제 소스 링크.
5. 공통 처리와 업무별 처리: 현재 공유하는 것과 아직 공유하지 않는 것.
6. 장애·중복·재시도 시 돈과 상태가 어떻게 되는가?
7. 변경할 위치, 설정, 확인할 조건과 현재 한계.
8. 기존 상세 설명/검증 자료 연결과 관련 파일 목록.

IntelliJ에서는 각 패키지의 `package-info.java`에서 짧은 설명과 이 안내서 링크를 볼 수 있습니다.
메서드 주석은 모든 줄을 한국어로 반복하는 대신, 금융 규칙·트랜잭션 경계·불명확한 결과를 왜 그렇게 처리하는지 설명해야 합니다.

[한 파일로 읽는 교육 텍스트](../module-guide.txt)를 함께 제공합니다.
새 패키지/클래스 또는 역할 변경 시 이 안내서와 코드의 패키지 설명을 함께 갱신합니다.
`python3 learning/modules/export_text.py --check`는 본문/텍스트 일치를 확인합니다.
`python3 learning/modules/check_coverage.py --source /path/to/titan-exchange`는 빠진 패키지/파일과 깨진 소스 경로를 확인합니다.
자동 검사는 설명의 정확성이나 친절함을 대신 판정하지 않습니다. 수정한 실제 업무 흐름을 사람이 읽고 대조해야 합니다.

이번 보완은 실행 동작을 바꾸지 않습니다. 기능 완료/실제 검증 범위는 [진행표](../../development/performance-ha/progress.md)를 기준으로 봅니다.

- [VASP 모의 심사와 보안](compliance.md): 신원 확인 → 자료 준비 → 다른 담당자 승인 → 금융 접수.

- [OTP와 출금 허용 주소](withdrawalsecurity.md): 주소 등록·대기·출금 검사·보안 알림.

기술 공통1~12번의 실제 사용처와 업무 경계는 [공통 모듈 안내](common.md)를 읽으세요.


| 추가 모듈 | 설명 |
|---|---|
| analytics | [Titan 분석 연결](analytics.md) |
| analytics-libraries | [독립 Gradle 분석 모듈](analytics-libraries.md) |

## 독립 라이브러리로 가져가기

공통 도구의 8개 Gradle 라이브러리, 저장소 밖 소비자9개, 트랜잭션/종료 경계는 [재사용 안내](../../development/performance-ha/reusable-modules.md)를 보세요. 코드를 읽을 때 common과 logging의 소스 위치가 modules/foundation-*로 옮겨진 점에 유의하세요.

## 독립 Rust 앱

[rust-analytics: 업무부터 코드까지](rust-analytics.md). Rust 공통 모듈·업무 모듈·API·클러스터 시작 모듈은 별도 Cargo workspace입니다.
