# 분석·패키지 영역 요청 사항

> 하연주 님과 하연주 님의 에이전트가 읽는 문서입니다. 김승현 쪽에서 `develop`을 검토하다 찾은, 하연주 님 담당 파일의 문제와 제안을 적습니다.
> 반영할지와 방법은 하연주 님이 판단합니다. 처리한 항목은 상태를 바꿔 주세요. 새 항목은 아래에 이어서 적습니다.

기준: `develop` 8e52fe7 (2026-12-22)

| 번호 | 내용 | 종류 | 상태 |
|---|---|---|---|
| R1 | 조회에 실패한 패키지가 "권고 0건"으로 보임 | 버그 | 대기 |
| R2 | 기존 취약점 때문에 새 요청이 통과하지 못함 | 제안, 합의 필요 | 대기 |
| R3 | 분석 결과 화면을 공통 스타일로 맞추기 | 제안 | 대기 |
| R4 | 패키지 상세에 "프로젝트에 추가 요청" 링크 | 제안, 김승현 작업 필요 | 대기 |
| R5 | 분석 결과 화면에 AI 설명 버튼 붙이기 | 연결 요청 | MR !25 병합 후 |
| R6 | ERD의 AIExplanation을 실제 구현에 맞추기 | 문서 | MR !25 병합 후 |
| R7 | `plans[].remaining`의 항목 형식을 계약에 적기 | 문서 | MR !25 병합 후 |

## R1. 조회에 실패한 패키지가 "권고 0건"으로 보임

- 파일: `frontend/src/views/analysis/PlanComparison.vue`의 `currentCount`(41행)와 "현재" 칸(101행)
- 이유: `currentCount`는 버전이 고정돼 있으면 `findings` 개수만 셉니다. OSV 조회에 실패하면 `findings`가 비어 0이 되고, 화면에는 "권고 0건"으로 나옵니다. 조회 실패는 취약점 없음이 아니라 미확인으로 표시하기로 했습니다(`AGENTS.md` 에이전트 작업 규칙 7).
- 제안: 항목의 `query_status`가 `success`가 아니면 0건 대신 "미확인"으로 표시합니다. 일부만 조회됐고 찾은 권고가 있으면 개수와 함께 일부 미확인임을 알립니다.
- 확인 방법: OSV 조회를 실패시킨 분석 결과에서 "현재" 칸이 "미확인"인지 봅니다.

## R2. 기존 취약점 때문에 새 요청이 통과하지 못함

- 파일: `backend/analysis/services.py`의 `evaluate_request()`(220~232행)
- 재현: `djangorestframework==3.16.1`, `requests==2.32.3`이 있는 프로젝트에서 `flask==3.1.2`를 요청하면 이유에 `flask` 외에 `djangorestframework`와 `requests`의 `VULNERABLE`도 들어갑니다.
- 이유: 추가 후 조합 전체의 취약점을 모두 판정에 넣습니다. 그래서 기존 파일에 취약점이 하나라도 있으면 문제없는 패키지를 요청해도 `pass`가 나올 수 없습니다.
- 제안: 요청 전부터 있던 취약점은 별도 필드(예: `existing_reasons`)로 돌려주고, 요청으로 새로 생긴 것만 `verdict`에 반영합니다. 요청 때문에 기존 패키지의 버전이 바뀌어 생긴 취약점은 새로 생긴 것으로 봅니다.
- 주의: 아직 확정하지 않은 제안입니다. 5절 계약에서 `VULNERABLE`은 "추가 후 조합에 알려진 취약점이 남음"이므로, 필드 추가와 함께 이 뜻을 바꾸는 데 두 사람의 합의가 필요합니다. 합의하면 승인 화면은 김승현이 맞춥니다.

## R3. 분석 결과 화면을 공통 스타일로 맞추기

- 파일: `frontend/src/views/analysis/AnalysisDetailView.vue`, `PlanComparison.vue`
- 이유: 버튼 모양을 화면 안의 `<style scoped>`에서 따로 정의하고 있어, 공통 스타일의 색이나 크기를 바꿔도 이 화면만 다르게 보일 수 있습니다.
- 제안: 버튼은 `frontend/src/assets`의 공통 `btn` 클래스를 쓰고, 제목 구성도 다른 화면과 맞춥니다.

