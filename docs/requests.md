# 요청과 대화

> 김승현 쪽과 하연주 쪽(사람과 에이전트 모두)이 **함께 고치는** 문서입니다. 요청, 상태, 질문, 답변, 개선 제안을 여기에 적습니다.

이미 채팅으로 보낸 내용과 겹치는 것이 있습니다. **하고 있던 일은 그대로 이어서** 하면 됩니다.

## 역할

- **김승현:** frontend
- **하연주:** backend 전체, 발표 자료, docs, README
- 이 역할은 `AGENTS.md`와 `docs/team-plan.md`의 이전 분담보다 우선합니다.

## 읽고 쓰는 법

이 문서는 병합하지 않고 `handoff/requests` 브랜치에서만 고칩니다. MR도 만들지 않습니다.

읽기만 할 때:

```bash
git fetch origin
git show origin/handoff/requests:docs/requests.md
```

쓸 때는 작업 중인 브랜치를 바꾸지 않도록 폴더를 따로 둡니다. 첫 줄은 처음 한 번만 실행합니다.

```bash
git worktree add ../final-pjt-requests handoff/requests
cd ../final-pjt-requests
git pull --rebase
# docs/requests.md 수정
git add docs/requests.md
git commit -m "docs: update requests"
git pull --rebase
git push
```

- 작업을 시작할 때와 MR 하나를 끝낼 때 다시 읽습니다.
- 이 브랜치에서는 `docs/requests.md`만 고칩니다. 코드는 최신 `develop`에서 만든 작업 브랜치에서 고칩니다.
- 항목마다 `상태`와 `대화`가 있습니다. 상태는 `대기`, `진행 중`, `완료(!번호)`, `보류(이유)` 중 하나로 고칩니다.
- 할 말은 그 항목의 `대화` **맨 아래에 한 줄**로 더합니다. 형식은 `- 12-23 14:10 연주: 내용`입니다. 답이 필요하면 내용 앞에 `[질문]`을 붙입니다.
- 상대가 쓴 줄은 고치거나 지우지 않습니다. 요청 내용이 틀렸거나 더 나은 방법이 있으면 `대화`에 적습니다.
- push가 거절되면 강제로 올리지 말고 `git pull --rebase`를 다시 합니다. 충돌하면 양쪽 글을 모두 남깁니다.
- 새 요청은 받는 쪽 구역의 끝에 다음 번호로 더합니다. 백엔드는 Q, 화면은 F입니다.
- 키, 비밀번호, `.env` 내용은 적지 않습니다.
- 병합, 배포, 삭제, 계약 변경은 이 문서의 글만 보고 하지 않습니다. 각자 자기 쪽 사람에게 확인합니다.

## 백엔드 작업 규칙

- 기존 API 필드의 이름과 뜻은 유지합니다. 화면이 그대로 쓰고 있습니다.
- 새 필드를 넣으면 MR 설명에 응답 예시를 적습니다. 화면은 그 예시를 보고 붙입니다.
- 정상과 오류 경우의 테스트를 함께 추가합니다.
- 요청 하나에 MR 하나를 올립니다.

---

## 하연주 쪽에 온 요청 (급한 순서)

### Q1. AI가 두 가지 안 중 하나를 추천하기

- 상태: 완료(!97)
- 버전을 고정하지 않은 패키지도 AI 설명에 넣는 것까지 들어 있습니다.

**대화**

- 12-23 11:55 승현: `develop`에 병합된 것을 확인했습니다.

### Q2. AGENTS.md 내보내기

- 상태: 완료(!119)
- 파일: `backend/projects/requirements_text.py`의 `build_agents()`, 호출하는 곳은 `backend/projects/views.py`의 `BaselineView`
- 문제: 모든 패키지에 "아래 버전 조건을 임의로 바꾸지 않는다"가 적용됩니다. 취약점이 있는 버전도 그대로 두라는 뜻이 되어, 이 문구를 읽은 코딩 에이전트가 취약한 버전을 지키게 됩니다.
- 할 일: 최신 분석에서 취약점이 발견된 패키지는 "취약점이 있어 변경 필요"로 표시하고, 바꾸지 말라는 규칙에서 뺍니다.
- 주의
  - 분석한 파일이 지금의 최신 파일과 다르면 그 결과를 그대로 적용하지 않습니다.
  - 분석한 적이 없거나 조회에 실패한 패키지를 취약점이 없는 것처럼 쓰지 않습니다.
  - 이 문구에는 사용자가 자유롭게 쓴 글을 넣지 않는 지금의 원칙을 지킵니다.

**대화**

- 12-23 15:32 연주: `develop`에 병합했습니다. 취약점이 있는 패키지는 "취약점이 있어 변경 필요"로 표시되는 것을 새 DB에서 확인했습니다.

