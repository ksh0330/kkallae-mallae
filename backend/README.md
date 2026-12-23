# backend

Django 5.2 + Django REST Framework 기반 백엔드 프로젝트입니다.

## 앱 구성 및 담당

- 공통 설정: `config/` (`settings.py`, `urls.py`, `exceptions.py`, `/api/health/`)
  - 인증: `DRF TokenAuthentication` (`rest_framework.authtoken`)
  - 기본 권한: `IsAuthenticated` (공개 API만 개별 `AllowAny` 지정)
  - 공통 오류 포맷: `{"error": {"code", "message", "details"}}` (`config.exceptions.AppAPIException` 상속 가능)
  - 공통 권한 클래스: `accounts.permissions` (`IsOwner`, `IsOwnerOrReadOnly`, `IsProjectOwner`), 팀원이 아니면 404를 내는 `get_project_or_404()`
- 김승현 담당: `accounts` (`AUTH_USER_MODEL = 'accounts.User'`, email 필수·unique), `projects` (`<project_id>/analyses/`, `<project_id>/recommendations/` include 연결 완료), `community`, `explanations`(AI 설명과 제안, 사용 한도. URL은 `recommendations/ai_urls.py`)
- 하연주 담당: `packages`, `vulnerabilities`, `analysis` (`project_urls.py`), `recommendations`, `reports`(분석 결과 Markdown 보고서. 모델 없음)

공통 설정(`config/settings.py`, `config/urls.py`, `requirements.txt`)과 공통 모델 변경은 사전 합의 후 진행합니다.

## 로컬 실행 방법

저장소 루트에서 가상환경 생성 및 패키지 설치:

```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r backend/requirements.txt
cp .env.example .env
```

배포 서버에서는 `requirements-prod.txt`를 설치하고 `DATABASE_URL`로 PostgreSQL에 연결합니다. 순서와 환경 변수는 [배포 안내](../docs/deployment.md)에 있습니다.

마이그레이션, 테스트 및 개발 서버 실행:

```bash
cd backend
python manage.py migrate
python manage.py loaddata catalog    # 비어 있는 DB에만, 약 1분
python manage.py test                # SQLite에서는 PostgreSQL 전용 1개를 건너뜀
python manage.py runserver 8000
```

헬스체크 확인: `GET http://localhost:8000/api/health/`
