# 최종 컬럼 및 ERD 확정안 (F1205)

- 상태: **v3 (2026-12-22).** 모든 테이블이 구현됨. 3절과 7절의 컬럼은 `develop`의 `models.py`와 마이그레이션에 맞춤. 1절의 "합의 대상"과 10절은 설계 당시의 기록
- 2026-12-23: DependencyFile에 `format`, `python_version`, `unread` 추가(!100, !107)
- 2026-12-23: 여러 파일을 함께 분석하려고 DependencyFile에 `name`, `removed_at`, AnalysisRun에 `files`, `conflicts` 추가
- 근거: 2026-12-22 PyPI·OSV 실제 응답과 수집 데이터(`data/processed/`) 전수 실측
- 설계 검증: 구현 전에 임시 Django 5.2 + SQLite 프로젝트에 모델을 만들어 전체 데이터를 적재하고 27개 시험을 실행(8절)

## 1. 결정 사항

| # | 결정 | 확정안 | 합의 대상 |
|---|---|---|---|
| 1 | 취약점 레코드 단위 | OSV 레코드를 그대로 저장. `alias_group_id`는 표시용이며 바뀔 수 있음 | - |
| 2 | 대표 레코드 | 저장하지 않고 조회할 때 선택. 판정에는 그룹의 모든 레코드를 사용 | - |
| 3 | 분석 시 조회 | PyPI 존재 확인 + OSV 패키지 단위 조회 + OSV 버전 지정 조회 (6절) | - |
| 4 | 심각도 | GHSA 라벨 사용, 없으면 `미확인`. CVSS 점수 계산은 하지 않음 | - |
| 5 | 의존성 저장 범위 | 최신 버전만(18,414건). 수집 여부는 `dependency_status`로 구분 | - |
| 6 | 분석 항목 상태 | `input_status` / `query_status` / `security_status` 3개로 분리 | API 응답이므로 김승현 |
| 7 | 대응 상태 | `open` / `in_progress` / `action_taken` / `ignored`. 재분석 때 자동 승계하지 않음 | 김승현 |
| 8 | 커뮤니티 연결 | `Post`에 `package`, `vulnerability`를 nullable FK로 | 김승현 |
| 9 | 적재 방식 | 관리 명령으로 적재하고, 제출용 fixture는 적재된 DB에서 생성 | - |

## 2. 실측이 바꾼 설계

| 실측 결과 | 설계 반영 |
|---|---|
| 활성 OSV 레코드 5,332건이 실제로는 2,831개 취약점(GHSA·PYSEC 중복 등록) | `alias_group_id` 컬럼. 개수와 화면은 그룹 기준 |
| 같은 패키지·그룹 안에서 수정 버전이 서로 다른 경우 306건 | 레코드를 합쳐 저장하지 않음. 수정 버전은 연결 테이블에 레코드별로 보존 |
| 한 레코드가 최대 3개 패키지에 연결(85건) | 패키지-취약점은 M:N |
| 한 연결에 버전 구간이 여러 개인 경우 1,411건(최대 9개) | `introduced`/`fixed` 단일 컬럼 불가. `affected` JSON 보존 |
| 버전 목록 없이 범위만 있는 연결 99건, 목록과 범위의 결과가 다른 버전 566건 | 판정은 **목록 또는 범위** 중 하나라도 해당하면 영향 |
| 판정 근거가 없거나 버전 값을 해석할 수 없는 연결 17건 (예: torch `2.6.0-cu124`) | 판정 상태에 `unknown` 필수 |
| OSV는 없는 패키지·없는 버전에도 빈 결과를 반환 | PyPI 존재 확인 없이는 `취약점 없음`으로 저장하지 않음 |
| OSV 버전 지정 조회는 판정 불가 취약점을 반환하지 않음(5건 모두) | 패키지 단위 조회를 함께 실행해 `unknown`을 찾음 |
| OSV에 `>=4.2`나 `abc`를 버전으로 보내도 91건을 반환 | 정확히 고정된 유효 버전만 조회 |
| PyPI에 있는 수정 버전 1,875종 중 1,500종이 다른 레코드 기준으로 여전히 취약 | 수정 버전을 그대로 추천하지 않고 전체 취약점으로 재판정 |
| 같은 그룹인데 레코드별 판정이 갈리는 버전이 있는 경우 432/2,480 | 대표 레코드 하나로 판정하지 않음 |
| 이벤트가 버전순이 아닌 범위 41건 | 판정 전에 이벤트를 정렬 |
| 활성 연결 5,426건 중 243건은 수정 버전 없음 | 수정 후보 없음을 정상 상태로 표현 |
| 수정 버전 1,931종 중 56종이 PyPI에 없음 | 후보를 보여주기 전에 `PackageVersion`으로 존재 확인 |
| `1.19`와 `1.19.0`처럼 표기만 다른 동일 버전 | `normalized_version`은 후행 0까지 제거하는 `canonicalize_version`으로 생성 |
| 동등 버전이 실제로 따로 등록된 8쌍 (예: requests `0.12.1`, `0.12.01`) | `normalized_version`에는 UNIQUE를 걸지 않음 |
| boto3 월간 다운로드 24.4억 | `download_count`는 `BigIntegerField` (int 범위 초과) |
| `license` 원문 최대 74,656자 | 원문은 `TextField`, 화면 표시는 `license_expression` 우선 |
| CVSS는 벡터 문자열만 제공되고 점수는 없음 | 점수 컬럼을 두지 않음 |
| 심각도 라벨은 GHSA에만 있음. 그룹 기준 2,742/2,831개 보유 | 같은 패키지에 연결된 그룹 구성원의 라벨을 쓰고 출처 ID를 기록 |
| 패키지별 심각도(`affected[].severity`)는 전체 데이터에 0건 | 컬럼을 두지 않음. JSON 원문에는 남으므로 생기면 읽을 수 있음 |
| SQLite는 JSONField의 `contains` 검색을 지원하지 않음(실제 오류 확인) | CVE 검색을 위해 별칭을 별도 테이블로 분리 |
| 수집 직후 Pillow 신규 취약점(GHSA-rr9w-vmjp-9cg9)이 OSV에 추가됨 | 저장 데이터만으로 분석하지 않음(결정 3) |

