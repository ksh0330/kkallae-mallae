# DepVerdict (가칭)

> AI 기반 오픈소스 의존성 분석 및 보안 취약점 대응 플랫폼
> SSAFY 16기 Python 5반 1팀 최종 관통 프로젝트

Python 프로젝트의 의존성(requirements.txt)을 등록·분석하고, PyPI와 OSV의 실제 공개 데이터로 패키지 정보와 알려진 취약점을 검증합니다.
대응 후보와 근거를 제시하고, 사용자가 직접 판단·대응한 뒤 재검증하며 이력을 남깁니다.

- 정형 검증(데이터 조회, 버전 비교, 취약점 영향 판정, 권한 검사)은 백엔드의 결정론적 로직이 수행합니다.
- 생성형 AI(GMS)는 검증 엔진을 대체하지 않고, 제공된 근거(Evidence)를 설명하고 검토 가이드를 제공합니다.
- 알려진 취약점이 없다는 결과는 안전 보증이 아니며, 수정 버전은 호환성이 보장되지 않은 **후보**입니다.
- 외부 API 조회 실패는 "취약점 없음"이 아니라 "조회 실패/미확인"으로 표시합니다.

> 현재 상태: Backend(Django 5.2 + DRF) 및 Frontend(Vue 3 + Vite) 초기 프로젝트 뼈대 구성 완료. 기능 구현은 [`docs/team-plan.md`](docs/team-plan.md) 기준으로 진행합니다.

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
| DB | Django ORM 기반 관계형 DB (초기 개발 SQLite, 통합 환경은 협의) |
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
├── backend/           # Django 5.2 + DRF 프로젝트 (config + 7개 앱 뼈대)
├── frontend/          # Vue 3 + Vite SPA (공통 레이아웃 + 도메인별 라우터)
└── docs/              # 기획·설계 산출물, 데이터 조사 기록
```

## 시작하기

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
- API Key(GMS 등)는 Backend `.env`에만 둡니다. Vite의 `VITE_` 변수는 브라우저에 그대로 노출되므로 비밀값을 넣지 않습니다.

### Backend 실행 (Django 5.2 + DRF)

```bash
python -m venv .venv
# Windows (PowerShell): .venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
pip install -r backend/requirements.txt

cd backend
python manage.py migrate
python manage.py test
python manage.py runserver 8000
```

- 헬스체크: `GET http://localhost:8000/api/health/`

### Frontend 실행 (Vue 3 + Vite)

```bash
cd frontend
npm install
npm run dev
```

- 기본 개발 서버: `http://localhost:5173` (Backend CORS 허용 기본값과 일치)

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

<!-- 프로젝트 종료 전 작성: 실제 생성한 브랜치 목록과 용도, GitLab 커밋/MR 스크린샷, 초기 원칙 준수 점검 결과 -->

작성 예정.

## 학습 기록

<!-- 명세서 1.7: 기획·설계 과정에서 학습한 내용, 어려웠던 부분, 새로 배운 것, 느낀 점 -->

작성 예정.
