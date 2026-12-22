# DepVerdict 팀 작업 기준

> 2026-12-22 확정. 하연주와 김승현의 AI 에이전트가 작업 전에 읽는 기준 문서입니다.
> 두 사람이 대면으로 이야기해 이 방향으로 진행하기로 했습니다. 저장소의 기존 문서나 Google Drive 문서와 다르면 이 문서를 따릅니다.

## 1. 서비스 방향

> AI가 추천한 패키지를 설치하기 전에, 우리 팀 환경에서 함께 설치되고 알려진 취약점이 남지 않는 조합인지 판정하고 팀의 기준으로 남기는 서비스

핵심 타겟은 AI 도구로 함께 개발하는 2~6인 입문자 팀입니다.

## 2. 결정 사항

| 번호 | 결정 | 이유 |
|---|---|---|
| D1 | 취약점 조회에서 끝내지 않고, 팀 환경에서 함께 설치되는 버전 조합까지 찾는다 | 조회와 설명만으로는 기존 도구와 거의 같음 |
| D2 | AI가 추천한 패키지는 추가 요청 → 판정 → 팀원 승인으로 남긴다 | 누가 왜 추가했는지 남고, 팀이 같은 기준을 씀 |
| D3 | 프로젝트 접근 권한을 소유자에서 팀원까지 넓힌다. 그 외 사용자는 404 | 승인에 팀원이 필요함. 현재 `IsProjectOwner`는 403이라 김승현이 수정 |
| D4 | 데이터 출처는 PyPI + OSV만 쓰고 NVD는 제외한다 | 기존 데이터 문서와 같음 |
| D5 | AI 설명(GMS)은 김승현이 맡는다 | 조회, 분석, 조합 계산, 추천이 하연주에게 몰려 있음 |
| D6 | 5절의 모델, 함수, JSON, URL을 계약으로 쓴다. 변경은 필드 추가만 허용 | 서로 기다리지 않고 개발하기 위해 |
| D7 | 조합 계산에 `uv`를 쓴다 | 각자의 Windows PC에서 실행되는지 먼저 확인 |
| D8 | DRF를 `>=3.18.2,<4`로 올린다. 김승현이 시연용 화면을 저장한 뒤 수정 | 상한 `<3.17` 때문에 알려진 취약점 5건이 있는 3.16.1에 묶임 |

## 3. 담당

AI 설명만 김승현으로 옮기고, 나머지 분담은 기존과 같습니다.

| | 하연주 | 김승현 |
|---|---|---|
| Backend | `packages`, `vulnerabilities`, `analysis`, `recommendations` | `accounts`, `projects`, `community`, `config`, AI 설명 |
| Frontend | 패키지 목록·상세, 분석 결과, 두 가지 안 비교 | 로그인, 대시보드, 프로젝트, 팀원, 추가 요청·승인, 커뮤니티 |

### 작업 순서

각자 위에서부터 진행합니다. 상대 코드가 아직 없으면 5절의 예시 JSON으로 먼저 개발합니다.

**하연주**
1. `requirements.txt` 파싱, PyPI·OSV 실시간 조회와 조회 실패 처리
2. `run_analysis()`와 `evaluate_request()`를 고정 예시 값으로 먼저 병합
3. 버전 조합 계산(`analysis/resolver.py`)과 두 가지 안, 분석 API와 화면
4. 대체 패키지 추천, 패키지 목록·상세 화면
5. 비교 수치, 제출용 fixture, 테스트

`analysis` 모델은 `projects.Project`와 `projects.DependencyFile`을 FK로 참조합니다. 이 모델이 `develop`에 올라오기 전에는 모델이 필요 없는 1번부터 진행합니다.

**김승현**
1. `Project`·`ProjectMember`·`DependencyFile` 모델을 가장 먼저 병합
2. 회원가입·로그인·로그아웃·내 정보 API, 프로젝트 API와 파일 업로드
3. 프로젝트 화면, 추가 요청·승인, 내보내기
4. 커뮤니티, AI 설명
5. UI, README, PPT

### 일정

| 시점 | 하연주 | 김승현 | 통합 기준 |
|---|---|---|---|
| 22일 오후 | 파싱, 실시간 조회 | 프로젝트 모델, 인증·프로젝트 API | 로그인 후 파일 업로드 |
| 22일 밤 | 조합 계산, 분석 API와 화면 | 프로젝트 화면, 추가 요청·승인 | 업로드부터 분석 결과까지 연결 |
| 23일 오전 | 추천, 패키지 화면 | 커뮤니티, AI 설명 | 23일 정오에 전체 흐름 1회 완주, 기능 추가 종료 |
| 23일 오후 | 비교 수치, fixture, 테스트 | UI, README, PPT | 새 DB에서 처음부터 재현 |

