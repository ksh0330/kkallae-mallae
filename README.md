# 깔래말래

> AI 기반 오픈소스 의존성 분석 및 보안 취약점 대응 플랫폼
> SSAFY 16기 Python 5반 1팀 최종 관통 프로젝트

AI가 추천한 패키지를 설치하기 전에, 팀 환경에서 함께 설치되고 알려진 취약점이 남지 않는 조합인지 판정하고 팀의 기준으로 남기는 서비스입니다.
PyPI와 OSV의 실제 공개 데이터로 확인하며, AI 도구로 함께 개발하는 2~6인 입문자 팀을 위해 만들었습니다.

- 정형 검증(데이터 조회, 버전 비교, 취약점 영향 판정, 권한 검사)은 백엔드의 결정론적 로직이 수행합니다.
- 생성형 AI(GMS)는 검증 엔진을 대체하지 않고, 제공된 근거(Evidence)를 설명하고 검토 가이드를 제공합니다.
- 알려진 취약점이 없다는 결과는 안전 보증이 아니며, 수정 버전은 호환성이 보장되지 않은 **후보**입니다.
- 외부 API 조회 실패는 "취약점 없음"이 아니라 "조회 실패/미확인"으로 표시합니다.

## 핵심 기능과 구현 상태

`develop` 기준입니다(2026-12-22).

| 기능 | 내용 | 상태 |
|---|---|---|
| 홈 | 비회원에게는 서비스 소개, 회원에게는 최근 프로젝트 | 구현 |
| 회원 | 회원가입, 로그인, 로그아웃(토큰 인증). 가입 규칙과 입력 오류 안내 | 구현 |
| 팀 프로젝트 | 프로젝트 관리, 사용자명이나 이메일로 팀원을 찾아 추가, `requirements.txt` 업로드. 팀원이 아니면 404 | 구현 |
| 의존성 분석 | PyPI·OSV 실시간 조회, 취약점 판정, 분석 이력 | 구현 |
| 두 가지 안 | 함께 설치되는 버전 조합을 `uv`로 계산해 "주 버전 유지"와 "취약점 최소화" 안을 비교 | 구현 |
| 추가 요청과 승인 | 패키지 추가 요청을 자동 판정하고 팀원이 승인하거나 거절 | 구현 |
| 기준 내보내기 | 승인된 의존성을 `constraints.txt`나 `AGENTS.md` 문구로 내보내기 | 구현 |
| 패키지 탐색과 추천 | 이름이나 용도(한국어)로 검색, 상세, 대체 패키지 후보 | 구현 |
| 커뮤니티 | 설치·대응 경험 글, 검색, 댓글, 좋아요 | 구현 |
| 프로젝트 추천 | 적은 글이나 내 프로젝트, 관심 분야에 맞춘 AI의 제안(GMS)으로 이름, 설명, 패키지 채우기. 패키지 이름 자동완성과 용도별 목록 | 구현 |
| AI 사용 한도 | 계정마다 최근 24시간 20회(서버에서 확인). 남은 횟수와 안내 화면 | 구현 |
| AI 설명 | 분석 결과와 판정을 쉬운 말로 설명(GMS). 기본은 꺼짐 | 구현 |
| 재분석 비교 | 이전 분석과 달라진 취약점 표시. 지금은 이전 분석으로 가는 링크만 있음 | 미구현 |
| 취약점 대응 상태 | 대응 중, 조치함 등으로 바꾸기. 저장할 컬럼만 있음 | 미구현 |
| 배포 | 설정과 [안내 문서](docs/deployment.md) 준비. 실제 배포는 하지 않음 | 준비만 함 |

남은 일은 [`docs/analysis-requests.md`](docs/analysis-requests.md)에 있습니다.

### 화면

| 화면 | 주소 | 접근 |
|---|---|---|
| 홈 | `/` | 누구나 |
| 로그인, 회원가입 | `/login`, `/register` | 비회원 |
| 프로젝트 목록 | `/projects` | 회원 |
| 프로젝트 상세, 분석 결과 | `/projects/:projectId`, `/analyses/:analysisId` | 팀원 |
| 패키지 목록과 상세 | `/packages`, `/packages/:name` | 누구나 |
| 커뮤니티 목록과 글 상세 | `/community`, `/community/:postId` | 누구나 |
| 글쓰기, 글 수정 | `/community/new`, `/community/:postId/edit` | 회원, 작성자 |
| AI 사용 한도 | `/ai-usage` | 회원 |