## 3. ERD

| 앱 | 테이블 | 담당 |
|---|---|---|
| `packages` | Package, PackageVersion, PackageDependency | 하연주 |
| `vulnerabilities` | Vulnerability, VulnerabilityAlias, PackageVulnerability | 하연주 |
| `analysis` | AnalysisRun, AnalysisItem, Finding | 하연주 |
| `accounts` | User | 김승현 |
| `projects` | Project, ProjectMember, DependencyFile, PackageRequest | 김승현 |
| `community` | Post, Comment, PostLike, PostView | 김승현 (PostView는 하연주) |
| `explanations` | AIExplanation | 김승현 |

담당은 테이블을 만든 사람입니다. 2026-12-23부터 backend는 모두 하연주가 맡습니다.
`recommendations`, `reports`, `gitignore`에는 모델이 없습니다. 추천, 보고서, `.gitignore`는 조회할 때 만듭니다. Django와 DRF가 만드는 테이블(인증 토큰, 권한, 세션 등)은 그리지 않았습니다.

```mermaid
erDiagram
    User ||--o{ Project : owns
    Project ||--o{ ProjectMember : has
    User ||--o{ ProjectMember : joins
    Project ||--o{ PackageRequest : receives
    User |o--o{ PackageRequest : requests
    User |o--o{ PackageRequest : decides
    Project ||--o{ DependencyFile : uploads
    Project ||--o{ AnalysisRun : analyzed_by
    DependencyFile |o--o{ AnalysisRun : source_of
    AnalysisRun |o--o{ AnalysisRun : previous_run
    AnalysisRun ||--o{ AnalysisItem : contains
    Package |o--o{ AnalysisItem : identified_as
    AnalysisItem ||--o{ Finding : has
    Vulnerability ||--o{ Finding : reported_as
    User |o--o{ AIExplanation : asks_for

    Package ||--o{ PackageVersion : releases
    PackageVersion ||--o{ PackageDependency : declares
    Package ||--o{ PackageVulnerability : affected_by
    Vulnerability ||--o{ PackageVulnerability : affects
    Vulnerability ||--o{ VulnerabilityAlias : also_known_as

    User ||--o{ Post : writes
    Package |o--o{ Post : tagged_in
    Vulnerability |o--o{ Post : tagged_in
    Post ||--o{ Comment : has
    User ||--o{ Comment : writes
    Comment ||--o{ Comment : replies
    Post ||--o{ PostLike : has
    Post ||--o{ PostView : has
    User ||--o{ PostLike : gives

    Package {
        bigint id PK
        varchar name
        varchar normalized_name UK
        text summary
        varchar latest_version
        datetime latest_released_at "nullable"
        varchar requires_python
        varchar license_expression
        text license_text
        varchar license_status
        text keywords
        json classifiers
        json project_urls
        varchar repository_url
        int download_rank "nullable"
        bigint download_count "nullable"
        varchar osv_status
        datetime osv_checked_at "nullable"
        varchar source_url
        datetime collected_at
    }
    PackageVersion {
        bigint id PK
        bigint package_id FK
        varchar version "UK with package"
        varchar normalized_version
        bool is_prerelease "nullable"
        datetime released_at "nullable"
        varchar requires_python
        varchar yanked_status
        text yanked_reason
        varchar dependency_status
    }
    PackageDependency {
        bigint id PK
        bigint package_version_id FK
        varchar requirement "UK with package_version"
        varchar name
        varchar specifier
        varchar marker
        bool is_extra "nullable"
    }
    Vulnerability {
        varchar osv_id PK
        varchar record_type
        varchar alias_group_id
        text summary
        text details
        varchar severity
        json cvss
        json cwe_ids
        json references
        datetime published_at "nullable"
        datetime modified_at
        datetime withdrawn_at "nullable"
        varchar source_url
        datetime collected_at
    }
    VulnerabilityAlias {
        bigint id PK
        varchar vulnerability_id FK
        varchar alias "UK with vulnerability"
    }
    PackageVulnerability {
        bigint id PK
        bigint package_id FK
        varchar vulnerability_id FK "UK with package"
        json affected
        json fixed_versions
    }
    User {
        bigint id PK
        varchar username UK
        varchar email UK
        varchar password
        varchar first_name
        varchar last_name
        bool is_active
        bool is_staff
        bool is_superuser
        datetime last_login "nullable"
        datetime date_joined
    }
    Project {
        bigint id PK
        bigint owner_id FK "PROTECT"
        varchar name
        text description
        varchar python_version
        json platforms
        varchar kind
        datetime created_at
    }
    ProjectMember {
        bigint id PK
        bigint project_id FK
        bigint user_id FK "UK with project"
        varchar role
    }
    DependencyFile {
        bigint id PK
        bigint project_id FK
        text raw_content
        varchar content_sha256
        varchar source
        varchar format
        varchar python_version
        json unread
        varchar name
        datetime removed_at "nullable"
        datetime created_at
    }
    PackageRequest {
        bigint id PK
        bigint project_id FK
        bigint requester_id FK "nullable SET_NULL"
        varchar raw_text
        varchar requirement
        text purpose
        varchar verdict
        json verdict_detail
        varchar status
        bigint decided_by_id FK "nullable SET_NULL"
        text decision_note
        datetime created_at
        datetime decided_at "nullable"
    }
    AnalysisRun {
        bigint id PK
        bigint project_id FK
        bigint dependency_file_id FK "nullable SET_NULL"
        bigint previous_run_id FK "nullable SET_NULL"
        text snapshot_content
        json files
        json conflicts
        json environment
        json plans
        json unpinned
        varchar status
        varchar judgement_version
        varchar error_code
        datetime created_at
        datetime completed_at "nullable"
    }
    AnalysisItem {
        bigint id PK
        bigint analysis_run_id FK
        int line_number "UK with analysis_run"
        text raw_line
        varchar package_name
        varchar normalized_name
        bigint package_id FK "nullable SET_NULL"
        varchar specifier
        varchar environment_marker
        varchar pinned_version
        varchar input_status
        varchar query_status
        varchar security_status
        varchar error_code
        datetime checked_at "nullable"
    }
    Finding {
        bigint id PK
        bigint analysis_item_id FK
        varchar vulnerability_id FK "UK with analysis_item, PROTECT"
        varchar judgement
        varchar severity
        json evidence
        varchar response_status
        datetime response_updated_at "nullable"
        datetime created_at
    }
    AIExplanation {
        bigint id PK
        bigint user_id FK "nullable SET_NULL"
        varchar evidence_key "UK while pending or succeeded"
        varchar prompt_version
        varchar status
        varchar error_code
        json content
        datetime created_at
    }
    Post {
        bigint id PK
        bigint author_id FK
        bigint package_id FK "nullable SET_NULL"
        varchar vulnerability_id FK "nullable SET_NULL"
        varchar title
        text body
        varchar package_version
        varchar python_version
        varchar platform
        varchar outcome
        datetime created_at
        datetime updated_at
    }
    Comment {
        bigint id PK
        bigint post_id FK
        bigint author_id FK
        bigint parent_id FK "nullable, 답글"
        text body
        datetime created_at
        datetime edited_at "nullable"
        datetime deleted_at "nullable"
    }
    PostLike {
        bigint id PK
        bigint post_id FK
        bigint user_id FK "UK with post"
    }
    PostView {
        bigint id PK
        bigint post_id FK
        string viewer_key "UK with post"
        datetime created_at
    }
```