## 4. 작업 규칙

1. 자기 담당 폴더만 수정합니다. 상대 폴더의 변경은 요청합니다.
2. 공통 파일은 김승현만 수정합니다: `config/settings.py`, `config/urls.py`, `accounts/permissions.py`, `backend/requirements.txt`, `frontend/package.json`, `router/index.js`, `AppLayout.vue`, `api/client.js`, `AGENTS.md`, `README.md`. AI 설명용 `recommendations/ai_urls.py`와 관련 새 파일도 김승현이 수정합니다.
3. 하연주는 `router/analysisRoutes.js`, `views/packages/`, `views/analysis/`, `docs/design/`의 ERD를 자유롭게 수정합니다.
4. 최신 `develop`에서 브랜치를 만들고, 기능 하나가 끝날 때마다 MR을 올립니다.
5. 마이그레이션은 자기 앱만 만듭니다. 상대 앱의 마이그레이션이 생기면 커밋하지 않고 알립니다.
6. `git add .` 대신 파일을 지정합니다. 명세서 PDF, `depverdict-data.zip`, `data/processed/`, `.env`는 커밋하지 않습니다.
7. 상대에게 꼭 알릴 것은 계약 변경, 공통 파일 변경 요청, `develop` 병합 완료입니다.

**완료 기준:** 정상·오류·권한 테스트가 각각 1개 이상 있고, 응답이 5절과 같으며, 화면에 로딩·빈·오류 상태가 있고, `manage.py test`와 `npm run build`가 통과합니다.

## 5. API와 데이터 계약

### 모델

| 모델 | 담당 | 필드 |
|---|---|---|
| `Project` | 김승현 | `owner`, `name`, `description`, `python_version`(예: `3.11.9`), `platforms`(JSON, 예: `["windows","macos"]`), `created_at` |
| `ProjectMember` | 김승현 | `project`, `user`, `role`(`owner`/`member`), UNIQUE(`project`, `user`) |
| `DependencyFile` | 김승현 | `project`, `raw_content`, `content_sha256`(UNIQUE 없음), `source`(`upload`/`request`), `created_at`. 수정하지 않고 새로 추가 |
| `PackageRequest` | 김승현 | `project`, `requester`, `raw_text`, `requirement`, `purpose`, `verdict`, `verdict_detail`(JSON), `status`(`pending`/`approved`/`rejected`), `decided_by`, `decision_note`, `created_at`, `decided_at` |
| `AnalysisRun` | 하연주 | 기존 ERD에 `environment`(JSON), `plans`(JSON) 추가 |
| `Post` | 김승현 | 기존 ERD에 `package_version`, `python_version`, `platform`, `outcome`(`installed`/`failed`/`workaround`) 추가. 모두 빈 값 허용 |

`AnalysisItem`과 `Finding`은 하연주의 ERD v2를 그대로 씁니다.

### 두 사람의 코드가 만나는 함수

```python
# 김승현: accounts/permissions.py
def get_project_or_404(user, project_id): ...
    # 소유자나 팀원이 아니면 404

# 하연주: analysis/services.py
def run_analysis(project, dependency_file): ...
    # AnalysisRun 반환
def evaluate_request(project, dependency_file, requirement): ...
    # 아래 판정 JSON(dict) 반환
```

하연주는 고정된 예시 값을 반환하는 버전부터 병합합니다. 김승현은 그 함수로 화면과 승인 흐름을 만들고, 나중에 내부 구현만 바뀝니다.

### 판정 JSON

```json
{
  "schema_version": 1,
  "requirement": "python-jose",
  "verdict": "review",
  "reasons": [
    {"code": "VULNERABLE", "package": "ecdsa", "message": "수정 버전이 없는 취약점이 있습니다.", "evidence_ids": ["<OSV ID>"]}
  ],
  "environments": [
    {"python_version": "3.11.9", "platform": "windows", "status": "resolved"}
  ],
  "alternatives": [{"package": "pyjwt", "score": 0.44}],
  "checked_at": "2026-12-22T15:00:00+09:00"
}
```

- `verdict`: `block`, `review`, `unknown`, `pass`. 여러 개면 이 순서로 가장 엄격한 값
- `environments[].status`: `resolved`, `conflict`, `unknown`

