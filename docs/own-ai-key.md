# 본인 AI 키 (데이터 흐름)

(2026-12-23)

사용자는 내 정보 화면에서 OpenAI, Claude(Anthropic), Gemini 키를 넣고 바꾸고 지운다. 키가 없으면 지금처럼 GMS와 하루 50회를 쓴다.

## 키를 두는 곳과 보내는 곳

1. 브라우저의 `sessionStorage`(그 탭에만). 로그아웃, 로그인 만료, 탭 닫기에 지워진다. 화면에는 끝 4자리만 보인다.
2. AI를 부르는 요청(설명, 프로젝트 제안과 추천, 패키지 추천, 버전 추천, 연결 확인)에만 `X-AI-Provider`, `X-AI-Model`, `X-AI-Key` 헤더로 우리 서버에 보낸다. 배포 환경은 HTTPS다.
3. 서버는 미들웨어(`explanations/own_key.py`)에서 헤더를 꺼내 요청 정보에서 지우고, 그 요청을 처리하는 동안에만 메모리에 둔다.
4. 서버가 회사의 고정된 주소로 보낸다. 사용자가 주소를 적을 수 없고, 다른 곳으로의 이동(redirect)은 따르지 않는다.

| 회사 | 주소 | 키를 싣는 헤더 |
| --- | --- | --- |
| OpenAI | `https://api.openai.com/v1/chat/completions` | `Authorization: Bearer` |
| Claude | `https://api.anthropic.com/v1/messages` | `x-api-key` |
| Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` | `Authorization: Bearer` |

DB, 로그, 오류 메시지, 응답에는 키를 남기지 않는다(`explanations/tests_own_key.py`). DB에는 호출 기록에 "본인 키였는지"만 남는다.

## 같은 점과 다른 점

- AI에 보내는 근거와 답을 검사하는 규칙은 GMS와 같다. 바뀌는 것은 부르는 곳뿐이다.
- 하루 한도(사용자 50회, 전체 500회)에서 빼지 않는다. 남용을 막기 위해 계정마다 1분에 10번까지만 부른다(연결 확인도 1분에 10번).
- 저장한 답은 회사와 모델이 같고 근거가 같을 때만 다시 쓴다.
- "연결 확인"은 모델 정보를 읽는 요청이라 비용이 들지 않는다. 그래서 잔액 부족은 실제로 AI를 쓸 때 알 수 있다.
- `AI_EXPLANATION_ENABLED`를 끄면 본인 키도 쓰지 않는다.

## 모델

2026-12-23에 공식 문서에서 확인했다. 바꿀 때는 `explanations/providers.py`와 `frontend/src/api/aiKey.js`를 함께 고친다.

- https://developers.openai.com/api/docs/models
- https://platform.claude.com/docs/en/models/overview
- https://ai.google.dev/gemini-api/docs/models

실제 키로 하는 확인은 아직 하지 않았다. 테스트는 가짜 응답을 쓴다.
