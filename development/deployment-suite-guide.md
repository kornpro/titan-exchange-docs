# 배포 전 스키마 검증 묶음

각각 실행하던 세 리허설을 하나의 명령으로 순차 실행합니다. 시험 자체가 통과했는지와 해당 사례의 호환성 판단을 구분해 기록합니다. 운영 배포 승인이나 실제 배포를 수행하는 도구는 아닙니다.

```sh
python3 dev/recovery/deployment_suite.py
```

JDK 25 JAVA_HOME·Docker·기존 Gradle 의존성 캐시가 필요합니다. 운영 소스·빌드 설정은 커밋된 상태여야 합니다. 같은 소스에서 다른 Gradle 시험과 동시에 실행하지 않습니다.

## 세 사례

| 순서 | 사례 | 기대하는 실행 결과 | 요약의 호환성 |
|---|---|---|---|
| 1 | 동일 migration 두 버전 | PASS, 명령 4·체결 3·Outbox 4 | OBSERVED_FOR_THIS_SCENARIO |
| 2 | 테스트 nullable 컬럼 추가 | PASS, 기존 값 보존·추가 쓰기 성공 | OBSERVED_FOR_THIS_SCENARIO |
| 3 | 테스트 최소 수량 제약 | PASS_EXPECTED_REJECTION, 정확한 제약 위반·롤백 | INCOMPATIBLE |

각 사례는 이전→새→이전 JAR을 별도 JVM에서 실행하며 별도의 임시 DB를 사용합니다. 세 번째 사례의 새 버전 단계는 migration 준비만 수행하고 이전 버전 단계에서 주문 실패를 검증합니다. 테스트 파생 JAR과 원본 커밋을 구분해 기록합니다.

기준 이전 커밋은 기존 도구의 1181d53, 새 기준은 묶음 시작 시 HEAD입니다. 각 하위 결과의 실제 커밋이 이 값과 다르면 묶음이 실패합니다. 커밋을 중간에 바꿔 서로 다른 후보를 한 결과로 합치는 것을 막습니다.

## 결과 판정

검증기는 각 결과의 상태·모드·커밋·최종 명령/체결/Outbox 집계·증가하는 epoch 세 개를 확인합니다. 부정 사례는 INCOMPATIBLE 표시도 필수입니다. 자세한 금융 비교와 HTTP readiness 검사는 각 하위 실행에서 수행합니다.

- checks_status=PASS: 세 사례가 모두 예상대로 동작함
- deployment_approval=NOT_ASSESSED: 실제 운영 배포 가능 여부는 판정하지 않음
- cases[].test_status: PASS, FAILED, NOT_RUN으로 단계별 실행 여부 표시
- cases[].compatibility: 해당 시나리오의 관측 결과 또는 INCOMPATIBLE

부정 사례가 예상 밖으로 성공하거나 일반 오류·시간 초과·증거 누락이 발생하면 묶음은 실패합니다. 실패 지점은 FAILED, 아직 실행하지 않은 단계는 NOT_RUN으로 남기고 예외를 호출자에게 전달합니다. 정상 사례 일부만 성공한 상태를 전체 PASS로 만들지 않습니다.

## 보관 파일

`dev/runtime/recovery/titan-suite-<ID>/`에 summary.json·summary.txt와 사례별 실행 로그가 남습니다. summary.json의 evidence 경로로 하위 JAR·해시·DB 상태·거래 결과·Flyway 로그를 찾아갑니다. 하위 실행이 실패해 결과 경로를 반환하지 못하면 해당 사례 로그에 기록된 경로와 오류를 확인합니다.

각 하위 도구는 자신이 만든 컨테이너·볼륨을 소유 라벨 확인 후 정리합니다. 보관한 증거와 JAR은 Git에서 제외된 로컬 경로에 남습니다. 묶음은 운영 서비스·외부 DB·프록시를 변경하지 않습니다.

## 자동 검증 범위

단위 시험은 정상·부정 결과 판정, 예상 밖 성공 거절, 커밋·집계·epoch·모드 오류, 중간 실패 시 후속 미실행과 FAILED 요약, 시험 성공이 배포 승인으로 바뀌지 않는지를 검사합니다. 기존 migration 파일 비교 시험과 함께 CI에서 실행합니다.

무거운 JVM/DB 묶음은 명시적으로 실행하는 로컬 검증 도구입니다. 전체 주문·입출금·장애 회귀와 운영 인증·프록시·대용량 검증을 대신하지 않습니다. 향후 실제 migration이 V21 이상이 되거나 두 원본 커밋의 migration이 달라지면 현재 fixture의 제한에 따라 중단하며, 기준·시나리오를 먼저 갱신해야 합니다.

다음은 운영 준비의 남은 항목과 검증 증거를 다시 대조하여, 실제 환경 연결에 필요한 설정·미확인 사항을 우선순위로 정리하는 작업입니다.

## 2026-10-23 실행 결과

실행 ID titan-suite-3f0e424030234c89ac63ab94bcd1ccdd에서 세 리허설이 모두 예상대로 완료됐습니다. 동일·nullable 사례는 PASS, 제약 사례는 PASS_EXPECTED_REJECTION/INCOMPATIBLE이며 전체 checks_status=PASS, deployment_approval=NOT_ASSESSED입니다. 이전 기준은 1181d53, 새 기준은 1845e1f입니다.

각각 새 격리 DB에서 합성 준비 시험과 세 JVM 단계를 실행했습니다. 판정·migration 비교 단위 테스트 14건, 문서 링크·변경 파일 공백 검사도 통과했습니다. 일반 주문·입출금 전체 DB 회귀나 부하 시험은 이번 묶음에 포함하지 않았습니다.