## 4. 컬럼 상세 (실측 테이블)

제목의 건수는 현재 fixture 기준입니다. "누락", "최대"와 비고의 건수, 2절과 8절 표의 수치는 설계할 때 패키지 645개로 측정한 값입니다. "최대"는 실제 데이터의 최대 길이입니다. 문자열은 빈 값을 `""`로, 날짜·숫자·불리언은 `null`로 저장합니다.

### Package — 1,213건, `packages` 앱

| 컬럼 | 타입 | 누락 | 최대 | 출처 필드 / 비고 |
|---|---|---|---|---|
| `name` | Char(200) | 0 | 40 | `info.name` 표시용 원문 |
| `normalized_name` | Char(200) UNIQUE | 0 | 40 | PEP 503. 조회와 URL에 사용 |
| `summary` | Text | 6 | 433 | `info.summary` |
| `latest_version` | Char(100) | 0 | 15 | `info.version` |
| `latest_released_at` | DateTime null | 0 | | 최신 버전 파일의 최초 업로드 시각 |
| `requires_python` | Char(255) | 35 | 77 | `info.requires_python` |
| `license_expression` | Char(255) | 332 | 116 | `info.license_expression` (SPDX) |
| `license_text` | Text | 370 | 74,656 | `info.license` |
| `license_status` | Char(20) | 0 | 15 | `expression` 313 / `free_text` 275 / `classifier_only` 49 / `unknown` 8 |
| `keywords` | Text | 367 | 2,100 | `info.keywords` |
| `classifiers` | JSON | 16 | | `info.classifiers`. 추천·분류용. Topic 분류는 427개 패키지만 있음 |
| `project_urls` | JSON | 4 | | `info.project_urls` |
| `repository_url` | URL(500) | 36 | 93 | `project_urls`·`home_page`에서 추출 |
| `download_rank` | PositiveInt null, index | 0 | | Top PyPI Packages. 목록 밖 패키지 추가에 대비해 null 허용 |
| `download_count` | BigInt null | 0 | | 2026-11 한 달 기준 |
| `osv_status` | Char(30) | 0 | 24 | `vulnerabilities_found` 348 / `no_known_vulnerabilities` 297 / `query_failed` 0 / `not_queried` 0 |
| `osv_checked_at` | DateTime null | 0 | | 조회 상태와 1:1이므로 별도 테이블로 나누지 않음 |
| `source_url`, `collected_at` | URL(500), DateTime | 0 | 67 | 출처·수집 시점 |

### PackageVersion — 126,406건, `packages` 앱

| 컬럼 | 타입 | 누락 | 최대 | 비고 |
|---|---|---|---|---|
| `package` | FK CASCADE | 0 | | |
| `version` | Char(100) | 0 | 22 | PyPI 원문. UNIQUE(`package`, `version`) |
| `normalized_version` | Char(100) | 103 | 22 | `canonicalize_version`. 빈 값은 PEP 440 해석 불가. INDEX(`package`, `normalized_version`) |
| `is_prerelease` | Boolean null | 103 | | 수정 후보에서 사전 릴리스를 구분 |
| `released_at` | DateTime null | 452 | | 배포 파일이 없는 버전은 날짜 없음 |
| `requires_python` | Char(255) | 24,228 | 77 | |
| `yanked_status` | Char(10) | 0 | 8 | `none` 78,499 / `all` 819 / `no_files` 452 / `partial` 0 |
| `yanked_reason` | Text | 79,086 | | yanked 819건 중 684건만 사유 제공 |
| `dependency_status` | Char(20), 기본 `not_collected` | 0 | | `collected` / `not_provided` / `not_collected` / `query_failed`. 최신 버전은 503 / 142 |

