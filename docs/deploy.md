# 배포 안내

> 2026-12-24에 Netlify, Render, Neon 무료 플랜으로 배포했습니다. 화면 주소는 https://kkallae-mallae.netlify.app 입니다. 요금과 제한은 2026-12-22 기준이며 바뀔 수 있습니다.
>
> 배포는 이 저장소의 `deploy` 브랜치를 씁니다. `main`에만 올리면 배포되지 않습니다.

## 추천 구성

| 부분 | 서비스 | 설정 파일 |
|---|---|---|
| Vue 화면 | Netlify | `netlify.toml` |
| Django API | Render(싱가포르) | `render.yaml`, `backend/requirements-prod.txt` |
| PostgreSQL | Neon(싱가포르) | 없음. 연결 주소만 Render에 입력 |

- Netlify에는 화면만 올립니다. Django를 계속 실행하는 서버가 아니기 때문입니다.
- DB를 Render가 아니라 Neon에 두는 이유: Render 무료 PostgreSQL은 만든 지 30일 뒤 만료됩니다.
- SQLite 파일은 배포에 쓸 수 없습니다. Render 무료 서버는 다시 시작할 때마다 파일이 사라집니다.
- 화면은 API를 직접 호출합니다. Netlify를 거치면 26초에 끊기는데 분석은 최대 75초쯤 걸립니다.

## 직접 해야 할 일

가입, 결제, 비밀값 입력은 팀원이 직접 합니다.

1. **저장소 복사본 만들기.** Netlify는 학교 GitLab 같은 자체 호스팅 GitLab 연결을 Enterprise에서만 지원하고, Render 문서에는 지원 여부가 없습니다. GitHub나 gitlab.com에 저장소를 만들어 올립니다(지금은 공개 GitHub 저장소를 씁니다). 외부에 올려도 되는지 먼저 학교 규정을 확인하세요.
2. **Neon.** 프로젝트를 만들 때 지역을 Singapore로 고릅니다(나중에 바꿀 수 없음). 연결 주소(`postgresql://...`)를 복사합니다.
3. **Render.** New → Blueprint에서 저장소를 고르면 `render.yaml`을 읽습니다. 물어보는 값을 입력합니다.
   - `DATABASE_URL`: 2번의 주소
   - `CORS_ALLOWED_ORIGINS`: 화면 주소. 아직 모르면 `https://example.com`을 넣고 5번에서 바꿉니다.
   - GMS 키는 넣지 않습니다. `AI_EXPLANATION_ENABLED=True`라서 본인 AI 키(GMS, OpenAI, Claude, Gemini)를 등록한 사람만 AI를 씁니다.
   - 빌드가 테이블을 만들고 카탈로그와 커뮤니티 시연 글을 넣습니다. 시연 글의 글쓴이 계정은 비밀번호가 없어 로그인할 수 없고, 다시 배포해도 글이 늘거나 가입자의 자료가 지워지지 않습니다. `https://<API 주소>/api/health/`에 `ok`가 나오면 끝입니다.
4. **Netlify.** 같은 저장소를 연결하고 환경 변수 `VITE_API_BASE_URL`에 `https://<API 주소>/api`를 넣어 배포합니다. 빠뜨리면 빌드가 멈춥니다.
5. **주소 연결.** Render의 `CORS_ALLOWED_ORIGINS`를 Netlify 주소로 바꿉니다. `https://`를 포함하고 끝에 `/`는 붙이지 않습니다.
6. **확인.** 가입 → 프로젝트 → 파일 업로드 → 분석을 한 번 실행하고, 프로젝트 화면에서 새로고침해 봅니다.

관리자 계정이 필요하면 내 PC에서 배포 DB에 연결해 만듭니다. 무료 Render에는 셸이 없습니다.

```powershell
pip install -r backend/requirements-prod.txt
$env:DATABASE_URL = "Neon 연결 주소"
cd backend
python manage.py createsuperuser
Remove-Item Env:DATABASE_URL
```

마지막 줄을 빼먹으면 그 터미널에서 실행하는 로컬 서버도 배포 DB를 씁니다.

