# 다른 PC에서 이어 하기

2026-12-23 기준입니다. 작업 규칙은 [`AGENTS.md`](../AGENTS.md)와 [`team-plan.md`](team-plan.md), Git 규칙은 [README](../README.md#git-협업-규칙-nf1201)를 따릅니다.

## 준비물

- Git, Python 3.12, Node.js 24 (Windows PowerShell 기준)
- `uv`는 `backend/requirements.txt`로 함께 설치되므로 따로 받지 않습니다.
- 인터넷 연결 (분석은 PyPI와 OSV를 실시간으로 조회합니다)

## 처음 한 번

```powershell
git clone https://lab.ssafy.com/yeondyu0219/final-pjt.git
cd final-pjt
git switch develop
Copy-Item .env.example .env
Copy-Item frontend\.env.example frontend\.env
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
cd backend
python manage.py migrate
python manage.py loaddata catalog              # 패키지·취약점 자료. 빈 DB에만, 약 1분
python manage.py loaddata community_examples   # 커뮤니티 예시 글(선택)
cd ..\frontend
npm ci
```

시연용 계정과 프로젝트는 [README의 Backend 실행](../README.md#backend-실행-django-52--drf)에 있는 `seed_demo`를 씁니다.

## `.env`

값은 저장소에 없습니다. 원래 PC의 `.env`를 직접 옮기거나 새로 넣고, 커밋하지 않습니다. 항목 설명은 [`.env.example`](../.env.example)에 있습니다.

- 그대로 실행해도 되는 것: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `PYPI_BASE_URL`, `OSV_API_BASE_URL`
- AI를 켤 때 필요한 것: `AI_EXPLANATION_ENABLED`, `GMS_API_KEY`, `GMS_API_BASE_URL`, `GMS_MODEL`

## 켜기

터미널 두 개를 씁니다. 화면은 <http://localhost:5173>입니다.

```powershell
.venv\Scripts\Activate.ps1; cd backend; python manage.py runserver 8000
```

```powershell
cd frontend; npm run dev
```

## 매번 받을 때

```powershell
git switch develop; git pull
```

그다음 `pip install -r backend\requirements.txt`, `python manage.py migrate`(backend), `npm ci`(frontend)를 다시 합니다. `migrate`를 빼먹으면 AI 남은 횟수 등이 나오지 않습니다.

저장해 둔 취약점 자료를 새로 받을 때는 `backend`에서 `python manage.py refresh_security_data`를 씁니다.

## 남은 일

- [ ] 최종 확인: 처음 온 사용자처럼 전체 화면 둘러보기, 휴대폰 너비 확인, 전체 테스트 한 번
- [ ] 본인 AI 키를 실제 키로 확인
- [ ] 화면 캡처 다시 찍기 (README의 캡처는 최근 화면 변경 전입니다)
- [ ] README의 학습 기록과 캡처
- [ ] 발표 자료
- [ ] `develop`에서 `main`으로 MR, 병합
- [ ] 제출

배포는 하지 않았습니다. 하려면 [배포 안내](deploy.md)를 따릅니다.