`normalized_version`이 빈 값인 버전끼리는 같은 버전으로 보지 않습니다. 조회는 원문 일치를 먼저 확인하고, 정규화 결과가 여러 행이면 임의로 고르지 않고 모두 확인합니다.

버전 순서는 DB에서 정렬할 수 없습니다. Python `packaging.Version`으로 비교합니다.

### PackageDependency — 최신 버전 18,414건, `packages` 앱

| 컬럼 | 타입 | 최대 | 비고 |
|---|---|---|---|
| `package_version` | FK CASCADE | | |
| `requirement` | Char(1000) | 413 | 원문. UNIQUE(`package_version`, `requirement`) |
| `name` | Char(200), index | 46 | 정규화 이름. 데이터셋 밖 패키지가 많아 FK로 두지 않음 |
| `specifier` / `marker` | Char(500) | 349 / 263 | |
| `is_extra` | Boolean null | | `extra` 조건이 있는지만 표시. Python 버전·OS 조건은 `marker`로 구분. extras 조건이 없는 선언은 2,095건 |

`requires_dist`가 null인 패키지 142개(`dependency_status=not_provided`)는 "의존성 없음"과 "정보 없음"이 구분되지 않으므로 화면에 `미확인`으로 표시합니다.

### Vulnerability — 6,172건, `vulnerabilities` 앱

| 컬럼 | 타입 | 누락 | 최대 | 비고 |
|---|---|---|---|---|
| `osv_id` | Char(64) PK | 0 | 19 | API 경로에 그대로 사용 |
| `record_type` | Char(20) | 0 | 17 | `vulnerability` 5,515 / `malicious_package` 6 |
| `alias_group_id` | Char(64) index | 0 | 19 | 별칭으로 계산한 표시용 값. 새 레코드가 들어오면 바뀔 수 있어 이력 비교나 외부 식별자로 쓰지 않음 |
| `summary` | Text | 1,572 | 186 | PYSEC에 누락이 많아 그룹의 다른 레코드 값으로 보완 표시 |
| `details` | Text | 0 | 42,591 | Markdown. 화면에서 HTML 살균 필요 |
| `severity` | Char(10) | 2,661 | 8 | `LOW`/`MODERATE`/`HIGH`/`CRITICAL`. 빈 값은 미확인 |
| `cvss` | JSON | 1,046 | | V3·V4 벡터 원문. 한 레코드에 둘 다 있을 수 있음 |
| `cwe_ids` | JSON | 2,714 | | |
| `references` | JSON | 0 | URL 204 | 레코드당 최대 147개 |
| `published_at`, `modified_at` | DateTime, null은 `published_at`만 | 0 | | `modified_at`은 갱신 여부 판단에 사용 |
| `withdrawn_at` | DateTime null | 5,332 | | 값이 있으면 철회(189건). 별도 status 컬럼 불필요 |
| `source_url`, `collected_at` | URL(500), DateTime | 0 | 63 | |

### VulnerabilityAlias — 15,850건, `vulnerabilities` 앱

`vulnerability` FK CASCADE, `alias` Char(64) index, UNIQUE(`vulnerability`, `alias`). CVE 하나가 활성 레코드 여러 건에 걸친 경우가 2,399개라 `alias` 단독 UNIQUE는 불가능합니다.

### PackageVulnerability — 6,284건, `vulnerabilities` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `package`, `vulnerability` | FK CASCADE | UNIQUE(`package`, `vulnerability`) |
| `affected` | JSON | 해당 패키지의 OSV `affected` 객체 전체를 배열로 원문 보존. 로컬 판정의 근거 |
| `fixed_versions` | JSON | 표시용 파생값. `fixed` 이벤트만 포함하고 `last_affected`, `limit`, GIT 커밋은 제외 |

구간을 별도 테이블로 나누지 않은 이유: 버전 크기 비교는 SQL로 할 수 없어 어차피 Python으로 읽어야 하므로, 정규화해도 조회 이점이 없습니다.

## 5. 원본에 있지만 저장하지 않는 필드

| 필드 | 이유 |
|---|---|
| PyPI `downloads`, `has_sig`, `bugtrack_url` | 공식 문서상 의미 없는 고정값 |
| PyPI `author_email`, `maintainer_email` 등 작성자 정보 | 기능에 불필요한 개인 정보 |
| PyPI `vulnerabilities` | 취약점 출처를 OSV로 통일 |
| PyPI `description` | 용량이 크고 콘텐츠별 재배포 조건이 다름. PyPI 링크로 대체 |
| OSV `related`, `schema_version`, `credits` | 값이 드물거나 기능에 사용하지 않음 |
| 정제 데이터의 `release_count`, `is_latest`, `file_count`, `affected_version_count` 등 | 다른 컬럼에서 계산 가능 |

## 6. 분석과 영향 판정

### 분석 절차

1. `requirements.txt`를 파싱합니다. 와일드카드 없이 `==`로 고정된 유효 버전만 조회합니다.
2. PyPI에서 패키지와 버전이 있는지 확인합니다. 없어도 OSV는 조회합니다. 악성 코드로 삭제된 패키지가 OSV에 남아 있을 수 있기 때문입니다.
3. OSV를 패키지 단위와 버전 지정 단위로 조회합니다. `querybatch` 한 번에 함께 보낼 수 있고, `next_page_token`이 없어질 때까지 반복합니다.
4. 상세 레코드는 `modified` 시각이 같으면 DB 값을 쓰고, 다르면 새로 받습니다.
5. 패키지 단위 결과를 아래 규칙으로 판정하고, 버전 지정 결과와 합칩니다.
   - OSV가 버전 지정 조회로 반환한 레코드는 로컬 판정과 달라도 `affected`로 두고, 불일치를 `evidence`에 남깁니다.
   - 로컬에서만 `affected`이면 그대로 유지하고 근거를 남깁니다.

