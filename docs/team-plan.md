# 깔래말래 팀 작업 기준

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

**2026-12-23부터:** 하연주는 backend 전체, 문서, 시연 영상을 맡고 김승현은 frontend와 발표 자료를 맡습니다. `.gitignore` 만들기 화면은 하연주가 만들었습니다.
아래 표와 작업 순서, 일정, 4절 1~3번과 5번, 5절의 담당 열은 2026-12-22에 정한 처음 분담입니다. 지금 담당과 다르면 위의 내용을 따릅니다.

처음 분담에서는 AI 설명만 김승현으로 옮기고, 나머지는 그 전과 같게 두었습니다.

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
| `Project` | 김승현 | `owner`, `name`, `description`, `python_version`(예: `3.11.9`), `platforms`(JSON, 예: `["windows","macos"]`), `kind`(`new`/`existing`, 기본값 `existing`), `created_at` |
| `ProjectMember` | 김승현 | `project`, `user`, `role`(`owner`/`member`), UNIQUE(`project`, `user`) |
| `DependencyFile` | 김승현 | `project`, `name`(올린 파일 이름), `removed_at`(함께 쓰는 파일에서 뺀 시각), `raw_content`, `content_sha256`(UNIQUE 없음), `source`(`upload`/`request`), `format`, `python_version`, `unread`(JSON), `created_at`. 수정하지 않고 새로 추가 |
| `PackageRequest` | 김승현 | `project`, `requester`, `raw_text`, `requirement`, `purpose`, `verdict`, `verdict_detail`(JSON), `status`(`pending`/`approved`/`rejected`/`cancelled`), `decided_by`, `decision_note`, `created_at`, `decided_at` |
| `AnalysisRun` | 하연주 | 기존 ERD에 `environment`(JSON), `plans`(JSON), `unpinned`(JSON), `files`(JSON), `conflicts`(JSON), `transitive`(JSON) 추가 |
| `Post` | 김승현 | 기존 ERD에 `package_version`, `python_version`, `platform`(여러 개면 쉼표로 이음. API는 목록 `platforms`), `outcome`(`question`/`info`/`conflict`/`security`) 추가. 모두 빈 값 허용. 목록은 `?outcome=`(`none`은 말머리 없음)으로 거름. `GET /api/community/vulnerabilities/?package=&q=`(로그인)는 글에 붙일 취약점 최대 20개 `[{id, summary, aliases}]` |

