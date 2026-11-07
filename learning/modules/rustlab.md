# Java–Rust 비교 실습

## 어떤 일을 하나요? 작은 예시부터

같은 수수료 계산을 Java와 Rust로 해 보고 정확성·할당·호출 비용을 비교합니다. Rust가 더 낮은 수준의 언어라는 이유만으로 실제 거래 엔진에 바로 넣지 않습니다.

## 용어를 쉽게 풀면

FFM은 Java에서 외부 함수/메모리를 다루는 API입니다. C ABI는 서로 다른 언어가 함수 인자를 주고받는 약속입니다. Arena는 외부 메모리의 수명 범위입니다.

## 실제 처리 순서

```text
Java 기준 계산/개선 계산 ↔ RustFees의 FFM 호출
→ FeeVerification 정확성 확인 → FeeComparison 측정 → 기본 적용 여부 판단
```

## 주요 클래스는 무엇을 맡나요?

아래 표 순서로 역할을 확인한 뒤, 처리 흐름에 나온 메서드를 따라 읽으세요. 모든 파일을 처음부터 읽을 필요는 없습니다.

| 클래스/파일 | 맡은 일 |
|---|---|
| [JavaFees](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/JavaFees.java) | Java 기준과 개선 수수료 계산. |
| [RustFees](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/RustFees.java) | Rust 라이브러리 로드·FFM·메모리 수명 관리. |
| [FeeVerification](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/FeeVerification.java) | 두 언어 계산 결과와 입력/수명 오류 확인. |
| [FeeComparison](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/FeeComparison.java) | 별도 JVM의 비교 측정 진입점. |

## 공통 처리와 업무별 처리

호출·메모리 경계와 순수 수수료 계산을 분리합니다. src/rustLab은 실습용 소스 묶음으로 제품 bootJar의 기본 금융 경로가 아닙니다.

## 고장 나거나 중복 요청이 오면?

잘못된 입력·라이브러리·스레드/메모리 수명을 검증합니다. 라이브러리는 OS/CPU에 맞게 빌드합니다. 단일 계산의 무할당 결과를 전체 거래소 무할당이라고 설명하지 않습니다.

## 어디를 고치고 무엇을 확인하나요?

현재 비교 결과로 기본 엔진은 Java를 유지합니다. 새 네이티브 기능은 정확성·왕복 호출 비용·운영 복잡도를 다시 평가해야 합니다. 과거 수치를 이번 실행 결과로 재사용하지 않습니다.

## 자세한 설명과 검증 범위

아래 자료에서 설정·실행 절차·검증 근거를 이어 읽습니다. 이 안내서는 현재 코드를 읽는 지도입니다. 문서를 보완한 것만으로 새 장애/성능 검증을 실행했다고 표시하지 않습니다.

- [stage7-rust](../../development/performance-ha/stage7-rust.md)
- [01-rust](../../learning/handbook/01-rust.md)

## 관련 파일 전체 찾기

주요 역할은 위 표에서 먼저 읽습니다. 아래는 자료형·Mapper·설정까지 포함한 위치 목록입니다.

- [FeeComparison.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/FeeComparison.java)
- [FeeVerification.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/FeeVerification.java)
- [JavaFees.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/JavaFees.java)
- [RustFees.java](https://github.com/kornpro/titan-exchange/blob/codex/low-latency-ha/src/rustLab/java/com/titanexchange/rustlab/RustFees.java)