### 판정 규칙 (OSV 공식 Evaluation 알고리즘 기준)

1. 철회된 레코드는 제외합니다. 원본은 삭제하지 않습니다.
2. `versions` 목록과 `ranges`는 OR 관계이며, 같은 패키지의 모든 `affected` 객체를 평가합니다.
3. `ECOSYSTEM` 범위는 이벤트를 버전순으로 정렬한 뒤 차례로 적용합니다.
   - `introduced`: `v ≥ 값`이면 영향 시작. `"0"`은 모든 버전보다 앞선 값
   - `fixed`: `v ≥ 값`이면 영향 끝 / `last_affected`: `v > 값`이면 영향 끝
   - `limit`: 하나 이상 있으면 그중 하나보다 작아야 평가. 종료 이벤트가 없으면 열린 구간
4. `SEMVER` 범위와 해석할 수 없는 버전은 비교하지 않고 미평가로 기록합니다.
5. `GIT` 범위는 **그것이 유일한 근거일 때만** 미평가로 봅니다. 버전 목록이나 `ECOSYSTEM` 범위가 함께 있으면 그 근거로 판정합니다.
6. 하나라도 해당하면 `affected`, 아니면서 미평가 근거가 있으면 `unknown`, 모두 평가했으면 `not_affected`입니다.

현재 데이터에는 `SEMVER` 범위와 `limit` 이벤트가 0건이지만, 실시간 조회로 들어올 수 있어 규칙에 포함합니다.

### 수정 버전 후보

후보는 다음을 모두 만족하는 가장 낮은 버전입니다: 현재 버전보다 높음, PyPI에 배포 파일이 있음, yanked·사전 릴리스가 아님, **그 패키지의 모든 알려진 취약점에 대해 `affected`가 아님**.

- 무작위로 고른 취약 버전 264개 중 258개는 조건에 맞는 상위 버전이 있었고, 6개는 없었습니다. 없으면 후보 없음으로 표시합니다.
- OSV의 `fixed` 값은 별도로 보여주되 "이 취약점의 수정 버전"이라고 표시합니다.
- `unknown` 취약점이 남아 있으면 함께 표시하고, 호환성은 검증하지 않았음을 밝힙니다.
- **구현:** 패키지마다 후보를 따로 저장하지 않고, 함께 설치되는 조합인 두 가지 안(`AnalysisRun.plans`)으로 제공합니다. 위 조건에 더해 wheel이 있고 팀의 Python 버전을 지원하는 버전만 씁니다. 취약점이 전혀 없는 버전이 없으면 가장 적은 버전을 고르고, 남은 취약점은 `remaining`에 적습니다(`analysis/resolver.py`).

### 표시용 대표 레코드

같은 그룹이면서 현재 패키지에 연결된 레코드 중에서 활성 > `affected` > 심각도·요약 있음 > `osv_id` 순으로 고릅니다. 화면 표시에만 사용합니다.

## 7. 사용자 영역 테이블

문자열의 빈 값은 `""`로 저장하고, 표에 null이라고 적은 컬럼만 null을 허용합니다.

### AnalysisRun — `analysis` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `project` | FK CASCADE | |
| `dependency_file` | FK SET_NULL null | 같은 프로젝트인지 서비스에서 검증 |
| `snapshot_content` | Text | 분석한 파일 내용의 사본. 여러 파일이면 `files`의 순서대로 이어 붙임. 업로드할 때 URL의 인증 정보를 가림 |
| `files` | JSON, 기본 `[]` | 함께 분석한 파일 `[{dependency_file, name, format, first_line}]` |
| `conflicts` | JSON, 기본 `[]` | 버전이 다르거나 함께 설치할 수 없는 패키지. 형식은 [`team-plan.md`](../team-plan.md) 5절 |
| `environment` | JSON | 분석 당시의 `python_version`, `platforms` |
| `plans` | JSON | 두 가지 안. 형식은 [`team-plan.md`](../team-plan.md) 5절. 실패한 분석은 빈 목록 |
| `unpinned` | JSON, 기본 `[]` | 버전을 고정하지 않은 줄이 지금 설치될 버전과 그 버전의 취약점. 형식은 [`team-plan.md`](../team-plan.md) 5절 |
| `previous_run` | Self FK SET_NULL null | 같은 프로젝트에서 직전에 `completed`나 `partial`로 끝난 분석. 서비스가 자동으로 연결 |
| `status` | Char(20), 기본 `pending` | `pending` / `completed` / `partial` / `failed` |
| `judgement_version` | Char(20) | 판정 규칙이 바뀐 분석을 구분 |
| `error_code` | Char(50) | `failed`의 원인. `file_too_large`, `too_many_lines`, `no_requirements` |
| `created_at`, `completed_at` | DateTime, null은 `completed_at`만 | |

`security_status`가 `unknown` 또는 `not_evaluated`인 항목이 하나라도 있으면 `partial`입니다. `completed`는 분석이 끝났다는 뜻이지 취약점이 없다는 뜻이 아닙니다.