화면별 요소와 API는 [화면 설계](docs/design/screen-design.md)에 있습니다.

### 추가 요청의 판정

여러 이유가 있으면 아래 순서로 가장 엄격한 결과를 씁니다. 판정은 코드가 하고 AI는 설명만 합니다.

| 결과 | 조건 |
|---|---|
| 차단 | PyPI에 없음, 악성 패키지 권고에 해당 |
| 확인 필요 | 함께 설치되지 않는 환경이 있음, 이 요청으로 알려진 취약점이 생김, 배포 후 7일 미만, 인기 패키지와 이름이 한 글자 다르거나 이웃한 두 글자의 순서가 바뀜 |
| 미확인 | 조회 실패, wheel이 없어 조합을 계산할 수 없음 |
| 통과 | 위에 해당하지 않음. 안전이나 호환성을 보장하지 않음 |

요청 전부터 있던 취약점은 판정에 넣지 않고 따로 보여줍니다. 코드와 응답 형식은 [`docs/team-plan.md`](docs/team-plan.md) 5절에 있습니다.

## 추천 알고리즘

**대체 패키지** (`backend/recommendations/`)

1. 카탈로그 패키지의 이름, 설명, 키워드, Topic 분류를 TF-IDF로 바꾸고 코사인 유사도를 구합니다.
2. 점수가 0.23 이상이고 공통 단어나 분류가 2개 이상인 패키지만 남깁니다. 같은 저장소의 패키지, 서로 의존하는 패키지, 확장 패키지는 뺍니다.
3. 최신 버전에 알려진 취약점이 있는 후보를 빼고 최대 5개를 고릅니다.
4. 프로젝트를 고르면 후보로 바꿨을 때 팀 환경에서 함께 설치되는지 계산해, 설치되는 후보를 먼저 보여줍니다.

점수는 설명이 비슷한 정도입니다. 바로 바꿔 쓸 수 있다는 뜻이 아닙니다.

**버전 조합** (`backend/analysis/resolver.py`)

취약점이 있는 패키지마다 알려진 취약점이 가장 적은 상위 버전 중 가장 낮은 것을 고르고, 모든 팀 환경에서 함께 설치되는지 `uv`로 확인합니다.
"주 버전 유지" 안은 직접 고정한 패키지의 주 버전을 바꾸지 않고, "취약점 최소화" 안은 주 버전 변경도 허용합니다.
측정 결과와 해석할 때 주의할 점은 [`version-plan-benchmark.md`](docs/data-research/version-plan-benchmark.md)에 있습니다.

## 생성형 AI 활용

- SSAFY GMS를 서버에서만 호출합니다. 저장된 판정을 쉬운 말로 설명하고, 만들 서비스나 기능에 맞는 프로젝트와 패키지를 제안합니다.
- 설명에는 판정, 이유 코드, 패키지와 버전, 취약점 ID만 보냅니다. 제안에는 사용자가 적은 글과 프로젝트가 이미 쓰는 패키지 이름을 보냅니다. 맞춤 추천에는 내가 속한 최근 프로젝트 5개의 이름, 설명, 패키지 이름이나 고른 관심 분야를 보냅니다. 업로드한 파일의 원문은 보내지 않습니다.
- 제안에서 카탈로그에 없는 패키지 이름은 뺍니다. 고른 패키지는 추가 요청으로 판정과 승인을 거칩니다.
- 설명에 근거에 없는 취약점 ID나 버전이 있으면 그 항목을 버립니다. 호출에 실패해도 판정 화면은 그대로 나옵니다.
- 같은 내용으로 물으면 저장한 답을 다시 씁니다. 설명, 제안, 맞춤 추천을 합쳐 계정마다 최근 24시간에 20회까지 호출합니다(기본값).

## 설계 문서

