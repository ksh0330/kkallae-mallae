# 문서 안내

요구사항·설계·결정·검증 기록의 **원본은 Google Drive**에 있습니다. GitLab에는 소스코드와 제출용 산출물을 둡니다.
Drive 원본을 수정하면, 이 저장소에 같은 문서의 사본이 있을 경우 함께 갱신합니다.
단, 2026-12-22 결정은 [`docs/team-plan.md`](team-plan.md)가 Google Drive보다 우선합니다.

## 기준 문서 (Google Drive)

| 문서 | 링크 |
|---|---|
| 공용 Drive 루트 | https://drive.google.com/drive/folders/1EAsXzkxAAFn--4OAJ1a_QOj7tsEkBj3x |
| 공통 운영 지침 | https://docs.google.com/document/d/1I8zXaB4uhwnnQXpx1VUiPWNWvSg1zbza-K4F4kyLaS0/edit |
| 역할 분담 · Git 브랜치 · 에이전트 운영 | https://docs.google.com/document/d/1GOuZliwYQQVzPgUURSRZEjptuV2Ar11tdBQPRC-ZsYI/edit |
| MVP 요구사항 · 마일스톤 · 테스트 계획 | https://docs.google.com/document/d/1spZ-xM1XJnE3no-36mcTHxb14wCeqlcgb8q3kyge8tc/edit |
| 기술 결정 · API 계약 · 변경 기록 | https://docs.google.com/document/d/1QAI2Q2UM7Rq_YcsWLrTddgrmHzVJr55wdEFd5a59kf4/edit |

| Drive 폴더 | 링크 |
|---|---|
| 00 프로젝트관리 | https://drive.google.com/drive/folders/1vvJ953yGxXuYrc3dieBDtca7KRxz0Ds- |
| 01 공식명세서 | https://drive.google.com/drive/folders/1QyiUUBuGNSundLku3RV0TrcouVQLilFe |
| 02 서비스기획 | https://drive.google.com/drive/folders/19MdVbgSPBsj1jI6dya27pv39oKT8GlIH |
| 03 기술조사_데이터 | https://drive.google.com/drive/folders/1xpbAoNIUQLPMHAJH_yJjmez72zDnjhiB |
| 04 시스템설계 | https://drive.google.com/drive/folders/1iNI3AfCceqcv9RrFLkkXbvjsh34S-43k |
| 05 개발및테스트 | https://drive.google.com/drive/folders/18vHGYAIQ5UVBwwJboVuvmi6B2ut12ryo |
| 06 최종제출물 | https://drive.google.com/drive/folders/1fC3gan5_esSFAs48bPcsmVRudBkaX0Hx |
| 07 발표및포트폴리오 | https://drive.google.com/drive/folders/1UnvtzsyP2V9KTKB0Lk-P-cfK0kOFxV_u |

공식 명세서 PDF는 대외비이므로 저장소에 올리지 않고 Drive에서만 봅니다.

## 저장소 내 문서 폴더

| 경로 | 내용 |
|---|---|
| [`team-plan.md`](team-plan.md) | 팀 작업 기준, 모델·API 계약 |
| [`analysis-requests.md`](analysis-requests.md) | 인계 내용, 남은 일, 요청 사항의 처리 상태 |
| [`demo.md`](demo.md) | 시연 A와 B, 버전 충돌 장면의 순서, 예시 파일, 실제로 나온 결과 |
| [`collaboration.md`](collaboration.md) | 병합한 브랜치, GitLab 커밋과 MR 화면, 코딩 에이전트 사용 규칙 |
| [`presentation-evidence.md`](presentation-evidence.md) | 필수 요구사항 충족 근거, 차별점, 시연 순서, 검증 결과 |
| [`presentation-qna.md`](presentation-qna.md) | 발표 예상 질문 10개와 답변 |
| [`ai-pin-prompt.md`](ai-pin-prompt.md) | 고정 버전 AI 추천의 프롬프트 개선 전후와 실제 답 |
| [`ai-plan-prompt.md`](ai-plan-prompt.md) | 쉬운 설명 AI의 프롬프트 개선 전후와 실제 답 |
| [`deploy.md`](deploy.md) | 배포 구성, 직접 해야 할 일, 무료 플랜의 한계 |
| [`dev-log-ksh.md`](dev-log-ksh.md) | 김승현의 초기 개발 기록(2026-12-21) |
| [`design/service-plan.md`](design/service-plan.md) | 기획서: 문제, 대상 사용자, 핵심 기능, 차별점, 범위 밖 항목 |
| [`design/use-case.md`](design/use-case.md) | Use Case Diagram과 승인 규칙 |
| [`design/screen-design.md`](design/screen-design.md) | 화면별 목적, 요소, API, 권한, 이동 동선 |
| [`design/wbs-gantt.md`](design/wbs-gantt.md) | WBS와 Gantt Chart |
| [`design/data-model-erd.md`](design/data-model-erd.md) | ERD와 컬럼 설명 |
| [`data-research/version-plan-benchmark.md`](data-research/version-plan-benchmark.md) | 버전 변경 방식 비교 측정 |
| [`../data/README.md`](../data/README.md) | 데이터 수집 방법, 출처와 이용 조건, fixture |

기획서, Use Case Diagram, 화면 설계, WBS·Gantt Chart는 2026-12-22에 실제 구현과 기록을 바탕으로 사후에 정리한 초안입니다.

## 공식 명세서 요구사항 매핑

| 번호 | 요구사항 | 산출물 위치 | 주 담당 |
|---|---|---|---|
| F1201 | 서비스 기획 | [기획서](design/service-plan.md) | 공동 |
| F1202 | 요구사항 명세 | [기획서](design/service-plan.md) 3절, 8절 | 공동 |
| F1203 | 프로젝트 구성·역할 분담 | [README](../README.md), [WBS](design/wbs-gantt.md) | 공동 |
| F1204 | 데이터 수집 계획 (500개 이상, fixture 저장) | [`data/README.md`](../data/README.md), [기획서](design/service-plan.md) 5절 | 하연주 |
| F1205 | ERD | [`data-model-erd.md`](design/data-model-erd.md) | 공동 (합의 필요) |
| F1206 | Use Case Diagram | [`use-case.md`](design/use-case.md) | 공동 |
| F1207 | 화면 설계 (5개 이상 페이지) | [`screen-design.md`](design/screen-design.md) | 공동 |
| F1208 | REST API 명세 | [`team-plan.md`](team-plan.md) 5절 | 공동 (합의 필요) |
| F1209 | 추천 기능 설계 | [기획서](design/service-plan.md) 6절, [README](../README.md) | 하연주 |
| F1210 | WBS · Gantt Chart | [`wbs-gantt.md`](design/wbs-gantt.md) | 공동 |
| F1211 | AI 기능 설계 (심화) | [기획서](design/service-plan.md) 7절, [README](../README.md) | 김승현 |
| F1212 | 벤치마킹 (심화) | [기획서](design/service-plan.md) 4절, [측정 기록](data-research/version-plan-benchmark.md) | 공동 |
| NF1201 | Git 협업 | README | 공동 |
| NF1202 | 보안 설계 (API Key, 인증) | [기획서](design/service-plan.md) 8절, `.env.example` | 공동 |

"주 담당"은 초안이며, 확정된 담당은 [`docs/team-plan.md`](team-plan.md)를 따릅니다.
