# 화면 설계

> 2026-12-22, `develop` 20ff895의 라우터(`frontend/src/router/`)와 화면 코드를 보고 정리했습니다. 개발 전에 만든 와이어프레임이 아니라 **지금 구현된 화면**의 설명입니다.
> 화면 캡처는 2026-12-24에 `develop` 6960840을 너비 1440px로 찍었습니다. 시연용 계정과 데이터이며, 판정과 분석은 실제 조회 결과입니다.

## 화면 목록

| 경로 | 화면 | 접근 |
|---|---|---|
| `/` | [홈](#홈) | 누구나 |
| `/login` | [로그인](#로그인) | 비회원만 |
| `/register` | [회원가입](#회원가입) | 비회원만 |
| `/projects` | [프로젝트 목록](#프로젝트-목록) | 회원 |
| `/projects/:projectId` | [프로젝트 상세](#프로젝트-상세) | 그 프로젝트의 팀원 |
| `/analyses/:analysisId` | [분석 결과](#분석-결과) | 그 프로젝트의 팀원 |
| `/packages` | [패키지 목록](#패키지-목록) | 누구나 |
| `/packages/:name` | [패키지 상세](#패키지-상세) | 누구나. 추천과 추가 요청은 회원 |
| `/gitignore` | [.gitignore 만들기](#gitignore-만들기) | 누구나. 내 프로젝트에 맞추기는 회원 |
| `/ai-usage` | [AI 사용 한도](#ai-사용-한도) | 회원 |
| `/community` | [커뮤니티 목록](#커뮤니티-목록) | 누구나 |
| `/community/:postId` | [글 상세](#글-상세) | 누구나. 댓글과 좋아요는 회원 |
| `/community/new` | [글쓰기](#글쓰기와-글-수정) | 회원 |
| `/community/:postId/edit` | [글 수정](#글쓰기와-글-수정) | 작성자 |
| 그 밖의 주소 | [페이지 없음](#페이지-없음) | 누구나 |

## 이동 동선

```mermaid
flowchart TD
    home["홈"]
    login["로그인"]
    register["회원가입"]
    projects["프로젝트 목록"]
    project["프로젝트 상세"]
    analysis["분석 결과"]
    packages["패키지 목록"]
    package["패키지 상세"]
    community["커뮤니티 목록"]
    post["글 상세"]
    edit["글쓰기, 글 수정"]
    usage["AI 사용 한도"]

    home -->|"비회원"| login
    home -->|"비회원"| register
    home -->|"회원"| projects
    home -->|"상단 메뉴"| packages
    home -->|"상단 메뉴"| community
    login <--> register
    login -->|"성공"| projects
    register -->|"성공"| projects
    projects --> project
    project -->|"결과 보기"| analysis
    analysis -->|"돌아가기"| project
    project -->|"대체 후보"| package
    packages --> package
    package -->|"추가 요청"| project
    package -->|"비회원"| login
    community --> post
    community -->|"글쓰기"| edit
    post -->|"내 글 수정"| edit
    edit -->|"저장"| post
    post -->|"관련 패키지"| package
    home -->|"회원: 하단 메뉴"| usage
    projects --> usage
    project --> usage
```

상단과 하단 메뉴는 모든 화면에 있지만, 그림에서는 홈에서만 이어 그렸습니다.

## 공통

| 항목 | 내용 |
|---|---|
| 상단 | 로고(홈으로 이동)와 메뉴. 홈, 패키지 검색, 커뮤니티, .gitignore, 내 프로젝트가 있음. 회원은 사용자명과 로그아웃, 비회원은 로그인과 회원가입이 함께 보임 |
| 하단 | 서비스 설명, 상단과 같은 메뉴(회원은 AI 사용 한도 포함), 데이터 출처(PyPI, OSV) 링크, "취약점 없음"은 안전 보증이 아니라는 안내, 만든 사람 |
| 입력란 | 틀린 값을 넣고 잠시 멈추거나 제출하면 입력란 아래에 이유를 표시. 비밀번호는 보이기, 숨기기 버튼 제공 |
| 상태 | 로딩, 빈 결과, 오류를 따로 표시. 다시 불러올 수 있는 오류에는 다시 시도 버튼 |
| 로그인이 필요한 화면 | 비회원이 열면 `/login?redirect=원래 주소`로 이동하고, 로그인하면 원래 화면으로 돌아감 |
| 로그아웃과 만료 | 로그아웃하면 로그인 화면으로 이동. 토큰이 만료되면 로그인이 필요한 화면에서만 이동 |
| 권한이 없는 프로젝트 | API가 404를 돌려주고 화면은 찾을 수 없다고 안내 |

AI 버튼은 서버에서 AI를 켰을 때만 보입니다. 버튼이 있는 화면은 `GET /ai/status/`로 켜져 있는지 확인합니다.

아래 API 주소는 모두 `/api`로 시작합니다. 요청과 응답 형식은 [팀 작업 기준](../team-plan.md) 5절에 있습니다.

## 홈

로그인해도 같은 서비스 소개를 보여줍니다. 회원은 상단의 내 프로젝트로 이동합니다.

![홈의 첫 화면. 파란 블록 이미지 위에 "깔까 말까 고민될 때"와 서비스 소개가 있다](../images/screen-home.jpg)

홈의 첫 화면

| 항목 | 내용 |
|---|---|
| 목적 | 처음 온 사람에게 설치 전에 확인해야 하는 이유와 서비스가 하는 일을 소개 |
| 주요 요소 | 아래 표의 구역을 위에서부터 차례로 표시 |
| API | 없음. 소개에 나오는 예시는 화면에 저장된 내용 |
| 접근 | 누구나 |
| 이동 | 상단 메뉴로 내 프로젝트, 패키지 검색, 커뮤니티, .gitignore, 로그인, 회원가입 |

| 구역 | 내용 |
|---|---|
| 첫 화면 | 큰 이미지와 서비스 소개 |
| 예시 이야기 | 패키지 하나를 설치하면 다른 패키지도 함께 설치되는 과정을 그림으로 설명 |
| 사용 방법 | 세 단계의 화면을 옆으로 넘기며 소개 |
| 주요 기능 | 의존성 분석부터 취약점 대응까지의 기능 |
| 혼자서도, 팀으로도 | 혼자 쓸 때와 팀으로 쓸 때의 순서 |
| 자주 묻는 질문 | 누르면 답이 펼쳐짐 |

## 로그인

![로그인 화면. 왼쪽에 블록 이미지, 오른쪽에 이메일과 비밀번호 입력란이 있다](../images/screen-login.jpg)

로그인. 회원가입도 같은 배치를 사용

| 항목 | 내용 |
|---|---|
| 목적 | 계정으로 로그인 |
| 주요 요소 | 이메일, 비밀번호, 회원가입 링크, 로그인 만료 안내 |
| API | `POST /accounts/login/` |
| 접근 | 비회원. 로그인한 상태면 프로젝트 목록으로 이동 |
| 이동 | 성공하면 원래 보려던 화면이나 프로젝트 목록 |

## 회원가입

| 항목 | 내용 |
|---|---|
| 목적 | 계정을 만들고 바로 로그인 |
| 주요 요소 | 사용자명(2~30자), 이메일, 비밀번호(8자 이상, 영문, 숫자, 특수문자 중 2가지 이상), 비밀번호 확인, 로그인 링크 |
| API | `POST /accounts/register/` |
| 접근 | 비회원. 로그인한 상태면 프로젝트 목록으로 이동 |
| 이동 | 성공하면 원래 보려던 화면이나 프로젝트 목록 |

## 프로젝트 목록

![프로젝트 목록. 지금 할 일과 프로젝트 카드가 보인다](../images/screen-projects.jpg)

프로젝트 목록

![만들고 싶은 서비스를 적고 받은 AI의 제안 3개](../images/screen-project-new.jpg)

새 프로젝트를 만들 때 받은 AI의 제안

| 항목 | 내용 |
|---|---|
| 목적 | 내가 속한 프로젝트를 보고 새로 만들기 |
| 주요 요소 | 최근 프로젝트 5개에서 모은 지금 할 일(3개까지). 프로젝트별 이름, 내 역할, 소유자, Python 버전, 운영체제, 기다리는 요청 수와 최신 분석 비율(최근 5개). 새 프로젝트 양식(이름, 설명, 세 자리 Python 버전, 운영체제, 패키지 20개까지). 만들 서비스를 적어 AI의 제안 3개를 받거나, 내 프로젝트(없으면 관심 분야)에 맞춘 추천 5개를 이유와 함께 받음. 고르면 양식이 채워지고 되돌릴 수 있음. 패키지는 이름 자동완성, 용도별 목록 14가지, AI 추천으로 고름. AI를 켜면 남은 횟수 표시 |
| API | `GET /projects/`, 최근 5개는 `GET /projects/{id}/`와 추가 요청, 분석 목록, `POST /projects/`, `GET /projects/starters/`, `GET /packages/?q=`(자동완성), `POST /ai/project-ideas/`, `GET`과 `POST /ai/personal-ideas/`, `POST /ai/package-ideas/`, `GET /ai/usage/` |
| 접근 | 회원 |
| 이동 | 프로젝트 이름을 누르거나 새로 만들면 프로젝트 상세. 고른 패키지는 상세 화면에서 하나씩 추가 요청으로 올라감. `?new=1`로 열면 새 프로젝트 양식이 펼쳐짐. 남은 횟수 옆 링크 → AI 사용 한도 |

## 프로젝트 상세

![프로젝트 이름과 팀 환경, 지금 할 일이 위에 있고 그 아래에 왼쪽 단계와 요청 승인이 보인다](../images/screen-project.jpg)

프로젝트 상세의 위쪽

![python-jose 요청이 확인 필요로 판정되고 이유로 취약점 기록이 나온 화면](../images/screen-request.jpg)

추가 요청의 판정과 이유

![일괄 승인 창. 통과한 httpx와 PyJWT, 확인 필요한 python-jose의 이유가 보인다](../images/screen-bulk.jpg)

일괄 승인

![파일을 끌어다 놓는 자리와 파일 선택 버튼이 있는 의존성 파일 구역](../images/screen-upload.jpg)

의존성 파일 올리기

| 항목 | 내용 |
|---|---|
| 목적 | 팀의 의존성을 분석하고 추가 요청을 판정, 승인 |
| 접근 | 팀원. 정보 수정, 팀원 검색과 추가, 삭제는 소유자만 |
| 이동 | 분석 결과, 대체 후보의 패키지 상세, AI 사용 한도, 프로젝트 목록. `?request=패키지`로 열면 추가 요청 양식에 이름이 채워짐 |

| 영역 | 주요 요소 | API |
|---|---|---|
| 제목 | 이름, 설명 | `GET /projects/{id}/`, `GET /projects/{id}/members/` |
| 지금 할 일 | 파일 올리기, 취약점이 있는 패키지, 내가 결정할 요청, 분석하지 않은 파일, 확인하지 못한 패키지 중 해당하는 것을 급한 순서로 3개까지. 없으면 표시하지 않음. `#files`, `#analysis`, `#request-번호`로 해당 구역을 엶 | 추가 요청과 분석 목록의 응답, `GET /analyses/{id}/` |
| 패키지 추가 요청 | 요청 양식(이름 자동완성, 용도별 목록, 기능으로 AI 추천받기), 프로젝트를 만들 때 고른 패키지의 진행 상태, 요청 목록, 판정과 이유, 판정에서 확인한 버전, 요청 전부터 있던 취약점, 환경별 결과, 대체 후보, 결정 메모, 승인, 거절 | `GET`과 `POST /projects/{id}/package-requests/`, `PATCH /projects/{id}/package-requests/{rid}/`, `GET /packages/?q=`, `GET /projects/starters/`, `POST /ai/package-ideas/`, `GET /ai/usage/` |
| 취약점과 충돌 분석 | 분석 실행, 결과 목록과 결과별 비율 막대 | `GET`과 `POST /projects/{id}/analyses/` |
| 의존성 파일 | 최근 등록 시각, 등록 방법, 내용 해시, 파일을 끌어다 놓거나 골라서 올리기(100KB까지, lock 파일은 2MB까지, 패키지 99개까지), 지난 파일 | `POST /projects/{id}/dependency-files/` |
| 파일 받기 | 분석 보고서, `requirements.txt`, `constraints.txt`, `AGENTS.md`를 하나씩 또는 모두 받기 | `GET /analyses/{id}/report/`, `GET /projects/{id}/baseline/?type=` |
| 프로젝트 설정 | 정보 수정, 팀원 목록, 사용자명이나 이메일로 팀원을 찾아 추가, 삭제 | `PATCH`과 `DELETE /projects/{id}/`, `GET /projects/{id}/member-candidates/?q=`, `POST /projects/{id}/members/` |
| AI 설명 | 추가 요청의 판정 설명. 서버에서 켰을 때만 표시 | `GET /ai/status/`, `POST /ai/explanations/` |

승인할 수 있는 조건은 [Use Case Diagram의 승인 규칙](use-case.md#승인-규칙)에 있습니다.

## 분석 결과

![취약한 패키지 4개와 함께 설치되는 취약 패키지 1개를 찾았다는 요약과 비율 막대, 지금 할 일](../images/screen-analysis-summary.jpg)

분석 요약

![이미지 변환 서버의 버전 충돌 2건. Dockerfile과 requirements.txt의 gunicorn, werkzeug 버전이 다르다](../images/screen-conflict.jpg)

버전 충돌

![지난 분석의 취약점 20개가 이번에 0개로 줄고 해결 20개가 표시된 화면](../images/screen-compare.jpg)

지난 분석과 비교

![패키지별 현재 버전과 두 가지 방법의 버전, 남은 취약점을 비교한 표](../images/screen-analysis.jpg)

버전 변경 두 가지 방법

![심각한 순서로 취약점 5개의 문제, 조건, 영향, 수정된 버전을 적은 AI 설명](../images/screen-ai.jpg)

AI 쉬운 설명

| 항목 | 내용 |
|---|---|
| 목적 | 취약점과 버전 변경 두 가지 방법을 비교 |
| 주요 요소 | 분석 상태와 요약, 결과별 비율 막대, 환경과 시각, 지금 할 일, 지난 분석과 비교(새로 생김, 해결됨, 그대로, 판단 못 함), 두 가지 방법 비교표(현재 버전, 변경할 버전, 남은 취약점, 환경별 결과, 바뀐 버전 복사), 패키지별 결과와 취약점, AI 설명 |
| API | `GET /analyses/{id}/`, `POST /projects/{id}/analyses/`, `GET /ai/status/`, `POST /ai/explanations/` |
| 접근 | 그 프로젝트의 팀원 |
| 이동 | 프로젝트 상세, 다시 분석한 새 결과, 이전 분석, OSV 취약점 페이지(외부) |

버전을 지정하지 않은 패키지는 현재 설치되는 버전으로 확인하고 "버전 미지정"으로 따로 표시합니다. 분석 결과 보고서(`GET /analyses/{id}/report/`)는 파일 받기 창에서 내려받습니다.

## 패키지 목록

![로그인 토큰으로 검색한 결과. PyJWT, python-jose 등이 관련도순으로 보인다](../images/screen-packages.jpg)

용도로 검색한 결과

| 항목 | 내용 |
|---|---|
| 목적 | 수집한 PyPI 패키지 검색 |
| 주요 요소 | 이름이나 용도로 검색(여러 단어, 한국어 용도 가능, 관련도 순), 패키지별 최신 버전, 배포일, 최신 버전 취약점 수와 전체 기록 수, 페이지 이동(20개씩) |
| API | `GET /packages/?q=&page=` |
| 접근 | 누구나 |
| 이동 | 패키지 이름 → 패키지 상세 |

## 패키지 상세

![python-jose와 용도가 비슷한 pyjwt, joserfc, jwcrypto 후보](../images/screen-package.jpg)

`python-jose`의 대체 후보

| 항목 | 내용 |
|---|---|
| 목적 | 패키지의 버전과 취약점을 확인하고 대체 후보를 찾거나 추가 요청 |
| 주요 요소 | 최신 버전 상태, 최근 버전, 알려진 취약점(최신 버전에 해당하는 것과 과거 기록), 비슷한 용도의 패키지, 패키지 정보(Python 조건, 라이선스, 다운로드 순위, 링크), 필수 의존성 |
| API | `GET /packages/{name}/`. 회원은 `GET /packages/{name}/alternatives/?project=`, `GET /projects/`도 사용 |
| 접근 | 누구나. 대체 후보와 추가 요청은 회원 |
| 이동 | 프로젝트를 골라 추가 요청 → `/projects/{id}?request=패키지`, 대체 후보와 의존성의 패키지 상세, OSV 취약점 페이지(외부) |

## AI 사용 한도

![AI를 쓸 수 있는 남은 횟수와 자주 묻는 질문](../images/screen-ai-usage.jpg)

AI 사용 한도

| 항목 | 내용 |
|---|---|
| 목적 | 내 계정이 AI를 몇 번 더 쓸 수 있는지, 어떤 기능이 횟수를 쓰는지 안내 |
| 주요 요소 | 오늘 사용량과 남은 횟수, 초기화 시각(매일 0시), 횟수를 쓰는 기능과 쓰지 않는 기능, 자주 묻는 질문. 결제나 유료 기능은 없음 |
| API | `GET /ai/usage/` |
| 접근 | 회원 |
| 이동 | 하단 메뉴와 AI 버튼 옆 링크로 들어옴 |

## 커뮤니티 목록

![말머리와 검색, 글 제목, 댓글 수, 좋아요가 보이는 커뮤니티 글 목록](../images/screen-community.jpg)

커뮤니티 목록(시연용 글)

| 항목 | 내용 |
|---|---|
| 목적 | 설치와 취약점 대응 경험 찾아보기 |
| 주요 요소 | 검색(제목, 내용, 패키지, 취약점 ID, 여러 단어, 관련도 순), 글쓰기, 제목, 결과와 환경, 작성자, 댓글 수, 좋아요 수, 페이지 이동(20개씩) |
| API | `GET /community/posts/?q=&package=&page=` |
| 접근 | 누구나 |
| 이동 | 글 상세, 글쓰기(비회원은 로그인 화면을 거침) |

## 글 상세

![말머리와 패키지 버전, 코드가 든 본문, 좋아요, 댓글과 대댓글](../images/screen-post.jpg)

글 상세(시연용 글)

| 항목 | 내용 |
|---|---|
| 목적 | 글과 댓글을 읽고 의견 남기기 |
| 주요 요소 | 제목, 내용, 결과, 패키지, 취약점, 운영체제, Python 버전, 좋아요, 댓글 |
| API | `GET`과 `DELETE /community/posts/{id}/`, `PUT`과 `DELETE /community/posts/{id}/like/`, `POST /community/posts/{id}/comments/`, `DELETE /community/posts/{id}/comments/{comment_id}/` |
| 접근 | 누구나. 좋아요와 댓글은 회원, 글과 댓글 삭제는 작성자 |
| 이동 | 글 수정, 패키지 상세, OSV 취약점 페이지(외부), 커뮤니티 목록 |

## 글쓰기와 글 수정

| 항목 | 내용 |
|---|---|
| 목적 | 경험을 글로 남기거나 고치기 |
| 주요 요소 | 제목, 내용(필수). 결과, 패키지, 패키지 버전, 취약점 ID, 운영체제, Python 버전(선택) |
| API | `POST /community/posts/`. 수정은 `GET`과 `PATCH /community/posts/{id}/` |
| 접근 | 글쓰기는 회원, 수정은 작성자 |
| 이동 | 저장하면 글 상세. `?package=`로 열면 패키지 이름이 채워짐 |

## .gitignore 만들기

| 항목 | 내용 |
|---|---|
| 목적 | 쓰는 운영체제, 언어, 도구에 맞는 `.gitignore`를 만들기 |
| 주요 요소 | 내 프로젝트에 맞추기(회원), 검색, 자주 쓰는 항목, 고른 항목과 고른 이유, `.gitignore`와 `.env.example` 미리보기, 복사, 두 파일을 zip으로 저장, 이미 올린 파일을 빼는 방법 |
| API | `GET /gitignore/templates/`, `GET /gitignore/?templates=`, `GET /gitignore/download/`, 회원은 `GET /projects/`와 `GET /gitignore/projects/{id}/` |
| 접근 | 누구나 |
| 이동 | 상단과 하단 메뉴에서 열기 |

- 무엇을 고르든 `.env`와 개인 키 파일 규칙을 마지막에 넣습니다. `.env.example`은 올라가게 둡니다.
- `.env.example`에는 라이브러리가 직접 읽거나 공식 문서에 나오는 이름만 값을 비워 넣습니다. 근거 주소는 `backend/gitignore/env_example.py`에 있습니다. 실제 `.env`는 읽지 않습니다.
- 템플릿은 [github/gitignore](https://github.com/github/gitignore)(CC0-1.0)를 저장소에 넣어 두고 쓰며, 외부 사이트를 부르지 않습니다. 가져온 커밋은 `backend/gitignore/data/templates.json`에 있습니다. Django와 Vite 항목은 직접 적었습니다(`backend/gitignore/library.py`).

## 페이지 없음

없는 주소를 열면 안내 문구와 홈으로 가는 버튼을 보여줍니다. API는 호출하지 않습니다.