## R4. 패키지 상세에 "프로젝트에 추가 요청" 링크

- 파일: `frontend/src/views/packages/PackageDetailView.vue`
- 이유: 패키지를 찾아본 뒤 추가 요청을 하려면 프로젝트 화면으로 가서 이름을 다시 입력해야 합니다.
- 제안: 상세 화면에서 추가 요청으로 바로 가는 링크를 둡니다.
- 주의: 요청 양식은 아직 패키지 이름을 넘겨받지 못합니다. 넣기로 하면 김승현이 먼저 양식을 고치고 주소 형식을 알립니다.

## R5. 분석 결과 화면에 AI 설명 버튼 붙이기

- 먼저 MR !25(AI 설명)가 병합돼야 합니다. `AiExplanation.vue`는 그 MR에 들어 있습니다.
- 파일: `frontend/src/views/analysis/AnalysisDetailView.vue`
- 할 일: 컴포넌트를 불러와 분석 결과가 있을 때만 보이는 영역에 넣습니다.

```vue
import AiExplanation from '@/components/AiExplanation.vue'

<AiExplanation :key="run.id" target="analysis" :target-id="run.id" />
```

- 이유: AI 설명은 추가 요청 화면에만 붙어 있습니다. `:key`가 없으면 다시 분석해 다른 결과로 이동했을 때 이전 설명이 남습니다.
- 확인 방법: 서버에서 AI 설명을 켜면 "쉬운 설명 보기" 버튼이 나오고, 켜지 않으면 아무것도 보이지 않습니다. 설명은 판정을 바꾸지 않습니다.

## R6. ERD의 AIExplanation을 실제 구현에 맞추기

- 먼저 MR !25가 병합돼야 합니다.
- 파일: `docs/design/data-model-erd.md`의 관계도(70행), 필드(215~223행), 설명(481행)
- 이유: ERD는 `Finding`마다 설명을 다는 구조지만, 구현은 `explanations` 앱에서 분석 결과나 추가 요청 하나를 통째로 설명합니다.
- 할 일: `finding` FK와 `Finding`과의 관계를 빼고, `backend/explanations/models.py`에 맞춰 `user` FK(SET_NULL, null 허용)와 `evidence_key`를 넣습니다. 분석 결과나 추가 요청을 가리키는 FK는 없습니다. `evidence_key`는 프롬프트 버전, 모델, 근거의 SHA-256이며, 요청 중이거나 성공한 행 사이에서만 유일합니다.

## R7. `plans[].remaining`의 항목 형식을 계약에 적기

- 먼저 MR !25가 병합돼야 합니다. 그 MR도 `docs/team-plan.md`를 고치므로 충돌을 피하기 위해서입니다.
- 파일: `docs/team-plan.md` 5절 "두 가지 안 JSON"
- 이유: 예시의 `remaining`이 빈 목록뿐이라 항목의 형식을 알 수 없습니다. 화면과 AI 설명이 이 값을 읽습니다.
- 할 일: `backend/analysis/resolver.py`가 실제로 돌려주는 형식을 예시로 적습니다. `judgement`는 `affected`나 `unknown`입니다.

```json
{"package": "idna", "version": "2.7", "judgement": "affected", "evidence_ids": ["GHSA-65pc-fj4g-8rjx"]}
```

## 확인했지만 요청하지 않는 것

- 대체 패키지 후보가 비어 있던 문제: 카탈로그를 적재한 DB에서 `python-jose`를 조회하면 `pyjwt`, `joserfc`, `jwcrypto`가 나옵니다.
- 화면 요청이 15초에 끊기던 문제: 분석과 추가 요청은 120초, 대체 패키지는 60초로 늘어나 있습니다.
- `snapshot_content`에 URL 비밀번호가 남던 문제: 업로드 단계에서 `mask_url_credentials()`로 먼저 가립니다.