| `Comment` | 김승현 | `post`, `author`, `parent`(답글이 달린 댓글, 한 단계만), `body`(2000자), `created_at`, `edited_at`, `deleted_at`(답글이 있어 자리만 남긴 댓글) |
| `PostLike` | 김승현 | `post`, `user`, UNIQUE(`post`, `user`) |
| `PostView` | 하연주 | `post`, `viewer_key`(해시), `created_at`, UNIQUE(`post`, `viewer_key`) |
| `AIExplanation` | 김승현 | `explanations` 앱. `user`, `evidence_key`, `prompt_version`, `status`(`pending`/`succeeded`/`failed`), `error_code`, `content`(JSON), `created_at`. 분석 결과와 추가 요청을 모두 설명하므로 ERD와 달리 `finding` FK가 없음 |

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
  "resolved_version": "3.5.0",
  "verdict": "review",
  "reasons": [
    {"code": "VULNERABLE", "package": "ecdsa", "message": "수정 버전이 없는 취약점이 있습니다.", "evidence_ids": ["<OSV ID>"]}
  ],
  "existing_reasons": [
    {"code": "VULNERABLE", "package": "requests", "message": "요청 전부터 있던 알려진 취약점입니다.", "evidence_ids": ["<OSV ID>"]}
  ],
  "environments": [
    {"python_version": "3.11.9", "platform": "windows", "status": "resolved"}
  ],
  "alternatives": [{"package": "pyjwt", "score": 0.44}],
  "checked_at": "2026-12-22T15:00:00+09:00"
}
```

- `verdict`: `block`, `review`, `unknown`, `pass`. 여러 개면 이 순서로 가장 엄격한 값
- `resolved_version`: 모든 팀 환경의 조합에 똑같이 들어간 요청 패키지의 버전. 하나로 확인하지 못했으면 빈 문자열. 이 필드가 생기기 전에 저장된 판정에는 없음
- `existing_reasons`: 요청 전 조합의 같은 패키지에 이미 있던 취약점. `verdict`에 반영하지 않음. 이 필드가 생기기 전에 저장된 판정에는 없음
- `environments[].status`: `resolved`, `conflict`, `unknown`

| `code` | 조건 | 결과 |
|---|---|---|
| `NOT_FOUND` | PyPI에 패키지나 버전이 없음 | `block` |
| `MALICIOUS` | 철회되지 않은 `MAL-` 권고에 해당 | `block` |
| `CONFLICT` | 하나 이상의 팀 환경에서 조합이 성립하지 않음 | `review` |
| `VULNERABLE` | 이 요청으로 조합에 알려진 취약점이 생김. 요청한 패키지 자체의 취약점은 항상 포함 | `review` |
| `TOO_NEW` | 배포 후 7일 미만 | `review` |
| `SIMILAR_NAME` | 인기 패키지와 한 글자 차이이거나 이웃한 두 글자의 순서가 바뀌었고 상위 15,000위 밖 | `review` |
| `NO_WHEEL` | wheel이 없어 계산할 수 없음 | `unknown` |
| `LOOKUP_FAILED` | 외부 조회 실패 | `unknown` |

판정은 코드가 하고, AI는 설명만 합니다. AI가 결과를 바꾸지 않습니다.

### 다른 설치 파일 읽기 (`projects/importers`)

`dependency-files/`에 올린 파일의 이름으로 형식을 정하고, requirements.txt가 아니면 requirements 줄로 바꿔 저장합니다. 그 뒤의 분석, 추가 요청, 고정 버전 추천, 내보내기는 requirements.txt와 같습니다. 파일은 읽기만 하며 적힌 명령을 실행하거나 다른 파일과 주소를 열지 않습니다.

| 파일 | 읽는 것 |
|---|---|
| `pyproject.toml` | `[project].dependencies`, `[tool.poetry.dependencies]` |
| `uv.lock` | 기본 의존성에서 이어지는 패키지의 버전과 설치 조건 |
| `poetry.lock` | 기본 묶음(main)의 패키지 버전과 설치 조건. 예전 형식도 읽음 |
| `Pipfile.lock` | 기본 묶음(default)의 패키지 버전과 설치 조건 |
| `pylock.toml`, `pylock.이름.toml` | 묶음을 고르지 않고 설치할 때의 패키지 버전과 설치 조건 |
| `pdm.lock` | 기본 묶음(default)의 패키지 버전과 설치 조건 |
| `environment.yml` 등 `.yml`, `.yaml` | conda 환경의 pip 항목만. conda 패키지는 `unread`에 남김 |
| `Dockerfile`, `Dockerfile.이름`, `이름.Dockerfile` | `FROM python`의 버전과 `RUN pip install`의 패키지 |

응답의 의존성 파일에 `format`(바꾸기 전 형식, requirements.txt이면 빈 문자열), `python_version`(Dockerfile에 적힌 Python 버전, 없으면 빈 문자열), `unread[]`, `requirements_txt`(저장한 내용)가 있습니다. 분석은 `python_version`이 아니라 프로젝트의 Python 버전으로 합니다.

```json
{"line_number": 4, "text": "tool @ https://example.com/tool.whl", "reason": "인터넷 주소나 내 컴퓨터의 폴더에서 설치하는 패키지라 PyPI 기록으로 확인할 수 없습니다.", "is_package": true}
```

- `line_number`는 찾지 못하면 `null`입니다.
- `is_package`가 `true`이면 실제로 설치되는 패키지를 확인하지 못한 것이라 분석은 `partial`, 두 가지 안은 `unknown`입니다. `false`는 개발용 묶음처럼 기본 설치에 들어가지 않는 항목입니다.
- `-r requirements.txt`가 가리키는 파일을 같은 프로젝트에 올렸으면 그 줄은 `unread[]`와 `unread_lines[]`에 넣지 않습니다.
- 크기는 원래 파일이 100KB(lock 파일은 2MB) 이하, 줄 수는 바꾼 내용이 100줄 이하여야 합니다. 읽을 수 없으면 400입니다.
- 분석 상세의 `source_file`(`{format, unread[]}`)에 같은 내용이 있습니다. 파일을 지웠으면 `null`입니다.

### 여러 파일 함께 분석

프로젝트의 의존성 파일은 이름마다 최신 것 하나씩 모두 함께 분석합니다(이름의 대소문자는 구분하지 않음). 추가 요청 판정, 버전 추천, 내보내기도 같은 파일을 씁니다. 이름을 기록하기 전에 올린 파일은 마지막 하나만 씁니다. 함께 올린 파일을 가리키는 `-r requirements.txt`는 읽지 못한 항목으로 보지 않습니다.

- 프로젝트 상세의 `dependency_files[]`: 지금 함께 분석하는 파일. 첫 항목은 `latest_dependency_file`과 같습니다. 파일마다 `name`이 있습니다.
- 분석 상세의 `files[]`: `{dependency_file, name, format}`. `items[].source`: `{dependency_file, name, line_number}`이고 `line_number`는 그 파일에서의 줄 번호입니다. `items[].line_number`는 모든 파일을 이어서 센 번호라 분석 안에서 겹치지 않습니다.
- 분석 상세의 `conflicts[]`: 파일끼리 버전이 다르거나(`different_versions`) 적힌 버전으로 같이 설치할 수 없는(`not_installable`) 패키지. 없으면 빈 목록입니다. `fixed_by`는 적용하면 모든 환경에서 같이 설치되는 안입니다.

```json
{"type": "different_versions", "packages": ["gunicorn"], "message": "gunicorn의 버전이 서로 다릅니다. Dockerfile의 gunicorn==20.1.0, requirements.txt의 gunicorn==22.0.0", "entries": [{"package": "gunicorn", "dependency_file": 38, "file": "Dockerfile", "line_number": 2, "specifier": "==20.1.0", "version": "20.1.0"}], "environments": [{"python_version": "3.11.9", "platform": "windows"}], "fixed_by": ["resolve_all"]}
```

### 안을 적용한 requirements.txt (분석 상세 응답의 `plan_files`)

```json
[{"strategy": "resolve_all", "requirements_txt": "django==5.2.20\n", "skipped": [], "files": [{"dependency_file": 7, "name": "requirements.txt", "requirements_txt": "django==5.2.20\n"}]}]
```

모든 팀 환경에서 조합을 찾은 안만 담습니다. 파일에 적은 패키지만 고치고 딸려 오는 패키지는 더하지 않습니다. `skipped`는 환경마다 버전이 달라 고치지 않은 패키지입니다. `files`는 파일마다 고친 내용이고, 파일이 여럿이면 `requirements_txt`는 모두 합친 내용입니다. 저장된 파일은 바꾸지 않습니다.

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

`changes`는 보통 패키지마다 한 항목입니다. 환경마다 결과가 다르면 버전별로 항목을 나누고, 그때만 `environments`(`[{"python_version": "3.11.9", "platform": "windows"}]`)에 그 버전을 설치하는 환경을 적습니다. 적히지 않은 환경에서는 버전이 바뀌지 않거나 다른 항목의 버전을 씁니다.

`remaining`은 그 안을 적용한 조합에 남는 취약점입니다. 없으면 빈 목록이고, 간접 의존성도 포함합니다.

```json
{"package": "idna", "version": "2.7", "judgement": "affected", "evidence_ids": ["GHSA-65pc-fj4g-8rjx"]}
```

- `package`: 정규화한 이름. `version`: 그 안에서 설치되는 버전
- `judgement`: `affected`(영향 있음) 또는 `unknown`(판정 불가). 둘 다 있으면 항목을 나눕니다. 환경마다 버전이 다르면 버전별로도 나눕니다.
- `evidence_ids`: OSV ID 목록. 같은 취약점이 GHSA와 PYSEC에 따로 있으면 둘 다 들어가므로 취약점 개수와 다를 수 있습니다.
- 조합을 찾지 못한 환경의 취약점은 들어가지 않습니다. 빈 목록이어도 `status`가 `resolved`가 아니면 취약점이 없다는 뜻이 아닙니다.

### 버전을 고정하지 않은 줄 (`AnalysisRun.unpinned`)

`==`로 고정하지 않은 줄을, 조합 계산에서 지금 설치되는 버전으로 확인한 결과입니다. 항목(`items`)의 상태는 그대로 `조회하지 않음`입니다.

```json
[{"line_number": 2, "package": "requests", "specifier": ">=2.31", "version": "2.33.0", "security_status": "no_known_vulnerabilities", "evidence_ids": []}]
```

- `security_status`: `affected`, `unknown`, `no_known_vulnerabilities`
- 분석 상세의 `items[].stored_checked_at`: OSV에 연결하지 못해 저장된 자료로 판정했으면 그 자료를 확인한 시각, 아니면 `null`. 값이 있으면 `query_status`는 `success`가 아니고 `no_known_vulnerabilities`도 되지 않습니다.
- `version`: 정하지 못했으면 빈 문자열(`unknown`). 팀 환경마다 다르면 버전별로 하나씩 담습니다.
- `complete`: 빠짐없이 확인했는지. `aliases`: `evidence_ids`의 별칭.
- 이 필드가 생기기 전의 분석은 빈 목록입니다.
- 분석 목록과 상세의 `summary.unpinned`는 고정하지 않은 줄의 결과별 개수 `{affected, unknown, no_known_vulnerabilities}`입니다. 이 줄들은 `summary.not_evaluated`에도 들어 있습니다.
- `AnalysisRun.transitive`는 파일에 없지만 같이 설치되는 패키지의 확인 결과입니다(null이면 저장하기 전의 분석). 상세 응답의 `transitive`는 그중 취약점이 있거나 확인하지 못한 것 `{package, version, security_status, evidence_ids, findings[]}`이고, `summary.transitive.affected`는 그런 취약 패키지 수입니다. `summary`의 다른 개수는 파일에 적은 패키지만 셉니다.

### 이전 분석과 비교 (분석 상세 응답의 `comparison`)

이전 분석이 없거나 이번 분석이 실패했으면 `null`입니다. 조회할 때 계산합니다.

```json
{"run_id": 3, "created_at": "2026-12-23T09:00:00+09:00", "new": [], "resolved": [{"package": "requests", "previous_version": "2.32.3", "version": "2.33.0", "osv_ids": ["<OSV ID>"], "severity": "MODERATE", "removed": false}], "remaining": [], "unconfirmed": []}
```

- 같은 취약점이 여러 ID로 등록돼 있으면 한 항목입니다.
- 한쪽에서 확인하지 못한 것은 `unconfirmed`입니다. `removed`는 파일에서 뺀 패키지입니다(간접 의존성으로는 남아 있을 수 있음).

### 추천하는 안 (분석 상세 응답의 `recommendation`)

두 가지 안 중 하나를 규칙으로 고른 것입니다. AI를 쓰지 않습니다. 조합을 확인한 안이 없거나 바꿀 버전이 없으면 `null`입니다.

```json
{"strategy": "resolve_all", "title": "취약점 최소화", "remaining_vulnerabilities": 1, "unclear_vulnerabilities": 0, "major_changes": 1, "changes": 4, "remaining_records": 1, "unclear_records": 0, "reasons": ["남는 취약점이 1개로, 주 버전 유지 안의 12개보다 적습니다.", "패키지 1개는 주 버전이 바뀌어 코드를 고쳐야 할 수 있습니다."]}
```

`*_vulnerabilities`는 GHSA와 PYSEC에 따로 올라온 같은 취약점을 1개로 센 수이고, 안을 고를 때와 `reasons`에 씁니다. `*_records`는 묶지 않은 OSV 기록 수입니다. 세는 함수는 `backend/vulnerabilities/grouping.py`의 `count_vulnerabilities()`이며 화면의 `countAdvisories`와 같은 방식입니다.

### API

| Method | URL | 담당 | 비고 |
|---|---|---|---|
| POST | `/api/accounts/register/`, `login/`, `logout/` | 김승현 | 201, 200, 204. 사용자명, 커뮤니티 글과 댓글에 심한 욕설(`config/banned_words.py`)이 있으면 400. 가입할 때 사용자명은 2~30자, 비밀번호는 8자 이상이고 영문·숫자·특수문자 중 2가지 이상. 로그인에는 이 규칙을 적용하지 않아 예전의 짧은 비밀번호도 그대로 로그인됨. 값은 `backend/accounts/signup_rules.json`에서만 바꾸고 화면도 같은 파일을 읽음. 로그인 본문은 `email`, `password`이고 이메일은 대소문자를 구분하지 않음. 화면이 바뀔 때까지 `email` 대신 `username`도 받음. 틀리면 가입 여부와 관계없이 같은 401 `INVALID_CREDENTIALS` |
| GET, PATCH | `/api/accounts/me/` | 김승현 | `{id, username, email}`. PATCH는 `username`, `email` 중 바꿀 것만 보내며 규칙은 가입할 때와 같음 |
| POST | `/api/accounts/me/password/` | 하연주 | 본문 `current_password`, `new_password`, `new_password_confirm`. 새 비밀번호 규칙은 가입할 때와 같음(8자 이상). 응답은 로그인과 같은 `{token, user}`. 예전 토큰은 모두 끊기므로 새 토큰을 저장해야 함. 현재 비밀번호가 틀리면 400(`details.current_password`), 5분에 10번 틀리면 429 |
| GET, POST | `/api/projects/` | 김승현 | 내가 속한 프로젝트. 응답에 내 역할 `role`(`owner`/`member`) 포함. `kind`는 `new`(새 프로젝트)나 `existing`(기존 프로젝트)이고 생략하면 `existing` |
| POST | `/api/projects/pyproject-info/` | 하연주 | `file`에 pyproject.toml을 보내면 `{name, description, python_version, requires_python}`. 프로젝트를 만들기 전에 입력란을 채우는 용도이고 저장하지 않음. 적혀 있지 않은 값은 빈 문자열. `python_version`은 조건에 맞는 가장 낮은 Python의 마지막 버전(`>=3.11`이면 3.11의 마지막 버전). 의존성은 이후 `dependency-files/`에 올림 |
| GET, PATCH, DELETE | `/api/projects/{id}/` | 김승현 | 수정·삭제는 소유자만. 응답에 `role`과 `latest_dependency_file`(`id`, `source`, `content_sha256`, `created_at`, `format`, `python_version`, `unread[]`, `requirements_txt`. 파일이 없으면 `null`) 포함. `analysis_state`는 `{status, run_id, analysed_environment, analysed_at}`(`analysed_at`은 분석을 마친 시각, 없으면 `null`)이고 `status`는 `no_file`, `not_analysed`, `environment_changed`(환경이 바뀐 뒤 다시 분석하지 않음), `up_to_date`. 없는 Python 버전은 400(`projects/python_versions.json`) |
| GET, POST | `/api/projects/{id}/members/` | 김승현 | 추가는 소유자만, 본문 `username`. 이미 있으면 409 `ALREADY_MEMBER`, 소유자를 포함해 6명이 차 있으면 409 `TEAM_FULL` |
| GET | `/api/projects/{id}/member-candidates/?q=` | 김승현 | 소유자만. 팀원으로 추가할 사용자 최대 8명 `[{id, username}]`. `q`는 2자 이상, 사용자명은 일부 일치, 이메일은 전체 일치. 이메일은 응답에 넣지 않음 |
| GET | `/api/projects/starters/` | 김승현 | 용도별 패키지 `purposes[]`(`id`, `label`, `packages[]`). 카탈로그에 있는 패키지만 넣음. AI를 쓰지 않음 |
| POST | `/api/projects/{id}/dependency-files/` | 김승현 | 201, 파일 오류는 400. 올릴 수 있는 파일과 응답은 위의 "다른 설치 파일 읽기" 참고. 패키지로 읽을 수 있는 줄이 하나도 없으면 400이고 저장하지 않음. 일부만 못 읽으면 저장하고 `unread_lines[]`(`line_number`, `text`, `reason`, `is_package`)에 담음. 분석 결과의 버전을 적용한 파일이면 본문에 `source=version`을 함께 보냄(생략하면 `upload`) |
| GET | `/api/projects/{id}/dependency-files/` | 하연주 | 지난 파일 목록(최신순) `[{id, source, format, content_sha256, created_at, is_latest, package_count, latest_analysis, name, is_current}]`. `is_current`는 지금 함께 분석하는 파일인지. `latest_analysis`는 `{id, status, completed_at}`나 `null` |
| GET | `/api/projects/{id}/dependency-files/{fid}/` | 하연주 | 지난 파일 하나. 업로드 응답과 같은 형식(`requirements_txt` 포함) |
| DELETE | `/api/projects/{id}/dependency-files/{fid}/` | 하연주 | 204. 함께 분석하는 파일에서 뺌. 기록은 남고 되돌리기로 다시 쓸 수 있음. 지금 쓰는 파일이 아니면 409 `NOT_CURRENT_FILE` |
| POST | `/api/projects/{id}/dependency-files/{fid}/restore/` | 하연주 | 201. 그 내용을 새 파일(`source`는 `restore`)로 저장. 지난 기록은 그대로. 지금 파일과 내용이 같으면 409 `SAME_AS_LATEST`, 읽을 수 있는 패키지가 없으면 409 `DEPENDENCY_FILE_INVALID` |
| GET, POST | `/api/projects/{id}/package-requests/` | 김승현 | 본문 `raw_text`, `purpose`. 생성할 때 `evaluate_request()` 호출 |
| POST | `/api/projects/{id}/package-requests/{rid}/reevaluate/` | 하연주 | 대기 중인 요청을 지금 파일과 팀 환경으로 다시 판정. 응답은 추가 요청 하나. 이미 처리됐으면 409 `ALREADY_DECIDED`. 추가 요청 응답의 `is_outdated`는 판정한 뒤에 파일이나 환경이 바뀌었는지, `already_in_file`은 지금 파일에 이미 있는 같은 패키지 `{line_number, requirement, is_same}`(없거나 처리한 요청이면 `null`, `is_same`은 요청해도 파일이 바뀌지 않는지) |
| POST | `/api/projects/{id}/package-requests/{rid}/cancel/` | 하연주 | 대기 중인 요청을 취소. 요청한 사람과 프로젝트 소유자만 가능하고 다른 팀원은 403 `CANCEL_NOT_ALLOWED`. 응답은 추가 요청 하나(`status`는 `cancelled`, `decided_by`와 `decided_at`은 취소한 사람과 시각). 이미 처리됐거나 취소됐으면 409 `ALREADY_DECIDED`. 취소한 요청은 목록에 남고 승인, 거절, 다시 판정을 할 수 없음. 같은 패키지를 다시 요청할 수 있음. 추가 요청 응답의 `can_cancel`은 지금 취소할 수 있는지 |
| PATCH | `/api/projects/{id}/package-requests/{rid}/` | 김승현 | 본문 `status`(`approved`/`rejected`), `decision_note`(거절할 때 필수). 이미 처리됐으면 409 |
| GET | `/api/projects/{id}/baseline/?type=constraints` | 김승현 | `type`은 `requirements`(지금 파일을 합친 requirements.txt. 파일을 올리지 않아도 승인된 패키지가 있으면 받을 수 있음), `constraints`, `agents`. 파일이 없으면 404 `NO_DEPENDENCY_FILE`. DRF 예약어인 `format`은 쓰지 않음. 응답의 `is_analysed`는 지금 파일을 분석했는지, `warnings[]`는 `{code, line_number, package, version, message, evidence_ids}`이고 `code`는 `NOT_ANALYSED`, `VULNERABLE`, `NOT_FOUND`(PyPI에 없음), `UNCONFIRMED`, `ENVIRONMENT_CHANGED`. 분석하지 않은 파일이어도 바뀌지 않은 줄은 지난 분석의 `VULNERABLE`, `NOT_FOUND`를 이어서 알림 |
| GET, POST | `/api/projects/{id}/analyses/` | 하연주 | 동기 실행, 201 |
| GET | `/api/analyses/{id}/` | 하연주 | 항목, 취약점, `plans`, `plan_files`, `recommendation`, `unpinned`, `comparison`, `source_file` 포함 |
| POST | `/api/analyses/{id}/apply/` | 하연주 | 본문은 `{"strategy": "resolve_all"}`이나 `{"versions": {"flask": "3.1.3"}}` 중 하나. 그 패키지를 적은 파일을 모두 고쳐 새 파일로 저장하고 201 `{files[]}`. 분석은 따로 실행함. 분석한 뒤 파일이 바뀌었으면 409 `FILES_CHANGED`, 자동으로 고칠 수 없으면 409 `CANNOT_APPLY`, 바뀌는 내용이 없으면 409 `NOTHING_TO_APPLY` |
| GET | `/api/analyses/{id}/report/` | 하연주 | 저장된 분석 결과를 Markdown 첨부 파일로 내려받음. 다시 분석하지 않음. 파일 이름은 `kkallae-프로젝트이름-분석한 날짜.md`. 팀원이 아니면 404 |
| GET | `/api/packages/?q=&page=`, `/api/packages/{name}/` | 하연주 | 로그인 없이 조회. `q`의 모든 단어가 이름·키워드·설명에 있는 패키지를 관련도 순으로. 결과가 없으면 `suggestion`에 철자가 비슷한 실제 패키지 이름(없으면 `null`) |
| GET | `/api/packages/{name}/alternatives/?project={id}` | 하연주 | 추천 |
| POST | `/api/projects/{id}/recommendations/pins/` | 하연주 | 고정하지 않은 패키지의 고정 버전 추천. 본문 `dependency_file`(생략하면 최신 파일), `use_ai`(기본 `true`). 아래 참고 |
| POST | `/api/projects/{id}/package-requests/{rid}/recommendation/` | 하연주 | 추가 요청 대신 쓸 다른 버전이나 대체 패키지 하나를 AI로 추천. 본문 없음. 통과한 요청이면(거절된 것은 제외) 409 `NOT_NEEDED`. 아래 참고 |
| GET | `/api/gitignore/templates/` | 하연주 | 로그인 없이 조회. 고를 수 있는 항목 `{source, max_templates, templates[]}`. `templates[]`는 `{key, name, category, aliases[], is_popular}`이고 `category`는 `os`, `editor`, `language`, `tool` |
| GET | `/api/gitignore/?templates=windows,django` | 하연주 | 로그인 없이 조회. 고른 항목(30개까지)을 합친 `{filename, templates[], content, env_example: {filename, content, names[]}}`. `packages=openai,boto3`(선택)를 주면 그 패키지가 읽는 환경 변수 이름을 `env_example`에 더함. 값은 항상 비어 있음. `templates[]`에는 함께 넣은 바탕 항목도 들어감(Django를 고르면 Python). 없는 항목은 400. 저장하지 않음 |
| GET | `/api/gitignore/download/?templates=&packages=` | 하연주 | 로그인 없이 조회. 위와 같은 `.gitignore`와 `.env.example`을 묶은 zip |
| GET | `/api/gitignore/projects/{id}/` | 하연주 | 프로젝트의 운영체제와 최신 의존성 파일에 맞는 항목 `{project, templates: [{key, name, reason}], packages[]}`. `packages[]`는 환경 변수 이름을 아는 패키지. AI를 쓰지 않음. 팀원이 아니면 404 |
| GET, POST | `/api/community/posts/` | 김승현 | `?q=`(키워드), `?package=`, `?sort=`(`relevance` 기본값, `latest`, `likes`, `comments`, `views`. 다른 값은 400), `?page=`. 검색어가 없으면 `relevance`는 최신순. 20개씩 `{count, next, previous, results}`. 글마다 `comment_count`, `like_count`, `view_count` 포함. `vulnerability`는 OSV ID나 CVE 번호로 받고 OSV ID로 저장·응답(여러 개면 철회되지 않은 GHSA 우선, 없으면 400) |
| GET, PATCH, DELETE | `/api/community/posts/{id}/` | 김승현 | 수정·삭제는 작성자만. GET은 조회수를 사람마다 한 번만 올림 |
| POST | `/api/community/posts/{id}/comments/` | 김승현 | `{body, parent}`. `parent`는 답글을 달 댓글 id(생략하거나 null이면 댓글). 답글이나 삭제된 댓글, 다른 글의 댓글에 달면 400. 댓글은 `{id, author, body, created_at, parent, is_edited, is_deleted}`이고 글 상세의 `comments`는 단계 없이 작성순 |
| PATCH, DELETE | `/api/community/posts/{id}/comments/{comment_id}/` | 김승현 | 작성자만. PATCH는 `{body}`이고 내용이 바뀌면 `is_edited`가 true. DELETE는 204. 답글이 있으면 내용만 지우고 `is_deleted: true`, `body: "삭제된 댓글입니다"`, `author: {id: null, username: ""}`로 남으며 `comment_count`에서 빠진다. 마지막 답글까지 지우면 함께 없어진다 |
| PUT, DELETE | `/api/community/posts/{id}/like/` | 김승현 | 반복 호출해도 결과가 같음. `{is_liked, like_count}` 반환 |
| POST | `/api/ai/explanations/` | 김승현 | 실패하면 503, 판정 화면은 정상 표시. 아래 참고 |
| GET | `/api/ai/explanations/?target=&id=` | 하연주 | 저장된 설명만 조회. `{explanation}`이고 없으면 `null`. AI를 부르지 않고 횟수도 세지 않음. 팀원이 아니면 404 |
| GET | `/api/ai/status/` | 김승현 | `{enabled, own_key_enabled}`. `enabled`가 `false`여도 `own_key_enabled`가 `true`이고 본인 키가 있으면 쓸 수 있음. 둘 다 아니면 화면에서 버튼을 숨김 |
| POST | `/api/ai/project-ideas/` | 김승현 | 본문 `text`(2~500자). `{ideas: [{name, description, features[], packages[]}]}` 최대 3개. 프로젝트를 만들지 않음. 답은 AI 호출 기록에 저장 |
| GET, POST | `/api/ai/personal-ideas/` | 김승현 | GET은 추천 근거 `{projects[], interests[]}`(내 최근 프로젝트 이름 5개까지, 고를 수 있는 관심 분야)이며 AI를 부르지 않음. POST는 본문 `interests[]`(프로젝트가 있으면 쓰지 않음). `{ideas: [{name, why, description, features[], packages[]}]}` 최대 5개. 근거가 없으면 400 |
| POST | `/api/ai/package-ideas/` | 김승현 | 본문 `text`, `project`(선택). `{packages[]}`. 프로젝트를 주면 이미 쓰는 패키지는 뺌 |
| GET | `/api/ai/usage/` | 김승현 | 내 사용량 `{enabled, own_key_enabled, limit, used, remaining, resets_at, next_at, is_service_full, own_key}`. 매일 0시(Asia/Seoul)에 한도 전체를 초기화하고 `resets_at`은 다음 초기화 시각. `next_at`은 쓴 횟수가 있을 때만 같은 시각. `own_key`는 본인 키 기록 `{requests_today, tokens_today, days: [{date, provider, model, requests, tokens}]}`이고 `days`는 최근 7일. 토큰 수를 알 수 없으면 `null` |

승인 규칙: 팀원이면 본인이 올린 요청도 승인할 수 있습니다. 누가 언제 승인했는지 기록하고, 요청한 사람과 승인한 사람이 같으면 화면에 "본인 승인"으로 보입니다. 다른 팀원의 확인은 권장 사항입니다. `block`은 승인할 수 없습니다.

승인할 때 버전: 버전과 환경 조건 없이 요청했고 파일에도 없는 패키지는 `이름==resolved_version`으로 적습니다. 요청한 뒤에 파일이나 팀 환경이 바뀌었으면 승인할 때 다시 판정해 그 버전을 씁니다. 확인한 버전이 없거나 다시 판정해서 새로운 이유가 나오면 버전을 적지 않고, 분석에서는 미확인으로 남습니다. 사용자가 적은 조건과 이미 파일에 있는 줄은 바꾸지 않습니다.

### AI 설명

- 요청: `{"target": "analysis" 또는 "package_request", "id": 1}`. 근거는 받지 않고 서버가 저장된 판정을 읽습니다. 팀원이 아니면 404입니다.
- 응답(200): `{target, id, conclusion, packages[], package_count, cautions[], next_steps[], summary, points[], is_old_format, created_at}`. 같은 근거의 설명은 저장한 것을 다시 씁니다.
- `packages[]`는 `{name, from, to, environments?, reason}`입니다. 이름과 버전은 서버가 고른 안과 똑같아야 하고 AI는 이유만 씁니다. `package_count`는 바뀌는 패키지 전체 수입니다.
- `summary`는 `conclusion`, `points`는 `cautions`와 같습니다. 예전 화면을 위해 남겼습니다.
- 형식이 틀리면 한 번만 다시 요청합니다. 그래도 틀리면 읽을 수 있는 글만 `summary`, `points`, `next_steps`로 주고 `conclusion`, `packages`, `cautions`는 넣지 않습니다. 이때와 예전에 저장한 설명은 화면이 글로 보여 줍니다. 예전 설명은 `is_old_format`이 `true`입니다.
- 본인 키로 불러도 형식과 검사가 같습니다. 본인 키는 HTTPS나 이 컴퓨터 안에서만 받고, 아니면 400 `AI_KEY_HTTPS`입니다.
- 분석 설명의 `conclusion`은 분석 상세의 `recommendation`이 고른 안을 추천합니다. 다른 안을 추천하는 답은 버립니다. AI가 실패하면 화면은 `recommendation`의 `title`과 `reasons`를 보여 줍니다. 프롬프트와 실제 답: [`ai-plan-prompt.md`](ai-plan-prompt.md)
- 503의 `code`: `AI_DISABLED`, `AI_NOT_CONFIGURED`, `AI_TIMEOUT`, `AI_UNAVAILABLE`, `AI_INVALID_RESPONSE`, `AI_LIMIT_EXCEEDED`, `AI_IN_PROGRESS`
- AI에는 판정, 이유 코드, 패키지와 버전, 취약점 ID 같은 정형 값만 보냅니다. 답변에 근거에 없는 취약점 ID나 버전이 있으면 그 항목을 버립니다.
- `.env`의 `AI_EXPLANATION_ENABLED=True`일 때만 동작하며 기본값은 꺼짐입니다. 시간과 횟수 제한은 `AI_EXPLANATION_TIMEOUT_SECONDS`, `AI_EXPLANATION_USER_DAILY_LIMIT`, `AI_EXPLANATION_DAILY_LIMIT`, 모델은 `GMS_API_BASE_URL`, `GMS_MODEL`, `GMS_API_KEY`로 바꿉니다.
- 화면에서는 `components/AiExplanation.vue`를 붙입니다. 예: `<AiExplanation :key="run.id" target="analysis" :target-id="run.id" />`

### AI 제안과 사용 한도

- `packages[]`는 `{name, normalized_name, summary, latest_version, reason}`입니다. AI가 말한 이름이 카탈로그에 없으면 응답에서 뺍니다.
- 제안은 입력란만 채웁니다. 고른 패키지는 다른 패키지처럼 추가 요청을 올려 판정과 승인을 거칩니다.
- 맞춤 추천에는 내가 지금 속한 최근 프로젝트 5개의 이름, 설명, 패키지 이름을 보냅니다. 프로젝트가 없으면 고른 관심 분야만 보내며, 관심 분야는 계정에 저장하지 않습니다.
- 실패하면 AI 설명과 같은 503 `code`를 돌려주고, 화면은 용도별 패키지 선택과 직접 입력으로 계속할 수 있습니다.
- AI 설명, 고정 버전 추천, 다른 버전 추천, 제안, 맞춤 추천은 `AI_EXPLANATION_USER_DAILY_LIMIT`(기본 50회)과 `AI_EXPLANATION_DAILY_LIMIT`(전체 500회)을 함께 씁니다. 실패한 호출도 세고, 저장된 답을 다시 볼 때는 세지 않습니다.

### 고정 버전 추천

- 응답(200): `{dependency_file, recommendations[], combination, ai, requirements_txt, checked_at}`. 아무것도 저장하거나 바꾸지 않습니다. AI를 부르면 호출 기록만 남고 하루 한도를 함께 씁니다.
- `recommendations[]`: `{line_number, package, specifier, status, version, source, reason, candidates[], environment_versions[]}`. `source`는 `ai` 또는 `rule`(규칙)입니다.
- `status`: `recommended`, `differs_by_environment`(환경마다 버전이 달라 고정하지 않음), `not_installed`(환경 조건 때문에 팀 환경에 설치되지 않음), `skipped`(같은 패키지가 여러 줄에 있는 등), `conflict`, `unknown`. `recommended`가 아니면 `version`은 빈 문자열이고 그 줄은 바꾸지 않습니다.
- `candidates[]`: 최대 3개 `{version, released_at, is_new, security_status, evidence_ids}`. `is_new`는 배포 후 7일 미만입니다.
- `combination`: 추천을 모두 적용한 조합 `{status, environments[], packages[], remaining[]}`. `packages[]`는 딸려 오는 패키지까지 모두 `{package, version, direct, security_status}`이고 `direct`는 파일에 적은 패키지인지입니다. 나머지 형식은 두 가지 안과 같습니다.
- 딸려 오는 패키지에 알려진 취약점이 있으면 그 버전을 부르지 않는 직접 패키지의 버전을 찾습니다. 찾지 못하면 `remaining`에 남습니다. 딸려 오는 패키지는 `requirements_txt`에 추가하지 않습니다.
- `ai`: `{used, code, message}`. AI가 꺼져 있거나 실패해도 200이고 규칙으로 고른 추천이 나옵니다. `code`는 AI 설명의 503 `code`와 `NOT_REQUESTED`, `NO_CANDIDATES`, `AI_PARTIAL`(일부만 AI), `AI_CONFLICT`(AI가 고른 버전들이 함께 맞지 않음)입니다.
- `requirements_txt`: 추천한 줄만 `==`로 바꾼 파일 내용. 주석과 다른 줄은 그대로입니다.
- 오류: 파일이 없거나 해석할 수 없으면 400, 팀원이 아니면 404.
- 프롬프트와 실제 답: [`ai-pin-prompt.md`](ai-pin-prompt.md)

### 추가 요청 대신 쓸 버전 추천

- 응답(200): `{package_request, recommendation, message, checked[], ai, checked_at}`. 아무것도 저장하거나 바꾸지 않습니다. 추천을 쓰려면 `recommendation.requirement`를 `raw_text`로 새 추가 요청을 올립니다.
- `recommendation`: `{type, package, version, requirement, reason, source, verdict, verdict_detail}`. `type`은 `version`(같은 패키지의 다른 버전)이나 `package`(대체 패키지), `source`는 `ai`나 `rule`, `verdict`는 항상 `pass`입니다. `verdict_detail`은 추가 요청의 판정 JSON과 같습니다.
- 추천할 것이 없으면 `recommendation`이 `null`이고 `message`에 이유가 있습니다. 찾지 못한 것과 조회에 실패해 확인하지 못한 것을 다른 문구로 알립니다.
- `checked[]`: 추천 순서대로 실제로 검사한 것 `{type, package, version, requirement, verdict, reasons[]}`. 통과하지 못한 것도 남습니다.
- 버전 후보는 서버가 PyPI의 실제 버전에서 만듭니다. AI는 순서와 이유만 정하고, 후보에 없는 버전은 버립니다. AI가 더한 패키지는 수집해 둔 패키지일 때만 쓰고 버전은 서버가 정합니다. 고른 것은 추가 요청과 같은 판정을 다시 받습니다.
- `ai`: `{used, code, message}`. AI를 쓸 수 없으면 규칙의 순서로 검사하고 `source`가 `rule`입니다.
- AI에는 요청한 패키지와 문제의 코드, 용도, 거절 사유, 쓰고 있는 패키지 이름, 후보를 보냅니다. 파일 원문과 사람 이름은 보내지 않습니다.

## 6. 조합 계산의 보안 규칙

- 서버에서 사용자 패키지를 설치하거나 실행하지 않습니다. 가상 환경은 보안 경계가 아닙니다.
- 업로드 원문을 `uv`에 넘기지 않습니다. `packaging.Requirement`로 해석한 이름, extras, 버전 조건, marker만 다시 씁니다.
- `-`로 시작하는 줄, URL, 로컬 경로는 거부합니다. 파일은 100KB, 100줄로 제한합니다. 다른 형식은 바꾼 뒤의 줄 수를 세고, lock 파일(`pylock.toml` 포함)만 2MB까지 받습니다.
- `--only-binary :all: --no-config`를 항상 쓰고, 셸 없이 임시 폴더에서 20초 제한과 최소 환경 변수로 실행합니다.
- Python 버전은 `3.11`이 아니라 `3.11.9`처럼 넘깁니다.
- 설치 조건이 성립한다는 뜻일 뿐입니다. "안전합니다"나 "호환성을 보장합니다"라고 표시하지 않습니다.