## 무료 플랜의 한계

| 서비스 | 제한 | 영향 |
|---|---|---|
| Render 무료 | 0.1 CPU, 512MB, 월 750시간 | 느리지만 동작함. 아래 측정 참고 |
| Render 무료 | 15분 동안 요청이 없으면 쉼. 깨어나는 데 약 1분 | 첫 화면이 늦음. 시연 1~2분 전에 `/api/health/`를 열어 둠 |
| Neon 무료 | 1GB, 월 100 CU시간, 전송 5GB | 카탈로그가 차지하는 용량은 약 70MB |
| Netlify 무료 | 월 300 크레딧. 운영 배포 1회 15, 전송 1GB 20 | 다른 사용이 없어도 한 달에 운영 배포 20번. 다 쓰면 사이트가 멈춤 |

분석이 제한에 걸리는지 리눅스(WSL)에서 Render와 같은 명령으로 실행하고 CPU와 메모리를 제한해 쟀습니다. 패키지 10개, 플랫폼 3개, 같은 PC의 PostgreSQL 기준입니다.

| CPU 제한 | 첫 분석 | 다시 분석 | 회원가입 | 최대 메모리 |
|---|---|---|---|---|
| 0.1 | 25.9초 | 19.4초 | 2.5초 | 233MB |
| 0.5 | 8.8초 | 4.6초 | 0.5초 | 238MB |

- 각각 한 번씩 잰 값입니다. 실제 서버는 CPU 성능과 DB까지의 거리가 달라 더 느릴 수 있습니다.
- 패키지가 많으면 조회 30초, 조합 계산 45초 제한에 걸려 일부가 "미확인"으로 나올 수 있습니다.
- `uv`는 pip로 함께 설치되므로 따로 준비할 것이 없습니다.
- 어느 서비스에도 결제 수단을 등록하지 않습니다. 등록하지 않으면 무료 한도를 넘어도 청구되지 않고 그달 말까지 멈춥니다.

## 요청 횟수 제한

`DJANGO_DEBUG=False`일 때만 셉니다(`backend/config/throttles.py`). 넘으면 429 `RATE_LIMITED`로 답합니다. Render에서는 Cloudflare가 알려 주는 접속 주소(`CF-Connecting-IP`)로 셉니다.

| 요청 | 제한 |
|---|---|
| 회원가입 | 접속 주소마다 1시간 10번, 전체 하루 200번 |
| 로그인 | 1분 20번. 비밀번호를 10번 틀리면 5분 멈춤 |
| 분석, 버전 추천, 패키지 추가 요청 | 1분 10번, 하루 100번 |
| 파일 올리기 | 1분 20번, 하루 100번 |
| 커뮤니티 글쓰기, 프로젝트 만들기 | 1분 10번, 하루 200번 |
| 그 밖의 모든 요청 | 1분 180번 |

## 환경 변수

로컬은 지금까지와 같습니다. `DATABASE_URL`이 없으면 SQLite, `DJANGO_DEBUG`가 없거나 `True`면 개발 설정입니다.

| 변수 | 배포 값 |
|---|---|
| `DJANGO_DEBUG` | `False`. HTTPS 이동, 보안 쿠키, 정적 파일 제공, 오류 로그가 함께 켜짐 |
| `DJANGO_SECRET_KEY` | Render가 자동으로 만듦. 없거나 예시 값(`change-me`)이면 서버가 시작하지 않음 |
| `DATABASE_URL` | PostgreSQL 연결 주소 |
| `DJANGO_ALLOWED_HOSTS` | Render 주소는 자동으로 추가됨. 다른 도메인을 쓸 때만 입력 |
| `CORS_ALLOWED_ORIGINS` | 화면 주소 |
| `DJANGO_BEHIND_PROXY` | 기본값 `True`. 호스팅의 프록시가 알려 주는 HTTPS 표시를 믿음. 틀리면 본인 AI 키를 `AI_KEY_HTTPS`로 거절함 |
| `AI_EXPLANATION_ENABLED` | `True`. GMS 키를 넣지 않아 본인 AI 키를 등록한 사람만 씀 |
| `VITE_API_BASE_URL` | Netlify에 입력하는 API 주소. 브라우저에 공개됨 |