| 문서 | 내용 |
|---|---|
| [기획서](docs/design/service-plan.md) | 문제, 대상 사용자, 핵심 기능, 차별점, 범위 밖 항목 |
| [Use Case Diagram](docs/design/use-case.md) | 사용자별 기능과 승인 규칙 |
| [화면 설계](docs/design/screen-design.md) | 화면별 요소, API, 권한, 이동 동선 |
| [WBS·Gantt Chart](docs/design/wbs-gantt.md) | 작업 분해, 담당, 실제 기록과 남은 일정 |

## 데이터 모델

모델 18개의 ERD와 컬럼 설명은 [`docs/design/data-model-erd.md`](docs/design/data-model-erd.md)에 있습니다.

## 팀 구성 및 역할

| 이름 | 역할 | 담당 영역 |
|---|---|---|
| 하연주 | 팀장 · 데이터 수집 및 검증 엔진 | packages, vulnerabilities, analysis, recommendations, PyPI/OSV 연동, Evidence, 패키지 탐색·분석·추천 결과 화면 |
| 김승현 | 서비스 기반 및 사용자 기능 | accounts, projects, community, 인증/권한, AI 설명(GMS), 공통 레이아웃, 로그인·프로젝트·커뮤니티 화면, 전체 서비스 통합 |

공통 파일(settings, root urls, Vue router, package.json, requirements 등)은 김승현만 수정합니다. 전체 목록과 모델·API 계약은 [`docs/team-plan.md`](docs/team-plan.md)를 따릅니다.

## 기술 스택

| 구분 | 기술 |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Frontend | Vue 3 SPA (Vite) |
| DB | SQLite (Django ORM). 배포할 때는 PostgreSQL |
| 버전 조합 계산 | uv (패키지를 설치하지 않고 계산만 함) |
| 외부 데이터 | PyPI JSON API, OSV API |
| 생성형 AI | SSAFY GMS (서버에서만 호출) |

공식 명세서 제약: Backend는 Django, Frontend는 Vue 또는 Vanilla JS만 사용합니다. 그 외 프레임워크는 사용하지 않습니다.

## 저장소 구조

```
final-pjt/
├── AGENTS.md          # 모든 코딩 에이전트 공통 지침 (원본)
├── CLAUDE.md          # Claude Code용 연결 파일 (AGENTS.md를 불러옴)
├── README.md
├── .env.example       # Backend 환경 변수 템플릿
├── .gitignore
├── .gitattributes     # 줄바꿈 LF 통일
├── backend/           # Django 5.2 + DRF (config와 앱 8개)
├── frontend/          # Vue 3 + Vite SPA
├── data/              # 데이터 수집 스크립트, 출처와 검증 기록
└── docs/              # 팀 작업 기준, 설계 문서, 측정 기록
```

## 시작하기

Python 3.12와 Node.js 24에서 확인했습니다. 분석과 추가 요청은 PyPI와 OSV를 실시간으로 조회하므로 인터넷 연결이 필요합니다.

```bash
git clone https://lab.ssafy.com/yeondyu0219/final-pjt.git
cd final-pjt
git switch develop
```

환경 변수 설정:

```bash
cp .env.example .env                    # Backend
cp frontend/.env.example frontend/.env  # Frontend
```

- `.env`는 절대 커밋하지 않습니다(`.gitignore`에 포함).
- 템플릿의 기본값으로 바로 실행됩니다. 이름별 용도는 아래와 같습니다.
- API Key(GMS 등)는 Backend `.env`에만 둡니다. Vite의 `VITE_` 변수는 브라우저에 그대로 노출되므로 비밀값을 넣지 않습니다.