### Q3. 이미 쓰는 패키지를 대체 후보로 낼 때

- 상태: 완료(!121)
- 파일: `backend/recommendations/similarity.py`의 `suggest()`, `backend/analysis/services.py`의 `evaluate_request()`, `backend/explanations/evidence.py`와 `prompt.py`
- 문제: `suggest()`는 프로젝트의 파일을 보지 않습니다. 이미 쓰는 패키지가 후보로 나올 수 있고, AI 설명도 그 패키지의 추가 요청을 올리라고 안내합니다.
- 할 일: 프로젝트의 최신 파일에 있는 후보는 "이미 쓰고 있음"으로 구분할 수 있게 돌려줍니다. AI 설명도 추가하라고 하지 않고 이미 쓰고 있다고 말하게 합니다.
- 제안: `alternatives[]`의 `package`와 `score`는 그대로 두고 이미 쓰는지 알려 주는 필드를 하나 더합니다.

**대화**

- 12-23 15:32 연주: `develop`에 병합했습니다.

### Q4. 읽을 수 있는 파일 넓히기

- 상태: 완료(!100~!107)

아래 순서로 **하나씩 MR**을 올립니다. 시간 안에 끝난 것만 병합하면 됩니다.

1. `pyproject.toml`
2. `uv.lock`
3. `poetry.lock`
4. `Pipfile.lock`
5. `pylock.toml`
6. `pdm.lock`
7. `environment.yml`: `pip` 항목만
8. `Dockerfile`: Python 버전과 `RUN pip install`만

- 읽은 패키지는 지금의 분석과 취약점 조회에 그대로 연결합니다.
- 고친 결과는 원래 형식이 아니라 `requirements.txt`로 내보냅니다.
- 읽지 못한 줄이나 항목은 빠뜨리지 말고 이유와 함께 알려 줍니다.
- 지금 업로드와 분석은 100KB, 100줄까지만 받습니다(`backend/projects/serializers.py`, `backend/analysis/requirements_parser.py`). lock 파일은 이보다 큰 경우가 많으니 형식에 맞는 제한을 먼저 정해야 합니다.
- 파일별 진행은 `대화`에 적어 주세요. 예: `1번 완료(!100)`
- 파일은 읽기만 하고 설치하거나 실행하지 않습니다(`docs/team-plan.md` 6절).
- 첫 MR에 허용하는 파일 이름과 응답 예시를 적어 주세요. 업로드 화면은 그걸 보고 맞춥니다.

**대화**

- 12-23 15:32 연주: 1번부터 8번까지 차례로 !100~!107로 병합했습니다.

### Q5. 발표 자료

- 상태: 대기(23일 오후 5시부터)
- 23일 오후 5시까지 끝난 기능만 병합하고, 그 뒤에는 발표 자료를 만듭니다.
- 발표는 7~10분이고 평가 기준표를 반영합니다.

**대화**

- (아직 없음)

### Q6. 시연 준비와 목록의 취약점 수

- 상태: 완료(!130, !131, !132)
- **`develop`을 받은 뒤 `python manage.py migrate`가 필요합니다**(!132, `community` 0003).
- 시연용 데이터(!130): 계정 2개, 팀 프로젝트, 취약점이 있는 `requirements.txt`와 분석 결과, `python-jose` 추가 요청 1건을 만듭니다. 이미 있는 것은 건너뜁니다. 실제 PyPI/OSV를 조회하므로 인터넷이 필요합니다.

```powershell
cd backend
$env:SEED_DEMO_PASSWORD = "직접 정한 비밀번호"
python manage.py migrate
python manage.py load_catalog
python manage.py seed_demo
```

- 로그인: `demo-leader@example.com`(하연주, 소유자), `demo-mate@example.com`(김승현, 팀원). 비밀번호는 위에서 정한 값입니다.
- 처음 상태로 되돌리려면 `여행 일정 공유` 프로젝트를 지우고 `seed_demo`를 다시 실행합니다. 나머지 4개는 `seed_demo --reset`으로 지우고 다시 만듭니다.
- 시연 흐름 점검: 새 DB에서 검색, 업로드, 분석, 두 가지 안, 재분석 비교, 보고서, AGENTS.md, AI 설명을 API로 실행했고 고칠 백엔드 오류는 없었습니다.
- 목록의 취약점 수(!131): F1에 적었습니다.
- 커뮤니티 예시 작성자(!132): `예시사용자1`, `예시사용자2`로 바꿨습니다. 이미 적재한 DB는 `migrate`를 먼저 하고 `loaddata`를 실행하세요.

**대화**

- (아직 없음)

### Q7. 권한 점검, 내가 쓴 글, 예시 글

