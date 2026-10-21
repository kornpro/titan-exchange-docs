# 거래 접수 준비 상태 확인

프로세스가 살아 있어도 거래 엔진이 중단되어 있으면 주문을 처리할 수 없습니다. 생존 여부와 거래 준비 여부를 별도 주소로 확인합니다.

| 주소 | 확인 조건 | 용도 |
|---|---|---|
| `/actuator/health/liveness` | Spring 생존 상태 정상 | 프로세스 생존 확인 |
| `/actuator/health/readiness` | Spring 요청 수락 상태 + DB 정상 + 엔진 RUNNING | 거래 요청 전달 여부 판단 |
| `/actuator/health` | 등록된 전체 health 결과 집계 | 전체 상태 요약 |

정상이면 HTTP 200과 `{"status":"UP"}`을 반환합니다. 엔진이 STOPPED·STARTING·STOPPING·FAILED이면 readiness는 503과 OUT_OF_SERVICE를 반환합니다. DB가 DOWN이면 readiness는 503과 DOWN을 반환합니다. Spring이 요청 수락을 중지해도 readiness는 실패합니다. DB나 엔진만 실패한 경우 liveness는 정상으로 유지합니다.

기존 전체 health에도 엔진 지표가 포함됩니다. 따라서 엔진이 꺼져 있으면 전체 health 역시 정상으로 응답하지 않습니다. 프로세스 생존 확인에는 전체 health 대신 liveness를 사용합니다.

## 간단한 코드 구조

`TradingEngineHealthIndicator`는 `engine.state()`를 한 번 읽어 RUNNING인지만 판단합니다. DB 점검은 기존 DB health에 맡기고 application.yml에서 세 조건을 묶습니다. health 호출은 엔진을 시작하거나 명령을 접수하거나 데이터를 변경하지 않습니다.

자동 시작 설정값 자체가 아니라 실제 상태를 판단합니다. 기본 엔진 비활성 상태에서는 readiness가 실패하고, 수동으로 엔진을 시작해 RUNNING이 되면 정상으로 바뀝니다. 관리자 전용·조회 전용 프로세스로 운영하려면 해당 역할에 맞는 별도 준비 조건과 라우팅 정책이 필요합니다.

순간적인 큐 포화는 readiness 조건에 넣지 않습니다. 기존 주문 API의 QUEUE_FULL 응답으로 처리합니다. health 성공 직후에도 장애나 큐 포화가 발생할 수 있으므로 성공 응답이 다음 주문의 접수·체결을 보증하지는 않습니다. DB 점검은 실제 연결 상태와 연결 시간 제한의 영향을 받습니다.

SecurityConfiguration은 GET 요청의 세 health 주소만 정확히 허용합니다. 응답은 상태만 표시하고 상세 구성 정보는 숨깁니다. `/actuator/env`, `/actuator/health/db`, `/actuator/health/readiness/db` 등은 공개하지 않습니다.

## 개발 환경 시작

`dev/start.sh`는 두 단계로 시작합니다.

1. 엔진을 끈 임시 앱으로 마이그레이션을 수행합니다. liveness를 기다린 뒤 초기 데이터를 준비합니다.
2. 임시 앱을 종료하고 실제 설정으로 앱을 시작합니다. readiness가 정상일 때 준비 완료로 처리합니다.

로컬 HTTPS 주소는 `https://localhost:18443/actuator/health/readiness`와 `https://localhost:18443/actuator/health/liveness`입니다. 이번 변경은 실행 중인 앱을 재시작하지 않았으므로 새 버전을 시작한 뒤 확인해야 합니다. 시작 스크립트 문법을 검사했으며 전체 로컬 인증·Kibana 환경은 이번에 다시 시작하지 않았습니다.

## 검증 범위

단위 테스트는 엔진의 다섯 상태와 상세 정보 비노출을 검사합니다. 격리 PostgreSQL과 실제 HTTP 서버를 사용하는 테스트는 엔진 비활성·시작·중단, Spring 요청 수락 중지·복귀, 공개 경로 제한과 응답 본문을 검사합니다.

DB 실패 테스트는 DB health 제공자를 일시적으로 DOWN으로 대체하여 그룹 집계 정책을 검증합니다. 실제 DB 연결을 끊는 시험은 아니며 테스트 후 원래 제공자를 복원합니다. 실제 DB 중단·복구는 기존 별도 장애 시험의 범위입니다.

운영 프록시나 배포 도구에 probe를 연결하거나 자동 재시작 정책을 배포한 것은 아닙니다. 후속으로 종료 시 신규 접수 차단과 이미 접수된 요청의 마무리를 검증합니다.

검증 결과: 전체 build·databaseTest에서 단위 51건과 DB 통합 226건이 통과했습니다. 이후 DB health 실패 사례를 추가하고 readiness HTTP 테스트 3건을 별도로 실행해 모두 통과했습니다(앞선 2건 재검증 포함). 스크립트 문법과 변경 파일 공백·문서 상대 링크도 확인했습니다.