### AnalysisItem — `analysis` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `analysis_run` | FK CASCADE | UNIQUE(`analysis_run`, `line_number`) |
| `line_number` | PositiveInt | 주석과 빈 줄은 행을 만들지 않음 |
| `raw_line` | Text | URL의 인증 정보는 가린 뒤 저장 |
| `package_name`, `normalized_name` | Char(200) | 파싱 실패 시 빈 값 |
| `package` | FK SET_NULL null | 목록에 없는 패키지는 null |
| `specifier`, `environment_marker` | Char(500) | 취약점 조회에서는 평가하지 않음. 두 가지 안을 계산할 때는 `uv`에 전달 |
| `pinned_version` | Char(100) | `==`로 고정된 버전만. 최신 버전으로 대신 채우지 않음 |
| `input_status` | Char(20) | `valid` / `version_not_pinned` / `unsupported` / `parse_error` |
| `query_status` | Char(20) | `not_queried` / `success` / `partial` / `failed` |
| `security_status` | Char(30) | `not_evaluated` / `affected` / `unknown` / `no_known_vulnerabilities` |
| `error_code` | Char(50) | `package_not_found`, `version_not_found`, `pypi_check_failed`, `osv_timeout` 등 |
| `checked_at` | DateTime null | |
| `stored_checked_at` | DateTime null | OSV에 연결하지 못해 저장된 자료로 판정했으면 그 자료를 확인한 시각. 이때 `query_status`는 `success`가 아님 |

허용하는 상태 조합입니다. 나머지는 DB `CheckConstraint`로 막습니다.

| 상황 | input | query | security |
|---|---|---|---|
| 조회 전 | valid | not_queried | not_evaluated |
| 취약점 발견 | valid | success | affected |
| 알려진 취약점 없음 | valid | success | no_known_vulnerabilities (`error_code`가 비어 있어야 함) |
| 판정 불가 취약점만 있음, 또는 PyPI에서 존재를 확인하지 못했고 OSV 결과도 없음 | valid | success | unknown |
| 조회 실패 | valid | failed | unknown |
| 일부 조회 실패 | valid | partial | affected 또는 unknown |
| 버전 미고정·미지원·파싱 실패 | 해당 값 | not_queried | not_evaluated |

### Finding — `analysis` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `analysis_item` | FK CASCADE | UNIQUE(`analysis_item`, `vulnerability`) |
| `vulnerability` | FK PROTECT | 이력이 있는 취약점은 삭제 불가 |
| `judgement` | Char(10) | `affected` / `unknown` |
| `severity` | Char(10) | 분석 당시 값 |
| `evidence` | JSON | 아래 구조. 저장 후 수정하지 않음 |
| `response_status` | Char(20), 기본 `open` | `open` / `in_progress` / `action_taken` / `ignored`. 조회 API에 나오지만 바꾸는 API와 화면은 없음 |
| `response_updated_at`, `created_at` | DateTime, null은 전자만 | |

```json
{
  "schema_version": 1,
  "osv_id": "", "aliases": [], "summary": "", "osv_modified_at": null, "queried_at": null,
  "severity_source": "", "matched_by": [], "unevaluated_reasons": [], "api_local_mismatch": false,
  "affected": [], "fixed_versions": [],
  "candidate_checks": [{"version": "", "pypi_exists": true, "yanked_status": "", "requires_python": "", "remaining_osv_ids": [], "unknown_osv_ids": []}],
  "references": []
}
```

- 패키지명, 버전, 판정, 심각도는 이미 컬럼에 있으므로 JSON에 중복하지 않습니다. `affected`에는 판정에 쓴 범위만 넣고 긴 `versions` 목록은 일치한 값만 남깁니다.
- `candidate_checks`는 현재 항상 빈 목록입니다. 후보 버전은 `AnalysisRun.plans`에 있습니다.
- API 조회가 실패해 취약점 ID를 모르면 Finding을 만들지 않고 AnalysisItem 상태로 남깁니다.
- 과거 분석 화면은 `Vulnerability`의 현재 값이 아니라 이 스냅샷으로 구성합니다.

### 재분석 비교 (저장하지 않고 계산)

분석 상세를 조회할 때 `previous_run`과 비교합니다(`backend/analysis/comparison.py`). 같은 패키지에서 OSV ID나 별칭이 이어지면 같은 취약점으로 봅니다. 파일에 적은 패키지만 비교하고 간접 의존성은 비교하지 않습니다.

| 이전 | 이번 | 결과 |
|---|---|---|
| 있음 | 있음 | `remaining` |
| 있음 | 확인을 마쳤고 없음 | `resolved` |
| 있음 | 파일에서 패키지가 빠짐 | `resolved`. `removed`가 `true`. 간접 의존성으로는 남아 있을 수 있음 |
| 있음 | 확인하지 못함 | `unconfirmed` |
| 없음 | 있음 | `new`. 이전에 확인하지 못한 패키지였으면 `unconfirmed` |

이번 파일에 읽지 못한 줄이 있으면 빠진 패키지도 `unconfirmed`로 둡니다. 응답 형식은 [`team-plan.md`](../team-plan.md) 5절에 있습니다.

### User — `accounts` 앱

Django `AbstractUser`에 `email`(필수, UNIQUE)만 바꿔 씁니다. `password`에는 해시만 저장합니다.

### Project — `projects` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `owner` | FK PROTECT | 프로젝트가 있는 계정은 삭제할 수 없음 |
| `name`, `description` | Char(100), Text | `description`은 1,000자까지 |
| `python_version` | Char(20) | `3.11.9`처럼 세 자리만 허용 |
| `platforms` | JSON | `windows` / `macos` / `linux` 중 1개 이상, 중복 불가 |
| `kind` | Char(10) | `new`(새 프로젝트), `existing`(기존 프로젝트, 기본값) |
| `created_at` | DateTime | |

### ProjectMember — `projects` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `project`, `user` | FK CASCADE | UNIQUE(`project`, `user`) |
| `role` | Char(10), 기본 `member` | `owner` / `member`. 소유자도 한 행으로 등록 |

