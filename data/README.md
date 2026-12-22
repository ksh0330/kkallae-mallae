# 공개 데이터 수집 (F1204)

PyPI·OSV의 실제 공개 데이터로 만든 패키지·버전·의존성·취약점 데이터셋과 재실행 가능한 수집 스크립트입니다.
수집 기준 시점은 **2026-12-22 00:29~07:19 UTC**이며(기존 645개는 00:29~00:55, 추가분은 07:00~07:19), 레코드별 시점은 `collected_at`에 있습니다.

## 명세서 데이터 요구사항 대응

| 요구사항 (F1204) | 대응 |
|---|---|
| 실제 핵심 데이터 500개 이상 | 서로 다른 PyPI 프로젝트 1,213개. 버전·취약점은 이 개수에 넣지 않음 |
| 출처·수집 방법 정리, 무료 여부 확인 | `metadata/sources.json`, 모두 키 없이 무료 호출 확인 |
| 데이터별 이용 허락 조건 확인 | `metadata/sources.json`. Top PyPI Packages·EPSS는 라이선스 명시를 찾지 못함 |
| fixture 저장 방법 계획 | `backend/packages/fixtures/catalog.json.gz`. 아래 "Django fixture" 참고 |

## 수집 결과

| 항목 | 결과 |
|---|---|
| 대상 / 성공 / 고유 패키지 | 1,213 / 1,213 / 1,213 |
| 패키지 버전 | 126,406 (상세 조회 4,770) |
| 선언된 의존성 관계 | 220,090 (이 중 115,231건이 extras가 많은 apache-airflow) |
| OSV 레코드 | 6,172 (활성 5,961 / 철회 211) |
| 별칭(CVE·GHSA·PYSEC)을 묶은 활성 취약점 | 3,170 |
| 취약점이 확인된 패키지 / 미발견 / 조회 실패 | 426 / 787 / 0 |
| 패키지-취약점 연결 | 6,284 (활성 6,072) |
| 수정 버전 | 2,130종 중 2,072종 PyPI 존재 확인, 58종 PyPI에 없음 |
| 의존성 그래프(deps.dev, 최신 버전) | 935개 패키지, 직접 2,380 / 전이 4,923. 278개는 미제공 |
| CVE 위험 지표 | CVE 3,103개 중 EPSS 3,077개, KEV 등재 13개 |

검증 결과 원본은 `metadata/validation_report.json`입니다.

### 대상 선정

- 다운로드 상위 1,000개 + 분야별 보강 13개 + OSV 취약점이 보고된 그다음 순위 패키지 200개 = 1,213개
- 처음에는 상위 400개(전체 645개)였고, 대체 패키지 추천 범위를 넓히려고 1,000개로 늘렸습니다. 규모별 비교와 한계는 `docs/data-research/catalog-expansion.md`에 있습니다.
- `collection_metadata.json`의 PyPI·OSV 실행 기록이 2,469개인 것은 규모를 비교하려고 상위 2,000개까지 시험 수집했기 때문입니다. 최종 데이터에는 1,213개만 있습니다.
- 분야별 목록은 `collect_targets.py`의 `CATEGORY_SEEDS`에 팀이 정한 기준이며 외부 출처의 분류가 아닙니다.
- 악성 패키지(MAL-) 레코드만 있는 이름은 선정 근거로 쓰지 않았습니다. 대부분 PyPI에서 삭제된 패키지이기 때문입니다.

## 실행

`backend/requirements.txt`의 `requests`, `packaging`만 사용합니다. 저장소 루트에서 순서대로 실행합니다.

```bash
python data/scripts/collect_targets.py         # 대상 선정
python data/scripts/collect_pypi.py            # 패키지 (약 7분)
python data/scripts/collect_osv.py             # 취약점 (약 20초)
python data/scripts/collect_fixed_versions.py  # 취약점 관련 버전 (약 20분)
python data/scripts/normalize_data.py          # 정제 (약 40초, 네트워크 미사용)
python data/scripts/validate_data.py           # 검증 (실패 시 종료 코드 1)
python data/scripts/collect_optional.py        # 선택: 인기도, EPSS·KEV, deps.dev
python data/scripts/validate_data.py           # 선택 데이터 포함 최종 검증
```

- 원본 캐시(`raw/`)가 있으면 다시 요청하지 않고, 실패한 요청만 재시도합니다. 중단해도 이어서 실행됩니다.
- PyPI 권고에 따라 직렬로 초당 약 3회 요청합니다. 병렬로 바꾸지 마세요.
- **전체 갱신:** `collect_*.py`에 `--refresh`를 붙여 위 순서대로 실행합니다. 대상 선정도 바뀔 수 있습니다.
- **그래프 미제공분만 재조회:** `collect_optional.py graphs --retry-missing`

## 파일

