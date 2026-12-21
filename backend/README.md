# backend

Django 5.2 + Django REST Framework 기반 백엔드 프로젝트입니다.

## 앱 구성 및 담당

- 공통 설정: `config/` (`settings.py`, `urls.py`, `/api/health/`)
- 김승현 담당: `accounts` (`AUTH_USER_MODEL = 'accounts.User'`), `projects`, `community`
- 하연주 담당: `packages`, `vulnerabilities`, `analysis`, `recommendations`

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

마이그레이션, 테스트 및 개발 서버 실행:

```bash
cd backend
python manage.py migrate
python manage.py test
python manage.py runserver 8000
```

헬스체크 확인: `GET http://localhost:8000/api/health/`