나머지는 `.env.example`에 있습니다. 비밀값은 저장소가 아니라 각 서비스의 환경 변수 화면에만 넣습니다.

## `check --deploy` 결과

2026-12-23에 배포 설정으로 실행했습니다. 오류는 없고 경고 2개가 남습니다. 둘 다 일부러 켜지 않았습니다.

| 경고 | 켜지 않은 이유 |
|---|---|
| W005 `SECURE_HSTS_INCLUDE_SUBDOMAINS` | 하위 주소까지 모두 HTTPS로 강제하는 설정. 우리 도메인을 따로 살 때 결정 |
| W021 `SECURE_HSTS_PRELOAD` | 브라우저의 HTTPS 전용 목록에 등록할 때만 필요하고 되돌리기 어려움 |

## 데이터

- `python manage.py load_catalog`는 비어 있는 DB에만 카탈로그를 넣고, 이미 있으면 건너뜁니다. 결과는 `loaddata catalog`와 같습니다. `loaddata`는 약 17만 행을 하나씩 보내므로 원격 DB에서는 매우 오래 걸립니다.
- 로컬 SQLite의 계정과 프로젝트는 옮기지 않습니다. 배포한 곳에서 새로 가입합니다.
- Neon 무료는 최근 6시간까지만 되돌릴 수 있습니다. 중요한 데이터는 따로 백업하세요.

## 취약점 자료 하루 한 번 새로 받기

```powershell
python manage.py refresh_security_data
```

- 프로젝트에서 쓰는 패키지를 먼저, 이어서 목록의 패키지를 OSV에서 다시 조회하고 확인 시각을 남깁니다. 패키지의 최신 버전(PyPI)은 바꾸지 않습니다.
- 일부가 실패해도 이어서 하고 마지막에 실패한 패키지를 보여 줍니다. 실패한 패키지는 이전 자료와 이전 확인 시각이 그대로 남습니다. 모두 실패하면 오류로 끝납니다.
- `--package requests`처럼 고른 패키지만 조회할 수 있습니다.

매일 새벽 4시(한국 시각)에 실행하는 방법은 두 가지입니다. 아직 예약하지는 않았습니다.

| 방법 | 설정 | 비용과 주의 |
|---|---|---|
| Render Cron Job | New → Cron Job. 저장소와 빌드 명령은 API와 같게, 명령은 `cd backend && python manage.py refresh_security_data`, 일정은 `0 19 * * *`(UTC). API와 같은 `DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False` 입력 | 서비스마다 월 최소 1달러 |
| 내 PC의 작업 스케줄러 | "직접 해야 할 일"처럼 `DATABASE_URL`을 넣고 명령을 실행하는 스크립트를 매일 실행 | 무료. PC가 켜져 있어야 하고, 연결 주소가 든 스크립트는 저장소에 올리지 않음 |

## 확인한 것과 하지 않은 것

- 확인: PostgreSQL 16에서 백엔드 테스트 통과, 빈 DB 적재와 정합성 검사, 리눅스에서 `gunicorn`으로 가입부터 분석까지 실행, HTTPS 이동, 허용하지 않은 주소 거부, 관리자 화면 CSS.
- 확인: 배포와 가입, 로그인, 글, 댓글, 좋아요 저장, 요청 횟수 제한.
- 하지 않음: 여러 명이 동시에 쓰는 부하.

## 출처

[Render 무료](https://render.com/docs/free) · [Render Cron Job](https://render.com/docs/cronjobs) · [Render Blueprint](https://render.com/docs/blueprint-spec) · [Neon 플랜](https://neon.com/docs/introduction/plans) · [Neon 지역](https://neon.com/docs/introduction/regions) · [Netlify 크레딧](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/credit-based-pricing-plans/) · [Netlify 프록시](https://docs.netlify.com/manage/routing/redirects/rewrites-proxies/) · [Netlify 자체 호스팅 Git](https://docs.netlify.com/build/git-workflows/self-hosted-git/)