### DependencyFile — `projects` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `project` | FK CASCADE | |
| `raw_content` | Text | URL의 인증 정보를 가린 내용. 다른 형식의 파일은 requirements 줄로 바꿔 저장. 수정하지 않고 새 행으로 추가 |
| `content_sha256` | Char(64) | `raw_content`의 해시. 같은 내용을 다시 올릴 수 있어 UNIQUE가 아님 |
| `source` | Char(10), 기본 `upload` | `upload` / `request`(추가 요청 승인으로 생성) |
| `format` | Char(30) | 바꾸기 전 형식(예: `uv.lock`). requirements.txt이면 빈 값 |
| `python_version` | Char(20) | Dockerfile에 적힌 Python 버전. 없으면 빈 값. 분석은 프로젝트의 버전으로 함 |
| `unread` | JSON, 기본 `[]` | 읽지 못한 항목. 형식은 [`team-plan.md`](../team-plan.md) 5절 |
| `name` | Char(100) | 올린 파일 이름. 이름마다 최신 것만 씀. 이름을 기록하기 전의 파일은 빈 값 |
| `removed_at` | DateTime null | 함께 분석하는 파일에서 뺀 시각 |
| `created_at` | DateTime | |

### PackageRequest — `projects` 앱

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `project` | FK CASCADE | |
| `requester` | FK SET_NULL null | 계정이 지워져도 기록은 남김 |
| `raw_text`, `requirement` | Char(500), Char(1000) | 입력 원문, 정규화한 요구사항 |
| `purpose` | Text(1000) | |
| `verdict` | Char(10) | `block` / `review` / `unknown` / `pass` |
| `verdict_detail` | JSON | 요청 시점의 판정 JSON. 형식은 [`team-plan.md`](../team-plan.md) 5절 |
| `status` | Char(10), 기본 `pending` | `pending` / `approved` / `rejected` / `cancelled` |
| `decided_by` | FK SET_NULL null | |
| `decision_note` | Text(1000) | |
| `created_at`, `decided_at` | DateTime, null은 `decided_at`만 | |

승인하면 `source=request`인 DependencyFile을 새로 만듭니다. 두 테이블을 잇는 FK는 없습니다. 버전 없이 요청한 새 패키지는 판정에서 확인한 버전(`resolved_version`)을 `==`로 적습니다.

### Post, Comment, PostLike, PostView — `community` 앱

| 테이블 | 컬럼 | 비고 |
|---|---|---|
| Post | `author` FK CASCADE, `package` FK SET_NULL null, `vulnerability` FK SET_NULL null | 카탈로그가 지워져도 글은 남김 |
| | `title` Char(200), `body` Text(10000) | |
| | `package_version` Char(100), `python_version` Char(20) | 작성자가 적은 값. 빈 값 허용 |
| | `platform` Char(10), `outcome` Char(10) | `windows` / `macos` / `linux`, `installed` / `failed` / `workaround`. 빈 값 허용 |
| | `created_at`, `updated_at` DateTime | |
| Comment | `post` FK CASCADE, `author` FK CASCADE, `parent` FK self SET_NULL null, `body` Text(2000), `created_at`, `edited_at` null, `deleted_at` null | 답글은 한 단계만. 답글이 있는 댓글을 지우면 `body`를 비우고 `deleted_at`만 남긴다 |
| PostLike | `post` FK CASCADE, `user` FK CASCADE | UNIQUE(`post`, `user`) |
| PostView | `post` FK CASCADE, `viewer_key` Char(64), `created_at` | UNIQUE(`post`, `viewer_key`). 조회수는 행의 수. `viewer_key`는 회원 ID 또는 비회원의 IP와 브라우저 정보를 서버의 비밀 키로 해시한 값이며 원래 값은 저장하지 않음 |

### AIExplanation — `explanations` 앱

AI를 호출한 기록입니다. 분석 결과나 추가 요청 하나를 통째로 설명한 답과, 프로젝트·패키지 제안, 맞춤 추천을 함께 저장합니다. 사용자가 적은 글과 고른 관심 분야는 저장하지 않습니다. 판정, 심각도, 버전, 대응 상태를 바꾸지 않습니다.

| 컬럼 | 타입 | 비고 |
|---|---|---|
| `user` | FK SET_NULL null | 계정을 지워도 전체 호출 횟수가 줄지 않게 함 |
| `evidence_key` | Char(64) | 프롬프트 버전, 모델, 근거의 SHA-256. `status`가 `pending`이나 `succeeded`인 행 사이에서만 유일 |
| `prompt_version` | Char(20) | 제안은 `project-idea-2`, `package-idea-2`, 맞춤 추천은 `personal-idea-1`. 프롬프트를 바꾸면 번호가 올라감 |
| `status` | Char(10), 기본 `pending` | `pending` / `succeeded` / `failed` |
| `error_code` | Char(50) | |
| `content` | JSON | 설명은 `summary`, `points`, `next_steps`. 프로젝트 제안과 맞춤 추천은 `ideas`(맞춤 추천에는 이유 `why`도 있음), 패키지 제안은 `packages` |
| `created_at` | DateTime, index | 오늘(한국 시간 0시부터)의 호출 횟수 계산에 사용 |

분석 결과나 추가 요청을 가리키는 FK는 없습니다. 근거가 같으면 `evidence_key`로 저장된 답을 찾아 다시 씁니다.

### 갱신과 삭제 규칙

- 갱신 키: `normalized_name` / `package`+`version` / `osv_id` / `vulnerability`+`alias` / `package`+`vulnerability`
- 기존보다 `modified_at`이 오래된 응답은 무시합니다.
- 별칭과 연결은 레코드 전체를 받았을 때만 맞춥니다. 버전 지정 조회 결과에 없다는 이유로 삭제하지 않습니다.
- 별칭이 바뀌면 이전·이후에 연결된 레코드의 `alias_group_id`를 다시 계산합니다.
- 철회되면 삭제하지 않고 `withdrawn_at`을 갱신합니다.
- 외부 API를 모두 호출한 뒤 짧은 트랜잭션으로 저장합니다.
- 카탈로그를 지우고 다시 적재하지 않습니다.

