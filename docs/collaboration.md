# 협업 기록

브랜치 전략, 커밋 규칙, 원칙 점검은 [README](../README.md#git-협업-규칙-nf1201)에 있습니다.

## 병합한 브랜치

2026-12-23 14시 7분까지 `develop`에 MR 112개(!1~!113 중 !96 제외)를 병합했습니다. 병합한 브랜치는 원격에서 지우므로 주요 브랜치를 아래에 적습니다.

| 종류 | 주요 브랜치 |
|---|---|
| 프로젝트 설정 | `chore/project-scaffold`, `chore/common-config`, `chore/add-uv` |
| 데이터와 분석 | `feature/data-collection`, `feature/live-lookup`, `feature/resolver`, `feature/benchmark`, `feature/submission-fixture`, `feature/lookup-cache`, `feature/unpinned-judgement`, `feature/reanalysis-compare`, `feature/analysis-report` |
| 설치 파일 읽기 | `feature/import-pyproject`, `feature/import-uv-lock`, `feature/import-poetry-lock`, `feature/import-pipfile-lock`, `feature/import-pylock`, `feature/import-pdm-lock`, `feature/import-conda`, `feature/import-dockerfile` |
| 패키지와 추천 | `feature/package-recommendations`, `feature/request-from-package`, `feature/keyword-search`, `feature/plain-wording`, `feature/pin-recommendation`, `feature/pin-dependencies` |
| 회원과 프로젝트 | `feature/auth-api`, `feature/project-models`, `feature/project-api`, `feature/package-requests`, `feature/project-analysis-link`, `feature/input-rules`, `feature/form-feedback`, `feature/project-summary`, `feature/project-form-polish`, `feature/login-limit`, `feature/gitignore-builder`, `feature/env-example` |
| 커뮤니티와 AI | `feature/community`, `feature/ai-explanation`, `feature/project-ideas`, `feature/ai-usage-page`, `feature/personal-project-ideas`, `feature/community-sort`, `feature/ai-plan-recommendation` |
| 화면 | `feature/core-views`, `feature/ui-responsive`, `feature/project-ux`, `feature/ui-icons`, `feature/ui-icons-apply`, `feature/ui-auth-layout`, `feature/site-images`, `feature/home-redesign`, `fix/home-readability`, `feature/ui-large-type`, `feature/home-visuals`, `feature/result-and-home`, `feature/ui-core-flow`, `feature/responsive-screens` |
| 버그 수정과 테스트 | `fix/unconfirmed-advisory-count`, `fix/existing-vulnerabilities`, `fix/existing-conflict-reason`, `fix/alternative-spacing`, `fix/approved-version-analysis`, `fix/dialog-navigation`, `fix/final-check`, `test/analysis-flow`, `test/full-user-flow` |
| 문서와 배포 준비 | `docs/design-deliverables`, `docs/home-screen-design`, `feature/deploy-ready` |

## 커밋과 MR 화면

아래 세 장은 2026-12-23 9시 20분쯤 GitLab에서 찍었습니다.

**커밋 목록** (`develop` e54e11e 시점). 두 사람의 커밋이 이어지고, 작업마다 브랜치를 병합했습니다.

![GitLab 커밋 목록. 김승현과 하연주의 커밋과 병합 기록이 시간순으로 보인다](images/gitlab-commits.jpg)

**병합한 MR 목록**

![GitLab에서 병합된 MR 67개 가운데 최근 목록. 제목, 번호, 작성자와 Merged 표시가 보인다](images/gitlab-merge-requests.jpg)

**MR 하나의 예: [!31](https://lab.ssafy.com/yeondyu0219/final-pjt/-/merge_requests/31)**. 하연주가 목적, 변경 내용, 계약 변경, 테스트 결과를 적었고 김승현이 병합했습니다.

![MR !31 상세 화면. 기존 취약점을 추가 요청 판정에서 분리한 이유와 테스트 결과, 김승현이 병합한 기록이 보인다](images/gitlab-merge-request-31.jpg)

## 코딩 에이전트 사용 규칙

- 모든 에이전트는 작업 전 [`AGENTS.md`](../AGENTS.md)를 읽습니다. Codex는 `AGENTS.md`를, Claude Code는 `CLAUDE.md`를 통해 같은 지침을 불러옵니다.
- 규칙 변경은 `AGENTS.md`에서만 합니다.
- 세션을 목적별(구현 / 코드리뷰 / 테스트 / UI·UX / 데이터 조사)로 나누고, 같은 파일을 여러 에이전트가 동시에 수정하지 않습니다.
- 사용자 승인 없이 commit, push, MR merge, 배포하지 않습니다.