| 파일 | 변수 | 용도 |
|---|---|---|
| `.env` | `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` | Django 기본 설정. 배포할 때는 `DJANGO_SECRET_KEY` 필수 |
| `.env` | `CORS_ALLOWED_ORIGINS` | API를 호출할 수 있는 화면 주소 |
| `.env` | `PYPI_BASE_URL`, `OSV_API_BASE_URL`, `EXTERNAL_API_TIMEOUT_SECONDS` | 외부 조회 |
| `.env` | `AI_EXPLANATION_ENABLED`, `GMS_API_KEY`, `GMS_API_BASE_URL`, `GMS_MODEL` | AI를 켤 때만 필요 |
| `.env` | `AI_EXPLANATION_TIMEOUT_SECONDS`, `AI_EXPLANATION_USER_DAILY_LIMIT`, `AI_EXPLANATION_DAILY_LIMIT` | AI 대기 시간과 사용 한도. 비우면 기본값 |
| `frontend/.env` | `VITE_API_BASE_URL`, `VITE_API_TIMEOUT_MS` | API 주소와 대기 시간 |

배포 서버에만 쓰는 변수는 [배포 안내](docs/deployment.md#환경-변수)에 있습니다.

### Backend 실행 (Django 5.2 + DRF)

```bash
python -m venv .venv
# Windows (PowerShell): .venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
pip install -r backend/requirements.txt

cd backend
python manage.py migrate
python manage.py loaddata catalog    # 처음 한 번만, 약 1분
python manage.py runserver 8000
```

- `loaddata catalog`는 패키지 1,213개와 버전, 의존성, 취약점을 넣습니다. **비어 있는 DB에만** 실행하세요. 번호(pk)를 그대로 복원하므로 이미 데이터가 있으면 덮어쓸 수 있습니다. 기존 DB를 갱신하는 방법은 [`data/README.md`](data/README.md)에 있습니다.
- 커뮤니티 예시 글이 필요하면 `python manage.py loaddata community_examples`를 실행합니다(선택). 글 3개가 들어가며, 여러 번 실행해도 늘어나지 않습니다.
- 테스트: `python manage.py test` (345개. SQLite에서는 PostgreSQL 전용 1개를 건너뜀)
- 이름이 비슷한 패키지 검사는 기본으로 카탈로그의 인기 패키지만 비교합니다. `python data/scripts/collect_targets.py`로 상위 15,000개 목록을 받으면, 그 목록에 있는 이름은 경고에서 빠집니다.
- 헬스체크: `GET http://localhost:8000/api/health/`

### Frontend 실행 (Vue 3 + Vite)

```bash
cd frontend
npm install
npm run dev
```

- 개발 서버: `http://localhost:5173` (Backend CORS 허용 기본값과 일치)
- 빌드 확인: `npm run build`

### AI 켜기 (선택)

AI 설명, 프로젝트·패키지 제안, 맞춤 추천을 함께 켭니다. 저장소 루트의 `.env`에 `GMS_API_KEY`, `GMS_API_BASE_URL`, `GMS_MODEL`을 넣고 `AI_EXPLANATION_ENABLED=True`로 바꾼 뒤 서버를 다시 시작합니다.
`backend/`에서 `python manage.py check_gms`로 연결을 확인할 수 있으며, GMS 사용량이 조금 차감됩니다. 켜지 않으면 AI 버튼이 나오지 않고, 용도별 목록은 그대로 쓸 수 있습니다.

## Git 협업 규칙 (NF1201)

### 브랜치 전략 — 짧은 GitLab Flow

| 브랜치 | 용도 |
|---|---|
| `main` | 제출·시연 가능한 안정 버전. 직접 push 금지. develop 통합 확인 후 팀장이 반영 |
| `develop` | 통합 브랜치. feature 브랜치의 MR 대상 |
| `feature/<이슈번호>-<이름>` | 기능 개발 (예: `feature/18-osv-parser`) |
| `fix/<이슈번호>-<이름>` | 버그 수정 |
| `chore/<이름>` | 설정·환경·프로젝트 뼈대 작업 (예: `chore/project-scaffold`) |
| `docs/<이름>` | 문서 작업 |
| `test/<이름>` | 테스트 작업 |

작업 흐름:

1. `develop`을 최신으로 pull
2. 이슈 단위로 feature 브랜치 생성, 담당 영역만 수정
3. 작고 목적이 분명한 커밋
4. push 후 GitLab Merge Request 생성 (관련 이슈, 변경 내용, 테스트 결과, 스크린샷, 미해결 사항 기재)
5. 상대방 리뷰 후 `develop`에 병합
6. 병합 후 각자 `develop`을 pull해 통합 상태 확인

금지: `main` 직접 push, force push, 다른 사람 브랜치 직접 수정, 승인 없는 MR 병합.
충돌 시 무작정 해결하지 않고, 충돌 파일·원인·양쪽 변경 의도를 확인한 뒤 합의해서 해결합니다.

### 커밋 메시지

Conventional Commits 형식을 사용합니다.

```
feat: add OSV vulnerability lookup
fix: handle empty requirements file
test: add project permission tests
docs: update API contract
refactor: split package normalization logic
chore: set up development environment
```

- 하나의 논리적 변경 단위로 커밋합니다.
- 커밋 제목·본문에 AI 도구/모델 이름, 홍보 문구, 자동 서명을 넣지 않습니다.
- AI를 공동 작성자로 표시하는 `Co-authored-by` trailer를 추가하지 않습니다.
- AI가 만든 변경도 담당자가 diff와 테스트를 직접 확인한 뒤 커밋합니다.

## 코딩 에이전트 사용 규칙

- 모든 에이전트는 작업 전 [`AGENTS.md`](AGENTS.md)를 읽습니다. Codex는 `AGENTS.md`를, Claude Code는 `CLAUDE.md`를 통해 같은 지침을 불러옵니다.
- 규칙 변경은 `AGENTS.md`에서만 합니다.
- 세션을 목적별(구현 / 코드리뷰 / 테스트 / UI·UX / 데이터 조사)로 나누고, 같은 파일을 여러 에이전트가 동시에 수정하지 않습니다.
- 사용자 승인 없이 commit, push, MR merge, 배포하지 않습니다.

## 기준 문서

- 공용 Google Drive: https://drive.google.com/drive/folders/1EAsXzkxAAFn--4OAJ1a_QOj7tsEkBj3x
- 세부 링크와 명세서 요구사항 매핑: [`docs/README.md`](docs/README.md)

## 협업 증빙

<!-- 남은 것: GitLab 커밋/MR 스크린샷, 초기 원칙 준수 점검 결과 -->

2026-12-22 17시 55분까지 `develop`에 MR 64개(!1~!64)를 병합했습니다. 병합한 브랜치는 원격에서 지우므로 주요 브랜치를 아래에 적습니다.

| 종류 | 주요 브랜치 |
|---|---|
| 프로젝트 설정 | `chore/project-scaffold`, `chore/common-config`, `chore/add-uv` |
| 데이터와 분석 | `feature/data-collection`, `feature/live-lookup`, `feature/resolver`, `feature/benchmark`, `feature/submission-fixture` |
| 패키지와 추천 | `feature/package-recommendations`, `feature/request-from-package`, `feature/keyword-search`, `feature/plain-wording` |
| 회원과 프로젝트 | `feature/auth-api`, `feature/project-models`, `feature/project-api`, `feature/package-requests`, `feature/project-analysis-link`, `feature/input-rules`, `feature/form-feedback`, `feature/project-summary`, `feature/project-form-polish` |
| 커뮤니티와 AI | `feature/community`, `feature/ai-explanation`, `feature/project-ideas`, `feature/ai-usage-page`, `feature/personal-project-ideas` |
| 화면 | `feature/core-views`, `feature/ui-responsive`, `feature/project-ux`, `feature/ui-icons`, `feature/ui-icons-apply`, `feature/ui-auth-layout`, `feature/site-images`, `feature/home-redesign`, `fix/home-readability` |
| 버그 수정과 테스트 | `fix/unconfirmed-advisory-count`, `fix/existing-vulnerabilities`, `fix/existing-conflict-reason`, `fix/alternative-spacing`, `fix/approved-version-analysis`, `test/analysis-flow` |
| 문서와 배포 준비 | `docs/design-deliverables`, `docs/home-screen-design`, `feature/deploy-ready` |

커밋·MR 스크린샷은 추가 예정입니다.

## 학습 기록

<!-- 명세서 1.7: 기획·설계 과정에서 학습한 내용, 어려웠던 부분, 새로 배운 것, 느낀 점 -->

작성 예정.