적재와 검사 명령입니다(`backend/`에서 실행). 적재는 여러 번 실행해도 결과가 같고, 실패하면 전체가 취소됩니다.

```bash
python manage.py migrate
python manage.py import_security_data
python manage.py validate_security_data --data-dir ../data/processed
```

## 8. 검증 결과

| 확인 | 결과 |
|---|---|
| 전체 적재, 길이·UNIQUE·FK 제약 | 위반 0건, 원본 건수와 일치. DB 약 44MB, 적재 약 8초 |
| 판정 규칙을 OSV API와 비교 | 취약 이력이 있는 348개 패키지에서 버전을 1개씩 무작위 선택. 영향 2,482건이 모두 일치. 수집 이후 추가된 1건은 비교에서 제외 |
| 판정 단위 시험 | 10/10 (특수값 `0`, 경계, `limit`, 열린·복수 구간, 미지원 범위 등) |
| 별칭 그룹 재현·병합·분리 | 3/3 |
| 상태 조합 | 64개 중 허용한 10개 외 모두 DB에서 차단 |
| 재분석 비교 | 별도 계산한 기댓값과 일치 (persistent 42, 해소 42, 미확인 12, 제거 10) |
| 이력 보존 | 카탈로그 변경·철회·패키지 삭제 후에도 스냅샷 유지, 오래된 응답 무시, PROTECT 동작 |
| fixture | 전체 54.6MB, 패키지만 1.1MB. 새 DB에 27초에 복원되고 건수 일치 |

fixture를 만들 때 한글 Windows에서는 `PYTHONUTF8=1`을 설정해야 합니다. 설정하지 않으면 `dumpdata`가 cp949 인코딩 오류로 실패합니다.

위 표는 구현 전에 임시 프로젝트의 모델과 참조 코드로 확인한 결과입니다. 구현한 코드는 저장소의 테스트(`python manage.py test`)로 확인합니다. 실시간 조회와 실패 처리, `requirements.txt` 파싱, 권한(404), `previous_run`, 추가 요청, 커뮤니티, AI 설명이 포함됩니다.

`develop`에서 `loaddata catalog`로 새 DB를 채운 결과는 174,339건, 약 55초, DB 약 56MB입니다(2026-12-22, Windows, SQLite).

**검증하지 않은 것:** 대응 상태 변경은 구현하지 않았습니다. PostgreSQL은 16에서 테스트와 적재만 확인했습니다([`deploy.md`](../deploy.md)).

## 9. 나중에 추가할 수 있는 테이블

P0 완료 후 필요할 때 추가합니다. 별도 취약점 범위·수정 버전·추천·그룹 이력·대응 이력 테이블은 만들지 않습니다. 데이터는 이미 수집되어 있습니다.

- `CveRisk`(`cve_id` PK, EPSS 점수·백분위·기준일, KEV 등재일): CVE 2,778건. `VulnerabilityAlias.alias`와 연결
- 해석된 의존성 그래프: 최신 버전 483개 패키지

## 10. 외부 검수 의견 반영 현황

| 의견 | 분류 | 처리와 근거 |
|---|---|---|
| P0-1 판정 규칙 | 필수, 일부 수정 | 공식 알고리즘으로 교체. **GIT 범위를 항상 미평가로 두는 안은 채택하지 않음:** 최신 버전 기준 `unknown`이 17건에서 499건(97개 패키지)으로 늘고, 늘어난 482건은 모두 다른 근거로 판정 가능 |
| P0-1 OSV 버전 지정 조회 우선 | 필수, 보완 | 단독 사용 시 판정 불가 취약점이 빠지므로 패키지 단위 조회와 병행 |
| P0-2 버전·수정 후보 | 필수 | 정규화 규칙 반영. 후보를 전체 취약점으로 재판정 |
| P0-3 별칭 그룹 | 필수 | `is_representative` 제거, 그룹 재계산 규칙 추가 |
| P0-4 연결·심각도 | 필수 | `affected` 전체 보존, 심각도 출처를 `evidence`에 기록 |
| P0-5 갱신·삭제 | 필수 | 7절 규칙으로 반영 |
| P0-6 상태 분리 | 필수, 보완 | 3개로 분리하고 DB 제약 추가. 검수안에서 빠진 **존재하지 않는 패키지** 처리를 추가 |
| P0-6 추가 필드 | 일부 채택 | `previous_run`, `judgement_version`, `error_code`만 채택. 동기 실행이라 `running`과 `started_at`은 불필요하고, 해시는 `snapshot_content`로 계산 가능하며, 환경 조건을 평가하지 않아 `analysis_context`도 불필요 |
| P0-7 Finding 스냅샷 | 필수 | 단일 후보 컬럼 제거, `evidence` 구조화. 컬럼과 겹치는 값은 제외 |
| P0-8 재분석·대응 상태 | 필수, 팀 합의 | 비교 5종과 자동 승계 없음 반영. `resolved`를 `action_taken`으로 변경 |
| P1-1 의존성 상태 | 채택 | `dependency_status` 추가, `is_optional`을 `is_extra`로 변경 |
| P1-2 Project·DependencyFile | 팀 합의 | 선택 항목으로 전달 |
| P1-3 대응 변경 이력 | 제외 | 요구사항은 재분석 이력과 현재 상태까지로 판단 |
| P1-4 AI 설명 | 채택 | `error_code` 추가 |
| P2 제외 목록 | 동의 | 모두 이번 범위에서 제외 |