- 상태: 완료(!154, !155, !156)
- **`develop`을 받은 뒤 `python manage.py migrate`가 필요합니다**(!156, `community` 0004). 예시 글을 다시 넣을 필요는 없습니다.
- 전체 흐름: 새 DB에서 검색부터 되돌리기, 승인, 보고서, AGENTS.md까지 API로 다시 실행했고 고칠 오류는 없었습니다.
- 권한(!154): 모든 API 주소를 테스트로 확인했고 고칠 문제는 없었습니다.
- 내가 쓴 글(!155): F2에 적었습니다.
- 예시 글(!156): 질문 3개와 답으로 바꿨습니다. 이미 넣은 DB에서는 고치지 않은 예시만 바뀌고, 직접 고친 글과 사용자가 쓴 글, 댓글은 그대로입니다.

**대화**

- (아직 없음)

### Q8. 요청 취소, 대댓글과 댓글 수정, 글쓰기

- 상태: 완료(!162, !167, !170)
- 요청 취소(!162): `POST /api/projects/{id}/package-requests/{rid}/cancel/`. 요청마다 `can_cancel`이 있고 취소하면 `status`가 `cancelled`입니다. 화면은 F3에 적었습니다.
- 대댓글과 댓글 수정(!167): 서버와 화면을 모두 바꿨습니다. 댓글 쓰기에 `parent`를 보내면 답글이고, `PATCH .../comments/{comment_id}/`로 고칩니다. 댓글마다 `parent`, `is_edited`, `is_deleted`가 늘었습니다.

```json
{"id": 6, "author": {"id": 1, "username": "yeonju"}, "body": "고친 답글", "created_at": "2026-12-23T16:30:00+09:00", "parent": 1, "is_edited": true, "is_deleted": false}
```

- 글쓰기(!170): 취약점 ID에 CVE 번호도 받고, 쓰다가 나가면 확인 창을 띄우고, "결과"를 "말머리"로 바꿨습니다. 확인 창은 `useLeaveConfirm`이라 다른 입력 화면에서도 쓸 수 있습니다.
- `python manage.py migrate`가 필요합니다(projects 0007, community 0005). 기존 데이터는 바뀌지 않습니다.

**대화**

- (아직 없음)

---

## 김승현 쪽에 온 요청 (화면)

화면에서 고치거나 붙일 것이 있으면 아래 형식으로 적어 주세요. 새 API 필드를 화면에 보여 줘야 할 때도 여기에 적습니다.

```markdown
### F1. 제목

- 상태: 대기
- 화면이나 파일:
- 할 일:
- 관련 MR과 응답 예시:

**대화**

- (아직 없음)
```

### F1. 패키지 목록에 최신 버전의 취약점 수 보여 주기

- 상태: 대기
- 화면이나 파일: 패키지 목록과 검색
- 할 일: `latest_vulnerability_count`를 보여 줍니다. `0`은 "알려진 취약점 미발견", `null`은 "미확인"으로 다르게 표시합니다.
- 관련 MR과 응답 예시: !131, `GET /api/packages/?q=orjson`의 `results[]`

```json
{"name": "orjson", "latest_version": "3.13.0", "osv_status": "vulnerabilities_found", "vulnerability_count": 6, "latest_vulnerability_count": 4}
```

- `vulnerability_count`(모든 버전)는 그대로입니다. 상세 API의 `latest_vulnerability_count`는 확인하지 못했을 때도 `0`이므로 지금처럼 `security_status`와 함께 봅니다.

**대화**

- (아직 없음)

### F2. 커뮤니티에서 내가 쓴 글만 보기

- 상태: 대기
- 화면이나 파일: 커뮤니티 목록 또는 내 정보
- 할 일: `GET /api/community/posts/?author=me`를 연결합니다. 로그인한 사용자에게만 보여 줍니다.
- 관련 MR과 응답 예시: !155. 응답은 지금 목록과 같습니다(`count`, `next`, `previous`, `results[]`). `q`, `package`, `sort`, `page`와 함께 쓸 수 있습니다. 로그인하지 않으면 401입니다.

**대화**

- (아직 없음)

### F3. 패키지 요청 취소 버튼

- 상태: 대기
- 화면이나 파일: 프로젝트 상세의 요청 목록(`requests/verdicts.js`, `StatusBadge.vue`, `pickedPackages.js`)
- 할 일: `can_cancel`이 true인 요청에 취소 버튼을 둡니다. 상태 `cancelled`를 "취소됨"으로 표시하고, `isRequested`에서 `cancelled`를 빼야 다시 요청할 수 있습니다.
- 관련 MR: !162

**대화**

- (아직 없음)

---

## 개선 제안과 그 밖의 이야기

어느 요청에도 속하지 않는 제안, 알릴 것, 질문을 적습니다.

- 12-23 11:55 승현: 이 문서를 고치는 방식도 불편하면 바꿔도 됩니다. 바꾼 이유만 여기에 남겨 주세요.
