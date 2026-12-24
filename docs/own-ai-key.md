# 본인 AI 키 (데이터 흐름)

(2026-12-24)

사용자는 내 정보 화면에서 GMS, OpenAI, Claude(Anthropic), Gemini 키를 넣고 바꾸고 지운다. 회사와 모델은 목록에서 고른다. 키가 없으면 서버의 GMS 키로 하루 50회까지 쓴다. 배포 사이트(https://kkallae-mallae.netlify.app)에는 서버 키가 없어 본인 키를 등록해야 AI를 쓸 수 있다.

## 키를 두는 곳과 보내는 곳

1. 브라우저의 `sessionStorage`(그 탭에만)에 주인(사용자 id), 연결을 확인했는지와 함께 둔다. 로그아웃, 로그인 만료, 탭 닫기에 지워진다. 화면에는 끝 4자리만 보인다.
2. AI를 부르는 요청(설명, 프로젝트 제안과 추천, 패키지 추천, 버전 추천, 연결 확인)에만 `X-AI-Provider`, `X-AI-Model`, `X-AI-Key` 헤더로 우리 서버에 보낸다. 화면과 서버 주소가 모두 HTTPS일 때만 보내고, 서버도 HTTPS가 아니면 받지 않는다(`AI_KEY_HTTPS`). 이 컴퓨터 안(`localhost`, `127.0.0.1`, `[::1]`)은 HTTP도 된다.
3. 서버는 미들웨어(`explanations/own_key.py`)에서 헤더를 꺼내 요청 정보에서 지우고, 그 요청을 처리하는 동안에만 메모리에 둔다.
4. 서버가 회사의 고정된 주소로 보낸다. 사용자가 주소를 적을 수 없고, 다른 곳으로의 이동(redirect)은 따르지 않는다.

| 회사 | 주소 | 키를 싣는 헤더 |
| --- | --- | --- |
| GMS | `https://gms.ssafy.io/gmsapi/api.openai.com/v1/chat/completions` | `Authorization: Bearer` |
| OpenAI | `https://api.openai.com/v1/chat/completions` | `Authorization: Bearer` |
| Claude | `https://api.anthropic.com/v1/messages` | `x-api-key` |
| Gemini | `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` | `Authorization: Bearer` |

DB, 로그, 오류 메시지, 응답에는 키를 남기지 않는다(`explanations/tests_own_key.py`). DB에는 호출 기록에 "본인 키였는지"와 아래의 사용 기록만 남는다.

사용 기록(`OwnKeyUsage`)은 사용자, 날짜(한국 시간), 회사, 모델, 횟수, 토큰 수다. 키와 질문, 답은 넣지 않는다.

- 횟수는 회사로 보낸 요청 수다. 실패한 것과 형식이 틀려 다시 물은 것도 센다. "연결 확인"과 저장된 답을 다시 본 것은 세지 않는다.
- 토큰 수는 응답에 있을 때만 더한다. 한 번도 없었으면 "알 수 없음"으로 보인다.
- `/api/ai/usage/`의 `own_key`로 본인에게만 주고, 내 AI 키 칸에 최근 7일을 표로 보여 준다.

개발 모드(`DJANGO_DEBUG=True`)의 오류 화면도 같다.

- Django는 개발 모드에서 `sensitive_variables`를 무시하므로, `config/debug.py`의 규칙으로 항상 가린다.
- AI를 부르다 예상하지 못한 오류가 나면 종류만 로그에 남기고 원본 오류는 버린다. 원본에는 키가 든 헤더가 남아 있을 수 있다. 서버의 GMS 키도 같은 방법으로 가린다.
- 키 헤더를 꺼내는 미들웨어는 다른 미들웨어가 헤더를 복사하기 전에 맨 앞에서 실행한다.

## 키의 주인

같은 브라우저를 여러 사람이 쓰거나 탭을 여러 개 열어도, 키는 등록한 사람의 요청에만 실린다.

- 로그인한 사람의 id는 토큰과 짝지어 `localStorage`에 둔다(`frontend/src/api/session.js`). 모든 탭이 같은 값을 읽는다.
- AI 호출과 "연결 확인"은 보내기 직전에 키의 주인과 지금 로그인한 사람을 비교한다. 다르면 키를 지우고, 하루 횟수를 대신 쓰지 않고 요청을 멈춘 뒤 이유를 알린다.

| 다른 탭에서 한 일 | 이 탭 |
| --- | --- |
| 로그아웃 | 키를 지우고 로그아웃한다 |
| 다른 사람이 로그인 | 키를 지우고 화면을 새로 연다 |
| 비밀번호 변경 | 키를 그대로 쓴다. 표시도 "내 키"로 같다 |

## 저장할 때

앞뒤 빈칸을 지우고 연결을 먼저 확인한다.

| 확인 결과 | 저장 |
| --- | --- |
| 연결됨 | 저장한다 |
| 키가 틀리거나 고른 모델을 쓸 수 없음 | 저장하지 않는다. 쓰던 키가 있으면 그대로 둔다 |
| 1분에 10번 넘게 확인함 | 저장하지 않는다 |
| 통신 문제, 회사의 사용 한도, AI 기능이 꺼짐 | "아직 확인하지 않은 키"로 표시하고 저장한다 |

## 같은 점과 다른 점

- AI에 보내는 근거와 답을 검사하는 규칙은 GMS와 같다. 바뀌는 것은 부르는 곳뿐이다.
- 하루 한도(사용자 50회, 전체 500회)에서 빼지 않는다. 남용을 막기 위해 계정마다 1분에 10번까지만 부른다(연결 확인도 1분에 10번).
- 저장한 답은 회사와 모델이 같고 근거가 같을 때만 다시 쓴다.
- "연결 확인"은 모델 정보를 읽는 요청이라 비용이 들지 않는다. GMS만 그런 주소가 없어 아주 짧은 질문을 한 번 보내고, 사용량이 조금 든다. 다른 회사의 잔액 부족은 실제로 AI를 쓸 때 알 수 있다.
- 서버에 GMS 키가 없어도 본인 키가 있으면 AI를 쓸 수 있다. `/api/ai/status/`와 `/api/ai/usage/`의 `own_key_enabled`가 `true`인지 보고 화면이 정한다.
- `AI_EXPLANATION_ENABLED`를 끄면 본인 키도 쓰지 않는다. AI 호출과 "연결 확인" 모두 외부로 요청을 보내지 않고 `AI_DISABLED`로 답한다.

## 모델

OpenAI, Claude, Gemini는 2026-12-23에 공식 문서에서 확인했다. 바꿀 때는 `explanations/providers.py`와 `frontend/src/api/aiKey.js`를 함께 고친다.

- https://developers.openai.com/api/docs/models
- https://platform.claude.com/docs/en/models/overview
- https://ai.google.dev/gemini-api/docs/models

GMS는 2026-12-24에 직접 호출해 답이 온 모델(`gpt-6-luna`, `gpt-6-sol`, `gpt-6.1-sol`, `gpt-6-astra`)만 넣었다.

OpenAI, Claude, Gemini는 실제 키로 아직 확인하지 않았다. 테스트는 가짜 키와 가짜 응답을 쓴다(서버 `python manage.py test explanations`, 화면 `npm test`).
