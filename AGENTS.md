# DepVerdict — 공통 에이전트 지침

모든 Codex/Claude Code 세션은 작업 전 이 파일과 Google Drive의 기준 문서를 읽는다.
이 파일이 모든 에이전트 공통 지침의 원본이다. Claude Code는 `CLAUDE.md`를 통해 이 파일을 불러온다. 규칙 변경은 이 파일에서만 한다.

## 팀 작업 기준 (작업 전 필독)

- 작업을 시작하기 전에 `docs/team-plan.md`를 끝까지 읽는다. 기존 문서와 다르면 그 문서를 따른다.
- `git config user.name`으로 사용자가 하연주인지 김승현인지 확인하고, 불분명하면 묻는다.
- 최신 `develop`을 받고 3절 "작업 순서"에서 그 사람의 끝나지 않은 첫 작업부터 진행한다. 이미 구현된 것은 코드로 확인한다.
- 4절의 담당 범위 밖 파일은 수정하지 않는다. 필요하면 요청할 내용을 사용자에게 알린다.
- 화면을 만지기 전에 `docs/ui-guide.md`를 읽고, 화면이 바뀌면 같은 MR에서 그 문서도 고친다.
- 화면 문구, 영상 자막, README를 쓸 때는 `docs/ui-guide.md`의 "문구 기준"을 먼저 읽고, 새 문구 피드백을 받으면 그 절에 추가한다.
- 5절의 계약을 바꿔야 하면 구현하기 전에 사용자에게 알린다.

## 프로젝트 목표
Python 프로젝트 의존성을 등록·분석하고 PyPI/OSV 실제 데이터로 패키지 및 알려진 취약점을 검증한다. 대응 후보와 근거를 제시하고 사용자 판단 후 재검증 및 이력을 남긴다. AI는 정형 검증을 대체하지 않고 결과 설명과 검토 가이드를 담당한다.

## 공용 기준
- Google Drive: https://drive.google.com/drive/folders/1EAsXzkxAAFn--4OAJ1a_QOj7tsEkBj3x
- GitLab: https://lab.ssafy.com/yeondyu0219/final-pjt
- 공식 명세서(대외비, Drive에서만 열람): https://drive.google.com/drive/folders/1QyiUUBuGNSundLku3RV0TrcouVQLilFe
- 공통 운영 지침: https://docs.google.com/document/d/1I8zXaB4uhwnnQXpx1VUiPWNWvSg1zbza-K4F4kyLaS0/edit
- 역할 분담: https://docs.google.com/document/d/1GOuZliwYQQVzPgUURSRZEjptuV2Ar11tdBQPRC-ZsYI/edit
- MVP/마일스톤: https://docs.google.com/document/d/1spZ-xM1XJnE3no-36mcTHxb14wCeqlcgb8q3kyge8tc/edit
- API/기술 결정: https://docs.google.com/document/d/1QAI2Q2UM7Rq_YcsWLrTddgrmHzVJr55wdEFd5a59kf4/edit

## 기술 제약
- Backend: Django + Django REST Framework
- Frontend: Vue 3 SPA
- DB: Django ORM 기반 관계형 DB
- 실제 PyPI 프로젝트 500개 이상 확보. 합성 데이터만으로 대체 금지.
- PyPI/OSV 실제 API 응답 확인 후 사용
- GMS API Key는 서버에서만 사용하고 .env로 관리. .env 커밋 금지.

## 역할 경계
- 하연주: 데이터 수집 및 검증 엔진, packages, vulnerabilities, analysis, recommendations, PyPI/OSV, Evidence, 분석·추천 결과 화면.
- 김승현: 서비스 기반 및 사용자 기능, accounts, projects, community, 인증/권한, AI 설명(GMS), 공통 레이아웃, 전체 통합.
- 공통 파일(settings, root urls, Vue router, package.json 등)은 김승현만 수정한다. 전체 목록은 `docs/team-plan.md` 4절, 모델·API 계약은 5절을 따른다.
- 다른 담당자의 파일을 승인 없이 수정하지 않는다.

## Git 및 커밋 메시지 규칙
- main 직접 push 금지. 담당 feature 브랜치에서 작업하고 MR로 통합한다.
- 커밋 메시지는 실제 변경 내용과 목적만 간결하게 작성한다.
- Claude, Anthropic, Opus, GPT, ChatGPT, Codex 등 AI 도구·모델 이름이나 홍보 문구를 커밋 제목/본문에 넣지 않는다.
- `Co-authored-by` 등 AI 도구/모델을 공동 작성자로 표시하는 trailer를 자동 또는 수동으로 추가하지 않는다.
- 에이전트는 AI 모델명, 에이전트 이름, 자동 서명, 생성 문구를 커밋 메시지에 삽입하지 않는다.
- 권장 형식: `feat: add OSV vulnerability lookup`, `fix: handle empty requirements file`, `docs: update API contract`.
- 단, 교육기관·대회·조직의 AI 활용 공개 규정이 있으면 해당 규정을 따른다. 커밋 서명 제외는 요구되는 AI 활용 사실을 숨기라는 의미가 아니다.

## 에이전트 작업 규칙
1. 작업 전 git status, 브랜치, 최근 커밋과 관련 요구사항·계약을 확인한다.
2. 작업 목적, 수정 예정 경로, 완료 조건을 먼저 제시한다.
3. 지정 이슈와 담당 경로만 최소 범위로 수정한다.
4. API 필드·DB 관계·외부 데이터 구조를 추정으로 확정하지 않는다.
5. 정상·오류·권한 테스트를 실행하고 결과를 기록한다.
6. 취약점 없음은 안전 보증이 아니다. 수정 버전은 후보이며 호환성을 보장하지 않는다.
7. 외부 API 실패는 취약점 없음이 아니라 조회 실패/미확인으로 표시한다.
8. 사용자 승인 없이 commit, push, MR merge, 배포하지 않는다.
9. 마지막에 변경 파일, 테스트 결과, 남은 문제를 요약한다.

## 세션 분리
구현 / 코드리뷰(수정 금지) / 테스트 / UI·UX / 데이터 조사 세션을 목적별로 분리한다. 같은 작업 트리/파일을 여러 에이전트가 동시에 수정하지 않는다.

## 지원 개발 에이전트

다음 도구를 자유롭게 활용할 수 있다.
- OpenAI Codex CLI
- Anthropic Claude Code
- Google Antigravity CLI (agy)

에이전트 종류와 관계없이 다음 규칙을 동일하게 적용한다.
1. 작업 전 저장소 루트 AGENTS.md 확인
2. Google Drive 공통 문서 확인
3. 담당 영역과 브랜치 준수
4. 공통 파일 수정 전 협의
5. 구현 후 테스트 및 코드 리뷰
6. AI 공동 작성자 서명 및 모델명 커밋 메시지 금지
7. 승인 없는 commit, push, merge 금지

AGENTS.md를 자동으로 읽는다고 가정하지 말고,
세션 시작 시 직접 확인하도록 지시한다.