| `code` | 조건 | 결과 |
|---|---|---|
| `NOT_FOUND` | PyPI에 패키지나 버전이 없음 | `block` |
| `MALICIOUS` | 철회되지 않은 `MAL-` 권고에 해당 | `block` |
| `CONFLICT` | 하나 이상의 팀 환경에서 조합이 성립하지 않음 | `review` |
| `VULNERABLE` | 추가 후 조합에 알려진 취약점이 남음 | `review` |
| `TOO_NEW` | 배포 후 7일 미만 | `review` |
| `SIMILAR_NAME` | 인기 패키지와 한 글자 차이이고 상위 15,000위 밖 | `review` |
| `NO_WHEEL` | wheel이 없어 계산할 수 없음 | `unknown` |
| `LOOKUP_FAILED` | 외부 조회 실패 | `unknown` |

판정은 코드가 하고, AI는 설명만 합니다. AI가 결과를 바꾸지 않습니다.

### 두 가지 안 JSON (`AnalysisRun.plans`)

```json
[
  {
    "strategy": "keep_major",
    "status": "resolved",
    "changes": [{"package": "djangorestframework", "from": "3.16.1", "to": "3.18.3", "direct": true, "major": false}],
    "remaining": [],
    "environments": [{"python_version": "3.11.9", "platform": "windows", "status": "resolved"}]
  },
  {"strategy": "resolve_all", "status": "resolved", "changes": [], "remaining": [], "environments": []}
]
```

### API

| Method | URL | 담당 | 비고 |
|---|---|---|---|
| POST | `/api/accounts/register/`, `login/`, `logout/` | 김승현 | 201, 200, 204 |
| GET | `/api/accounts/me/` | 김승현 | |
| GET, POST | `/api/projects/` | 김승현 | 내가 속한 프로젝트 |
| GET, PATCH, DELETE | `/api/projects/{id}/` | 김승현 | 삭제는 소유자만 |
| GET, POST | `/api/projects/{id}/members/` | 김승현 | 사용자명으로 추가 |
| POST | `/api/projects/{id}/dependency-files/` | 김승현 | 201, 파일 오류는 400 |
| GET, POST | `/api/projects/{id}/package-requests/` | 김승현 | 생성할 때 `evaluate_request()` 호출 |
| PATCH | `/api/projects/{id}/package-requests/{rid}/` | 김승현 | 승인·거절, 이미 처리됐으면 409 |
| GET | `/api/projects/{id}/baseline/?type=constraints` | 김승현 | `type`은 `constraints`, `agents`. DRF 예약어인 `format`은 쓰지 않음 |
| GET, POST | `/api/projects/{id}/analyses/` | 하연주 | 동기 실행, 201 |
| GET | `/api/analyses/{id}/` | 하연주 | 항목, 취약점, `plans` 포함 |
| GET | `/api/packages/?q=&page=`, `/api/packages/{name}/` | 하연주 | 로그인 없이 조회 |
| GET | `/api/packages/{name}/alternatives/?project={id}` | 하연주 | 추천 |
| GET, POST | `/api/community/posts/` | 김승현 | `?package=` 필터 |
| GET, PATCH, DELETE | `/api/community/posts/{id}/` | 김승현 | 수정·삭제는 작성자만 |
| POST | `/api/community/posts/{id}/comments/` | 김승현 | |
| PUT, DELETE | `/api/community/posts/{id}/like/` | 김승현 | 반복 호출해도 결과가 같음 |
| POST | `/api/ai/explanations/` | 김승현 | 실패하면 503, 판정 화면은 정상 표시 |

승인 규칙: 팀원이 2명 이상이면 요청자 본인은 승인할 수 없고, 혼자면 본인이 승인합니다. `block`은 승인할 수 없습니다.

## 6. 조합 계산의 보안 규칙

- 서버에서 사용자 패키지를 설치하거나 실행하지 않습니다. 가상 환경은 보안 경계가 아닙니다.
- 업로드 원문을 `uv`에 넘기지 않습니다. `packaging.Requirement`로 해석한 이름, extras, 버전 조건, marker만 다시 씁니다.
- `-`로 시작하는 줄, URL, 로컬 경로는 거부합니다. 파일은 100KB, 100줄로 제한합니다.
- `--only-binary :all: --no-config`를 항상 쓰고, 셸 없이 임시 폴더에서 20초 제한과 최소 환경 변수로 실행합니다.
- Python 버전은 `3.11`이 아니라 `3.11.9`처럼 넘깁니다.
- 설치 조건이 성립한다는 뜻일 뿐입니다. "안전합니다"나 "호환성을 보장합니다"라고 표시하지 않습니다.