| `processed/` 파일 | 레코드 단위 | 키 |
|---|---|---|
| `package_targets.json` | 수집 대상 | `normalized_name` |
| `packages.json` | 패키지(최신 버전 메타데이터) | `normalized_name` |
| `package_versions.json` | 릴리스 버전 | `package` + `version` |
| `dependencies.json` | 버전별 `requires_dist` 선언 1건 | `package` + `version` + `requirement` |
| `vulnerabilities.json` | OSV 레코드 | `osv_id` |
| `package_vulnerabilities.json` | 패키지-취약점 연결 | `package` + `osv_id` |
| `vulnerability_query_status.json` | 패키지별 조회 상태 | `package` |
| `fixed_version_metadata.json` | OSV 수정 버전과 PyPI 존재 여부 | `package` + `fixed_version` |
| `package_popularity.json` (선택) | 월간 다운로드 순위 | `package` |
| `dependency_graphs.json` (선택) | 최신 버전의 해석된 그래프 | `package` + `version` |
| `vulnerability_risk_metadata.json` (선택) | CVE별 EPSS·KEV | `cve_id` |

`metadata/`: 출처(`sources`), 실행 기록(`collection_metadata`), 미해결 실패(`collection_errors`), 검증 결과(`validation_report`)

`raw/`는 Git에서 제외합니다(약 300MB). 재수집할 수 있고, 원본에 작성자 이메일과 재배포 조건이 제각각인 설명문이 들어 있습니다.

### 필드 해석 시 주의

- **영향 범위:** `vulnerabilities.affected`는 OSV 원문 구조입니다. `package_vulnerabilities.affected_indexes`가 해당 패키지의 위치를 가리킵니다.
- **`introduced` / `fixed` 요약 필드:** 여러 범위의 값을 모은 목록이라 짝 정보가 없습니다. 영향 판정에는 반드시 `affected`의 `ranges`·`versions`를 사용하세요. GIT 범위의 커밋 해시는 요약에서 제외했습니다.
- **취약점 개수:** 같은 취약점이 GHSA와 PYSEC으로 따로 등록됩니다. 개수를 셀 때는 `alias_group_id`를 사용하세요.
- **조회 상태:** `vulnerabilities_found` / `no_known_vulnerabilities` / `query_failed` / `not_queried`. 미발견은 안전 보증이 아닙니다.
- **`requires_dist_status: not_provided`:** PyPI가 null을 준 경우로, 의존성이 없는 것인지 메타데이터가 없는 것인지 구분되지 않습니다.
- **`not_fetched`:** 상세 API를 호출하지 않은 과거 버전입니다. 의존성만 미확인이고 날짜·Python 버전·Yanked 정보는 있습니다.
- **의존성의 출처:** `package_versions`의 `detail_source_url`, `detail_collected_at`을 `package`+`version`으로 참조합니다.
- **수정 버전:** 해당 취약점의 수정 정보일 뿐이며, 다른 취약점이 없거나 호환된다는 뜻이 아닙니다.
- **`dependencies` 와 `dependency_graphs`:** 앞은 선언, 뒤는 deps.dev가 해석한 결과입니다. 실제 설치 결과는 환경에 따라 다릅니다.
- **KEV `not_listed`:** 악용 사례가 없다는 뜻이 아니라 목록에 없다는 뜻입니다.

## 한계

- 전체 PyPI가 아니라 인기·취약 패키지 위주의 표본이므로 취약 비율을 PyPI 전체로 일반화할 수 없습니다.
- 모든 과거 버전의 의존성을 수집하지 않았습니다. 수정 버전, 수정 직전·최고 영향 버전, 최신 버전만 있습니다.
- 활성 연결 중 299건은 OSV에 수정 버전이 없고, 취약점 1,112건은 CVSS가 없습니다. 추정으로 채우지 않았습니다.
- PEP 440으로 해석되지 않는 버전 109건은 원문을 보존하고 `pep440_valid: false`로 표시했습니다.
- PyPI의 `releases` 응답과 deps.dev `GetDependencies`는 사용 중단이 예고되어 이후 교체가 필요합니다.
- GitHub 유지보수 지표와 NVD는 수집하지 않았습니다(사유는 `sources.json`).

## Django fixture

`backend/packages/fixtures/catalog.json.gz`(8.6MB)에 수집한 패키지·버전·의존성·취약점이 모두 들어 있습니다.
`processed/` 없이도 새 DB를 채울 수 있습니다. `backend/`에서 실행합니다.

```bash
python manage.py migrate
python manage.py loaddata catalog   # 약 1분
```

- **비어 있는 DB에만** 사용하세요. 내부 번호(pk)를 그대로 복원하므로 이미 데이터가 있으면 덮어쓰거나 실패할 수 있습니다.
  기존 DB를 갱신할 때는 `import_security_data`를 사용합니다.
  패키지 645개가 있던 DB의 복사본에서 실행해 1,213개로 늘고 계정과 프로젝트가 그대로 남는 것을 확인했습니다.
- 의존성은 최신 버전의 선언만 있습니다.
- 계정, 프로젝트, 분석 이력은 넣지 않습니다.

다시 만들 때는 새 DB에 `import_security_data`로 적재한 뒤 실행합니다. 한글 Windows에서는 `PYTHONUTF8=1`이 필요합니다.

```bash
python manage.py dumpdata packages vulnerabilities -o packages/fixtures/catalog.json.gz
```

## 출처 표기

PyPI · OSV.dev(GitHub Advisory Database CC-BY 4.0, PyPI Advisory Database CC-BY 4.0, OpenSSF Malicious Packages Apache-2.0,
OSS-Fuzz CC-BY 4.0) · Top PyPI Packages(hugovk) · deps.dev(CC-BY 4.0) · FIRST EPSS · CISA KEV(CC0 1.0).
원본의 필드 구조를 정규화·변경했습니다.
