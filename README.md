<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/github/logo-dark.svg">
  <img src="docs/images/github/logo-light.svg" alt="깔래말래" width="132">
</picture>

# 깔래말래

**Python 패키지를 넣기 전에 확인하고, 넣은 뒤에는 취약점을 찾아 고칩니다.**

[**서비스 바로 가기**](https://kkallae-mallae.netlify.app)&nbsp;&nbsp;&nbsp;[빠른 실행](#빠른-실행)&nbsp;&nbsp;&nbsp;[문서](docs/README.md)

![Django](https://img.shields.io/badge/Django-5.2-46539b) ![Vue](https://img.shields.io/badge/Vue-3-46539b) ![Data](https://img.shields.io/badge/data-PyPI%20%2B%20OSV-46539b)

</div>

![깔래말래 홈 화면](docs/images/screen-home.jpg)

> 첫 접속은 서버가 깨어나는 데 1분쯤 걸릴 수 있습니다. 배포 사이트의 AI 기능은 "내 정보"에서 [본인 API 키](docs/own-ai-key.md)(GMS, OpenAI, Claude, Gemini)를 등록해야 쓸 수 있습니다. 키는 서버에 저장하지 않고, 탭을 닫으면 지워집니다.

## 할 수 있는 일

- **분석**: `requirements.txt`, `pyproject.toml`, `uv.lock` 등을 올리면 알려진 취약점과 버전 충돌을 찾습니다. 함께 설치되는 패키지까지 확인합니다.
- **버전 정하기**: 함께 설치되는 버전 조합 두 가지를 비교해 적용하고, 다시 분석해 달라진 점을 봅니다.
- **팀 승인**: 새 패키지는 추가 요청으로 먼저 판정하고 팀원이 승인합니다.
- **패키지 검색과 커뮤니티**: 패키지의 버전과 취약점을 찾아보고 경험을 나눕니다.
- **`.gitignore` 만들기**: 항목을 골라 파일을 받습니다. 로그인 없이 쓸 수 있습니다.

## 화면

| 분석 결과 | 지난 분석과 비교 |
|:---:|:---:|
| ![분석 결과](docs/images/screen-analysis-summary.jpg) | ![지난 분석과 비교](docs/images/screen-compare.jpg) |
| **일괄 승인** | **커뮤니티** |
| ![일괄 승인](docs/images/screen-bulk.jpg) | ![커뮤니티](docs/images/screen-community.jpg) |

## 판정은 코드가, 설명은 AI가

취약점 영향, 버전 비교, 권한 검사는 서버 코드가 PyPI와 OSV의 공개 데이터로 판정합니다. AI는 그 근거를 쉬운 말로 설명하고, 코드가 계산한 후보 안에서만 버전을 고릅니다. 조회에 실패하면 "취약점 없음"이 아니라 "미확인"으로 표시합니다.

알려진 취약점이 없다는 결과는 안전 보증이 아니며, 수정 버전은 호환성을 확인해야 하는 후보입니다.

## 기술 스택

| 구분 | 기술 |
|---|---|
| Backend | Django, Django REST Framework |
| Frontend | Vue 3, Vite, Pinia |
| 데이터 | PyPI JSON API, OSV API |
| 버전 조합 계산 | uv |
| DB와 배포 | SQLite(로컬), Neon PostgreSQL, Render, Netlify |

## 빠른 실행

Python 3.11 이상과 Node.js 22 이상이 필요합니다. 아래는 Windows PowerShell 기준입니다.

```powershell
git clone https://github.com/ksh0330/kkallae-mallae.git
cd kkallae-mallae
Copy-Item .env.example .env
Copy-Item frontend\.env.example frontend\.env
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py loaddata catalog
..\.venv\Scripts\python.exe manage.py loaddata community
..\.venv\Scripts\python.exe manage.py runserver 8000
```

새 터미널에서 화면을 실행하고 <http://localhost:5173>을 엽니다.

```powershell
cd frontend
npm ci
npm run dev
```

macOS와 Linux에서는 `.venv/bin/python`을 씁니다. AI 기능은 화면의 "내 정보"에서 회사와 모델을 고르고 본인 키를 등록해 씁니다.

## 더 보기

- [기획서](docs/design/service-plan.md), [화면 설계](docs/design/screen-design.md), [ERD](docs/design/data-model-erd.md)
- [모델과 API 계약](docs/team-plan.md)
- [데이터 수집과 이용 조건](data/README.md)
- [배포 방법과 무료 플랜의 제한](docs/deploy.md)

## 만든 사람

| 이름 | 맡은 일 |
|---|---|
| [하연주](https://github.com/yeonddyu) | 데이터 수집, 검증 엔진, 분석과 추천, 시연 영상, 문서 |
| [김승현](https://github.com/ksh0330) | 계정, 프로젝트, 커뮤니티, AI 설명, 화면, 배포 |
