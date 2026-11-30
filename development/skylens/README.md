# SkyLens · 항공 현장 AI 안경 목업

별도 제품의 초기 Vue 목업입니다. 거래소의 초저지연·고가용성 구현과 별개입니다. 소스는 titan-exchange 저장소의 skylens 서브디렉터리에 있으며 기존 Gradle 모듈과 연결하지 않습니다.

- [계획과 PPT 7~10쪽 대응](plan.md)
- [구조와 변경 위치](architecture.md)
- [구현·검증 진행표](progress.md)
- [휴대폰 연결](mobile-setup.md)
- [교육자료](../../learning/skylens.txt)

원본 sky-hub-agent-front의 Vue 3·TypeScript·Pinia·Router와 레이아웃/페이지/서비스 분리 방식을 참고했습니다. 실제 Java 업무 서버와 기기 실증은 후속 범위입니다.

## 실행 환경

local/staging/production 프로파일과 Supabase 이전/가입/배포 순서는 [deployment.md](deployment.md)에 있습니다. 실제 외부 연결과 배포는 서비스 계정 생성 후 검증해야 합니다.
