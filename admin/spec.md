# 어드민 기능과 권한

> 2026-10-12 현재: OIDC 관리자 로그인 기반·역할별 권한 검사·시장 목록·주문 ID 상세 화면을 구현했습니다. 관리자 잔여 취소 폼·확정 결과 조회·감사 로그도 추가했습니다. [취소와 감사 구현](../development/admin-cancel-guide.md). [시장 중지·재개](../development/market-control-guide.md)도 같은 거래 큐와 감사 기록에 연결했습니다. [실패 알림 조회·수동 재시도](../development/outbox-retry-guide.md)도 구현했습니다. 아래의 나머지 메뉴와 JSON 변경 API는 목표 명세이며, `/admin/api`는 아직 전부 차단합니다. [현재 구현과 설정](../development/admin-guide.md).

agent 프로젝트 heimdall-master의 서버 렌더링, 공통 메뉴, 역할별 권한과 감사 이력 구조를 참고합니다. 기존 코드나 사업 데이터를 그대로 복제하지 않습니다.

## UI

Thymeleaf + Bootstrap 5 + 필요한 범위의 jQuery입니다. 헤더·사이드 메뉴·검색·표·상세·모달을 공유하고 서버에서 검색·페이지 처리를 수행합니다. 사용자 UI는 제외하지만 운영 어드민은 첫 버전에 포함합니다.

## 메뉴

대시보드, 주문, 체결, 계정/잔고, 원장, 거래 추적, 거래쌍, 알림/복구, 관리자/권한, 감사로그를 제공합니다. 주문 상세에서 UUID 복사와 Kibana 연결을 제공합니다. 거래의 확정 결과와 알림 전송 상태를 별도로 표시합니다.

## 권한

조회자·운영자·최고관리자 역할을 기본으로 설계합니다. 권한 코드는 ORDER_READ, ORDER_CANCEL, MARKET_PAUSE, ADMIN_MANAGE처럼 기능별로 정의합니다. 메뉴 구조는 코드에 고정하고 역할에 따라 노출합니다. 임의 URL 메뉴 편집은 초기 제외입니다.

확정 체결 삭제, 임의 잔고 덮어쓰기, 확정 거래 재실행은 제공하지 않습니다. 변경은 사유·주체·대상·전후 허용값·결과·UUID를 기록합니다. 성공 기록은 업무 변경과 같은 트랜잭션, 거절/실패 시도는 별도 이력입니다.

관리자 세션과 고객 JWT는 경로별로 분리합니다. 인증 공급자와 세션 영속화 정책은 미확정입니다.

V14의 WITHDRAWAL_READ와 기존 승인·거절 권한으로 [출금 관리 화면](../development/withdrawal-web-guide.md)을 제공합니다. CSRF와 서버 권한을 검사하며 외부 전송은 없습니다.

출금 상세에 전송 상태·소유권·시도 이력을 WITHDRAWAL_READ 권한으로 표시합니다. 시도 번호 기준 50+1건 조회와 HTML 이스케이프를 적용했습니다. [운영 화면 안내](../development/withdrawal-operations-guide.md)를 참고합니다.

출금 목록에서 [출금 점검 화면](../development/withdrawal-monitor-guide.md)으로 이동합니다. WITHDRAWAL_READ 권한으로 최대 100개 현재 사유를 조회합니다. 조회는 경보 전송이나 금액 변경을 수행하지 않습니다.

V17의 DEPOSIT_READ로 입금 목록·상세를 조회합니다. 계정 미연결 HELD도 관리자에게 표시하며 강제 반영·보류 해제 기능은 없습니다. [입금 안내](../development/deposit-collection-guide.md)를 참고합니다.

입출금 대사 메뉴는 RECONCILIATION_READ 권한으로 한 건의 상태·원장·출금 예약을 비교합니다. 보류·재검토 사유는 원장 일치 여부와 별도로 표시합니다. 자동 보정과 결과 저장은 하지 않습니다. [대사 안내](../development/transfer-reconciliation-guide.md)를 참고합니다.

입출금 일괄 점검은 RECONCILIATION_RUN으로 요청하고 RECONCILIATION_READ로 이력·상세를 조회합니다. CSRF와 관리자별 요청 ID 중복 방지를 적용합니다. 작업자가 꺼져 있어도 요청은 저장하며 대기 여부를 안내합니다. 전체 결과 또는 불일치·실패만 50건씩 조회합니다. [실행 안내](../development/transfer-batch-guide.md).

입출금 점검 상세에서 마지막 결과 저장 시각을 표시합니다. 정체 경보는 대기·진행 지연 조사 요청이며 환불 지시가 아닙니다. 경보 sourceId는 점검 회차 ID입니다. [기준](../development/transfer-batch-alert-guide.md).

입출금 점검 회차 상세에서 결과별 확인·조치 이력으로 이동합니다. 조회는 RECONCILIATION_READ, 작성은 RECONCILIATION_NOTE와 CSRF가 필요합니다. MATCH에도 기록할 수 있으며 확인·메모가 정상·해결 판정을 뜻하지 않습니다. 수정·삭제 대신 새 정정 메모를 남깁니다. [안내](../development/transfer-result-notes-guide.md).


## 실습용 지갑 시작 자금

`/admin/reconciliation/bitcoin-wallet/opening`에서 처음 넣어 둔 돈을 근거와 함께 기록합니다. GET은 RECONCILIATION_READ, POST는 BITCOIN_OPENING_WRITE와 CSRF 토큰이 필요합니다. 금액·근거·이유·관리자·시각·요청 번호·로그 번호가 남습니다. 잔고를 충전하는 기능이 아니며 기존 기록은 새 기록으로 정정합니다. OPERATOR·SUPERADMIN에 저장 권한이 있습니다. 사용 순서는 [초보자용 화면 안내](../development/bitcoin-opening-guide.md)를 따릅니다.
