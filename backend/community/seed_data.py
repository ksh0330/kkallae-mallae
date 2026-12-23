"""seed_community가 넣는 시연용 글. 버전과 취약점 번호는 저장소의 카탈로그(PyPI, OSV)에서 확인한 값만 쓴다.
작성자와 사연은 모두 지어낸 것이며 실제 인물이나 회사와 관계없다.

작성자와 작성 시각(at, 댓글의 지난 분)이 글과 댓글을 알아보는 값이다. 다시 실행하면 그 자리의 내용을 여기 적은 것으로 바꾼다.
"""

# (이메일의 번호, 사용자 이름)
USERS = [
    (1, '금요일배포러'),
    (2, '버전고정광신도'),
    (3, 'venv전도사'),
    (4, '휠없어서걸어감'),
    (5, '락파일덕후'),
    (6, '뉴비살려줘'),
    (7, '의존성분리수거'),
    (8, '터미널냥냥'),
    (9, '최신아니면안씀'),
    (10, 'CVE탐지견'),
    (11, '밤샘하는수달'), (12, '백엔드3년차'), (13, '엑셀탈출기'), (14, '서버실막내'), (15, '캡스톤팀장'),
    (16, '모델깎는노인'), (17, '플라스크한잔'), (18, '테스트먼저'), (19, '마흔에파이썬'), (20, '첫기여준비중'),
]

# 글은 쓰지 않고 좋아요만 누르는 계정. 이메일 번호는 101부터이다.
LURKERS = [
    '눈팅만3년', '컴파일되면퇴근', '세미콜론어디감', '빌드도는중커피', '내PC에선됨', '커밋메시지ㅇㅇ', '캐시탓하는중',
    'import못함', '탭vs스페이스', '포트8000점유중', '주석은미래의나', '테스트는마음속', '머지충돌났어요', '에러복붙마스터',
    '환경변수실종', 'rm하고후회', '리드미안읽음', 'Any타입애호가', '금요일배포금지', 'pip또너야',
]

# 말투: 1 무뚝뚝한 반말, 2 단호한 설교체, 3 친절한 존댓말, 4 디시풍 음슴체, 5 차분한 정리, 6 울먹이는 초보,
# 7 청소에 진심, 8 냥체가 섞인 능청, 9 도발하는 반말, 10 근엄한 말투,
# 11 지친 대학원생, 12 담백한 실무자, 13 공손한 비개발 직장인, 14 배우는 중인 인프라 신입, 15 하소연 많은 학생 팀장,
# 16 옛날 장인, 17 느긋한 Flask 애호가, 18 꼼꼼한 테스트 담당, 19 솔직한 늦깎이, 20 들뜬 오픈소스 입문자.
# extra_likes는 LURKERS 앞에서부터 그 수만큼 더 누른다.
# 글: at은 12월의 (일, 시, 분, 한국 시간), views는 조회 수, likes는 좋아요를 누른 계정 번호.
# comments의 항목은 (작성자, 내용, 글을 쓴 뒤 지난 분, 대댓글 목록)이다.
POSTS = [
    {
        'author': 1, 'outcome': 'conflict', 'at': (2, 21, 14), 'views': 143, 'likes': [2, 3, 5],
        'python_version': '3.11.9', 'package': 'urllib3', 'package_version': '1.20',
        'legacy_title': 'requests가 있는 프로젝트에 urllib3 1.20을 고정하면 왜 같이 설치가 안 되나요?',
        'title': 'requests 있는데 urllib3 1.20 박으니까 설치 안 됨. 왜임',
        'body': '옛날 코드 맞추려고 requirements.txt에 urllib3==1.20 넣으려는 중. requests==2.31.0은 이미 쓰고 있음.\n\n'
                '추가 요청 올려보니 Python 3.11.9 기준 Windows, macOS, Linux 전부 같이 깔리는 버전이 없다고 뜸. '
                '둘 다 PyPI에 멀쩡히 있는 버전인데 왜 안 됨? 둘 중 뭘 바꿔야 함?',
        'comments': [
            (2, 'requests 2.31.0은 urllib3 1.21.1 이상 3 미만만 받습니다. 1.20은 그 범위 밖이라 pip도 두 개를 같이 못 깝니다.\n\n'
                'requests를 내릴 생각 말고 urllib3 고정을 푸십시오. 1.20에는 알려진 취약점도 여러 개 있습니다. '
                '1.x에서 2.x로 올리면 코드를 고쳐야 할 수 있으니 테스트는 꼭 돌리고요.', 25, [
                    (1, '1.20 꼭 써야 하는 코드 찾아봤는데 없었음ㅋㅋ 뺌.', 48),
                ]),
        ],
    },
    {
        'author': 2, 'outcome': 'security', 'at': (3, 10, 5), 'views': 231, 'likes': [1, 3, 4, 6, 8],
        'package': 'python-jose', 'package_version': '3.3.0',
        'legacy_title': 'python-jose 3.3.0에서 취약점이 나오는데, 버전만 올리면 되나요?',
        'title': 'python-jose 3.3.0 취약점, 버전만 올리면 끝입니까',
        'body': 'FastAPI 로그인에서 python-jose==3.3.0으로 JWT를 만들고 있습니다. 추가 요청을 올렸더니 "확인 필요"가 떴고, '
                '이유에 GHSA-6c5p-j8vq-pqhj와 GHSA-cjwg-qfpm-7377이 있더군요.\n\n'
                '3.4.0 이상으로 올리면 해결입니까, PyJWT로 갈아타는 게 낫습니까? 토큰은 HS256 서명과 확인만 씁니다. 고정은 그 다음에 하겠습니다.',
        'comments': [
            (1, '그 두 개는 3.4.0에서 고쳐짐. 근데 3.5.0에도 GHSA-3qf3-8w2g-rqmx 남아 있고, '
                '같이 깔리는 ecdsa에는 고친 버전이 아예 없는 GHSA-wj6h-64fc-37mp 있음.\n\n'
                'HS256만 쓰면 PyJWT로 가는 것도 방법. 바꿀 때 algorithms 꼭 적어라.\n'
                '```python\njwt.decode(token, key, algorithms=["HS256"])\n```', 12, [
                    (2, '암호화 토큰(JWE)은 안 쓰니 갈아타도 되겠군요.', 30),
                    (1, 'ㅇㅇ. JWE 쓰면 PyJWT는 지원 안 하니까 딴 거 찾아야 됨.', 41),
                    (2, '바꾸고 로그인 테스트 통과했습니다. 이제 버전을 박으러 갑니다.', 190),
                ]),
            (7, '갈아탔으면 requirements.txt에서 python-jose 줄도 버리세요. 안 버리면 ecdsa가 계속 따라옵니다. 분리수거는 끝까지.', 240, []),
        ],
    },
    {
        'author': 3, 'outcome': 'question', 'at': (4, 9, 40), 'views': 188, 'likes': [6], 'extra_likes': 11,
        'platforms': ['windows'],
        'title': '[자주 묻는 것] PowerShell에서 activate가 막힐 때 (저도 처음엔 당황했어요)',
        'body': 'python -m venv .venv까지는 됐는데 .venv\\Scripts\\Activate.ps1에서 "이 시스템에서 스크립트를 실행할 수 없으므로"가 뜨는 분들!\n\n'
                '가상 환경을 잘못 만든 게 아니에요. 왜 그런지 아시는 분이 댓글로 붙여 주시면 본문에 모아 둘게요.',
        'comments': [
            (8, 'PowerShell 실행 정책 때문이다냥. 파이썬 공식 문서에도 있는 방법이고, 지금 사용자한테만 풀면 됨.\n'
                '```powershell\nSet-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser\n```\n'
                '학교나 회사 PC라 정책 못 바꾸면 activate 안 하고 .venv\\Scripts\\python.exe를 직접 부르면 된다냥.', 8, [
                    (3, '바로 해결이네요. activate를 안 해도 된다는 것도 같이 적어 둘게요. 고마워요!', 19),
                ]),
        ],
    },
    {
        'author': 8, 'outcome': 'info', 'at': (5, 23, 2), 'views': 97, 'likes': [3, 6], 'extra_likes': 12,
        'title': 'pip이라고 치지 말고 python -m pip이라고 쳐라냥',
        'body': '파이썬 여러 개 깔린 PC에서는 pip이 내가 돌리는 python이 아니라 딴 집 pip일 수 있다냥.\n\n'
                '```powershell\npython -m pip install requests\npython -c "import sys; print(sys.executable)"\n```\n\n'
                '이러면 지금 그 python에 깔리고, 둘째 줄로 걔가 어디 사는지도 알 수 있음. 이상.',
        'comments': [],
    },
    {
        'author': 6, 'outcome': 'question', 'at': (6, 14, 27), 'views': 312, 'likes': [1, 3, 8], 'extra_likes': 20,
        'title': '분명 설치 성공했는데 ModuleNotFoundError ㅠㅠ 저 뭐 잘못했나요',
        'body': 'pip install 성공했다고 초록 글씨까지 봤는데 실행하면 이래요 ㅠㅠ\n\n'
                '```\nModuleNotFoundError: No module named \'requests\'\n```\n\n'
                'VS Code에서 실행 버튼 눌러서 돌리고 있어요. 세 시간째예요. 살려주세요.',
        'comments': [
            (3, '진정하세요, 다들 한 번씩 겪어요. 설치한 python이랑 실행하는 python이 다를 가능성이 커요. 코드 맨 위에 이 두 줄 넣고 돌려 보세요.\n'
                '```python\nimport sys\nprint(sys.executable)\n```', 6, [
                    (6, 'C:\\Users 밑에 있는 파이썬이 나와요. 저는 .venv에 깔았는데요??', 15),
                    (3, '범인 찾았네요. VS Code가 .venv를 안 쓰고 있어요. 명령 팔레트에서 Python: Select Interpreter 누르고 .venv를 골라 주세요.', 22),
                    (6, '돼요!!! 터미널도 새로 열어야 하나요?', 29),
                    (3, '네, 새로 연 터미널부터 그 환경이 적용돼요.', 33),
                    (6, '세 시간이 30분 만에... 선생님 평생 따르겠습니다.', 40),
                ]),
            (8, '설치 이름이랑 import 이름 다른 애들도 있으니 조심해라냥. pillow는 import PIL, pyyaml은 import yaml.', 75, []),
        ],
    },
    {
        'author': 7, 'outcome': 'info', 'at': (7, 11, 50), 'views': 164, 'likes': [1, 2, 4, 5], 'extra_likes': 14,
        'title': '설치 이름 ≠ import 이름 모음 (이름표 정리했습니다)',
        'body': '맨날 헷갈려서 한 번에 정리합니다. 왼쪽이 pip install 할 때, 오른쪽이 코드에서 import 할 때.\n\n'
                '```\nbeautifulsoup4        bs4\npillow                PIL\npyyaml                yaml\npyjwt                 jwt\n'
                'python-dotenv         dotenv\ndjangorestframework   rest_framework\ndjango-cors-headers   corsheaders\nopencv-python         cv2\n```\n\n'
                'import 이름 그대로 설치하면 엉뚱한 패키지가 깔릴 수 있습니다. 잘못 깐 건 바로 버리세요.',
        'comments': [
            (6, 'pip install jwt 해놓고 왜 안 되지 했는데 범인이 저였네요...', 130, [
                (7, '괜찮습니다. jwt는 수거해 가시고(pip uninstall jwt) pyjwt를 들이세요.', 141),
            ]),
        ],
    },
    {
        'author': 4, 'outcome': 'conflict', 'at': (8, 22, 18), 'views': 256, 'likes': [3, 5, 6],
        'python_version': '3.12', 'package': 'pyyaml', 'package_version': '6.0',
        'title': '3.12에서 PyYAML 6.0 깔다가 빌드 터짐 ㅋㅋ 하...',
        'body': '작년에 만든 거 새 PC(Python 3.12)에 까는데 pyyaml==6.0에서 뻗음. 로그에 AttributeError: cython_sources 보임.\n\n'
                '예전 PC(3.10)에선 멀쩡했음. 내가 뭘 했다고 이러는지 모르겠음.',
        'comments': [
            (5, '6.0에는 3.12용 wheel이 없어서 소스로 빌드하다가 실패하는 겁니다. 3.12 wheel이 있는 6.0.1 이상으로 올리면 됩니다.', 34, [
                (4, '6.0.3 가니까 3초 컷. 나 뭐 한 거임', 58),
            ]),
            (2, '파이썬을 올릴 때는 고정해 둔 패키지가 그 버전용 wheel이 나왔는지부터 확인하십시오. 고정은 관리까지가 고정입니다.', 90, []),
        ],
    },
    {
        'author': 5, 'outcome': 'info', 'at': (9, 13, 33), 'views': 121, 'likes': [2, 7], 'extra_likes': 6,
        'title': 'requirements.txt랑 lock 파일, 뭐가 다른지 정리해 봤습니다',
        'body': 'requirements.txt에 이름만 적으면 설치하는 날에 따라 버전이 달라집니다. lock 파일(uv.lock, poetry.lock, pdm.lock 등)은 '
                '간접 의존성까지 정확한 버전을 적어 둬서 언제 깔아도 같은 조합이 나옵니다.\n\n'
                '직접 쓰는 것만 느슨하게 적는 파일과, 실제 설치에 쓰는 고정 파일을 나눠 두면 편합니다. 덕질은 여기서 시작됩니다.',
        'comments': [
            (8, 'pip만 쓸 거면 pip freeze > requirements.txt도 비슷하긴 함. 근데 그 환경에 깔린 잡동사니까지 싹 담긴다냥.', 55, []),
        ],
    },
    {
        'author': 6, 'outcome': 'question', 'at': (10, 16, 8), 'views': 89, 'likes': [],
        'package': 'psycopg2-binary',
        'title': 'pg_config가 뭐길래 저한테 이러는 건가요',
        'body': 'Django에 PostgreSQL 붙이려고 pip install psycopg2 했더니 pg_config executable not found래요. '
                'PostgreSQL을 따로 깔아야 하나요? 저는 그냥 연결만 하고 싶었을 뿐인데...',
        'comments': [
            (4, 'psycopg2는 소스 빌드할 때 PostgreSQL 개발 도구가 필요함. 개발용이면 미리 빌드된 psycopg2-binary 깔면 끝. '
                '근데 운영 서버는 psycopg2 문서에서 소스 빌드 권하니까 그건 알아두셈.', 17, []),
        ],
    },
    {
        'author': 2, 'outcome': 'security', 'at': (11, 20, 45), 'views': 204, 'likes': [1, 4, 7, 8],
        'package': 'requests', 'package_version': '2.31.0', 'vulnerability': 'GHSA-9hjg-9r4m-mvj7',
        'title': 'requests 2.31.0 아직 쓰는 분, 손 들고 읽으십시오',
        'body': '2.31.0 뒤에 알려진 취약점이 더 나왔습니다.\n\n'
                '- GHSA-9wx4-h78v-vm56: 2.32.0에서 수정\n- GHSA-9hjg-9r4m-mvj7: 2.32.4에서 수정\n- GHSA-gc5v-m9x4-r6x2: 2.33.0에서 수정\n\n'
                '2.33.0은 Python 3.10 이상에서만 깔립니다. 3.9 쓰는 곳은 파이썬부터 올리고, 올린 다음 다시 박으십시오.',
        'comments': [
            (5, '팀에 3.9 서버가 하나 있었는데 덕분에 먼저 확인했습니다.', 65, []),
            (1, 'requests만 올리고 끝내지 말고 urllib3도 봐라. 2.8.0에서 여러 개 고쳐짐.', 108, []),
        ],
    },
    {
        'author': 3, 'outcome': 'info', 'at': (12, 10, 12), 'views': 76, 'likes': [6],
        'title': '가상 환경 폴더 이름은 .venv로 통일하면 마음이 편해요',
        'body': '누구는 venv, 누구는 env, 누구는 myenv로 만들면 .gitignore에 다 적어야 하고 안내 문서도 달라져요. .venv로 정해 두면 '
                'VS Code도 잘 찾고, 명령을 그대로 복사해 쓸 수 있답니다.\n\n'
                '```\npython -m venv .venv\n```\n\n전도는 여기까지 하겠습니다.',
        'comments': [],
    },
    {
        'author': 8, 'outcome': 'conflict', 'at': (13, 15, 56), 'views': 147, 'likes': [2, 4], 'extra_likes': 18,
        'title': 'ResolutionImpossible 뜨면 겁먹지 말고 위를 봐라냥',
        'body': 'pip install에서 ResolutionImpossible 뜨면 맨 아래 줄만 보고 도망가지 말고 그 위를 봐. "The conflict is caused by:" 밑에 '
                '누가 뭘 요구하는지 다 써 있음.\n\n'
                '보통은 네가 ==로 박아 둔 줄 하나가 딴 패키지가 받아 주는 범위를 벗어난 거임. 그 고정 풀고 다시 깔아 보면 범인이 금방 좁혀진다냥.\n\n'
                '다 깔고 나면 pip check로 어긋난 거 없는지 확인.',
        'comments': [
            (6, '저는 여태 맨 아래 줄만 보고 울었는데... 위에 답이 있었군요.', 210, []),
        ],
    },
    {
        'author': 4, 'outcome': 'question', 'at': (14, 19, 31), 'views': 133, 'likes': [],
        'python_version': '3.10', 'package': 'django', 'package_version': '6.0.11',
        'title': 'django 6.0이 없다는데 PyPI엔 있음. 내 눈이 이상함?',
        'body': 'pip install django==6.0.11 했더니 그런 버전 없다고 함. PyPI 가면 떡하니 있음. 내 PC만 왕따당하는 중. Python은 3.10.',
        'comments': [
            (2, 'Django 6.0부터는 Python 3.12 이상에서만 깔립니다. pip은 지금 파이썬에 안 맞는 버전을 후보에서 빼기 때문에 "없다"고 보이는 겁니다. '
                '3.10을 유지해야 하면 5.2 계열을 박으십시오.', 9, [
                    (4, '아 눈은 정상이었네. 5.2.20 감.', 21),
                ]),
        ],
    },
    {
        'author': 1, 'outcome': 'security', 'at': (15, 8, 20), 'views': 289, 'likes': [2, 3, 5, 6, 7, 8], 'extra_likes': 8,
        'package': 'django', 'vulnerability': 'GHSA-c7wh-8726-4mmj',
        'title': 'Django SQL 인젝션 떴다. 올려라 (GHSA-c7wh-8726-4mmj)',
        'body': 'CRITICAL임. 고친 버전은 계열마다 다름.\n\n'
                '```\n5.2 계열  5.2.20\n6.0 계열  6.0.11\n6.1 계열  6.1.4\n```\n\n'
                '쓰던 계열 안에서 올리면 바꿀 게 제일 적음. 금요일에는 올리지 말고.',
        'comments': [
            (7, '저희 5.2.20으로 교체 완료. 테스트 그대로 통과, 헌 버전은 버렸습니다.', 47, []),
            (4, '6.0 쓰는 사람은 파이썬 3.12 이상인지도 보셈. 나처럼 당하지 말고.', 83, []),
        ],
    },
    {
        'author': 5, 'outcome': 'conflict', 'at': (16, 17, 3), 'views': 118, 'likes': [1],
        'title': '로컬은 되는데 배포만 이상해서 봤더니 버전이 두 개였습니다',
        'body': '한참 찾았습니다. Dockerfile의 pip install 줄에 gunicorn==20.1.0이 따로 적혀 있었고 requirements.txt에는 22.0.0이 있었어요.\n\n'
                'Dockerfile에는 버전을 따로 적지 말고 파일을 읽게 하는 게 안전합니다.\n'
                '```dockerfile\nCOPY requirements.txt .\nRUN pip install -r requirements.txt\n```',
        'comments': [
            (8, '심지어 gunicorn 20.1.0은 요청 밀반입 취약점도 있음. GHSA-w3h3-4rj7-4ph4, GHSA-hc5x-x2vx-497g 둘 다 22.0.0에서 고쳐졌다냥.', 36, [
                (5, '그건 몰랐네요. 바로 맞췄습니다. 덕후로서 부끄럽습니다.', 52),
            ]),
        ],
    },
    {
        'author': 6, 'outcome': 'question', 'at': (17, 21, 49), 'views': 265, 'likes': [3, 7], 'extra_likes': 7,
        'platforms': ['windows', 'linux'],
        'title': '팀원은 Windows, 서버는 Linux인데 freeze 그대로 올렸다가 혼났어요',
        'body': 'Windows에서 pip freeze로 만든 requirements.txt를 Linux 서버에 깔았더니 pywin32에서 터졌어요 ㅠ 다들 어떻게 하세요?',
        'comments': [
            (5, 'pywin32는 Windows 전용이라 그렇습니다. freeze는 그 PC에 깔린 걸 조건 없이 적어요.', 14, [
                (6, '그럼 그 줄만 지우면 되나요?', 23),
                (5, '지워도 되지만 Windows 팀원에게 필요하면 조건을 붙이세요.\n```\npywin32; sys_platform == "win32"\n```', 31),
                (6, '이러면 Linux에서는 건너뛰는 거예요?', 44),
                (5, '맞아요. 조건이 안 맞는 줄은 pip이 설치하지 않습니다.', 49),
                (6, '해결!! 앞으로 freeze 결과는 꼭 한 번 읽고 올릴게요. 진짜로요.', 120),
            ]),
            (2, '애초에 직접 쓰는 패키지만 손으로 적고, 고정은 lock 도구에 맡기면 이런 참사가 줄어듭니다.', 95, []),
        ],
    },
    {
        'author': 7, 'outcome': 'security', 'at': (18, 12, 6), 'views': 171, 'likes': [2, 8], 'extra_likes': 5,
        'package': 'pyyaml', 'vulnerability': 'GHSA-8q59-q68h-6hv4',
        'title': '코드에서 yaml.load 발견하면 safe_load로 바꿔 주세요',
        'body': '설정 파일 읽는 코드에서 yaml.load를 주웠습니다. 누가 만들었는지 모르는 파일을 읽으면 코드가 실행될 수 있어요.\n\n'
                '```python\nimport yaml\n\nwith open("config.yml", encoding="utf-8") as file:\n    config = yaml.safe_load(file)\n```\n\n'
                '버전도 5.4 미만이면 GHSA-8q59-q68h-6hv4에 해당하니 같이 올리세요.',
        'comments': [
            (3, '검색해 보니 저희 코드에도 한 군데 있었네요. 덕분에 치웠어요.', 140, []),
        ],
    },
    {
        'author': 2, 'outcome': 'info', 'at': (19, 9, 15), 'views': 68, 'likes': [],
        'title': '간접 의존성은 constraints 파일로 묶으십시오',
        'body': '직접 쓰지 않는 패키지까지 requirements.txt에 적으면 뭐가 진짜 필요한지 흐려집니다. 버전 제한만 따로 파일에 적고 '
                '-c로 넘기면 설치 대상은 늘지 않고 버전만 맞춰집니다.\n\n'
                '```\npip install -r requirements.txt -c constraints.txt\n```',
        'comments': [],
    },
    {
        'author': 8, 'outcome': 'security', 'at': (20, 14, 41), 'views': 156, 'likes': [1, 5],
        'package': 'pillow', 'vulnerability': 'GHSA-5x8w-8jj5-q52h',
        'title': '이미지 업로드 받는 서비스면 Pillow 버전 봐라냥',
        'body': 'FlashPix 이미지 읽다가 힙 버퍼 오버플로 나는 GHSA-5x8w-8jj5-q52h(CRITICAL)가 13.0.0에서 고쳐짐. '
                '남이 올린 파일 그대로 여는 데면 이거 먼저.',
        'comments': [
            (6, '13.0.0은 앞자리가 바뀐 건데 코드 안 깨질까요..?', 28, [
                (8, '릴리스 노트 보고, 이미지 처리 테스트 돌려본 다음 올려라냥.', 39),
                (6, '테스트가 없는데요...', 47),
            ]),
        ],
    },
    {
        'author': 4, 'outcome': 'question', 'at': (21, 11, 24), 'views': 54, 'likes': [],
        'title': '이 패키지 살아 있는지 죽었는지 어떻게 앎?',
        'body': '비슷한 거 두 개 있으면 난 최근 릴리스 날짜랑 지원 파이썬 버전 봄. 딴 사람들은 뭐 봄?',
        'comments': [],
    },
    {
        'author': 5, 'outcome': 'security', 'at': (21, 22, 7), 'views': 92, 'likes': [2],
        'package': 'urllib3',
        'title': '깐 적도 없는 패키지에서 취약점이 나올 때',
        'body': 'urllib3를 적은 적이 없는데 취약점 목록에 떠서 당황했습니다. requests가 데려온 간접 의존성이더라고요.\n\n'
                '이럴 때는 상위 패키지를 올리거나, 상위 패키지가 받는 범위 안에서 urllib3 최소 버전을 적으면 됩니다.\n```\nurllib3>=2.8.0\n```',
        'comments': [
            (1, '적기 전에 상위 패키지가 그 버전 허용하는지 봐라. 범위 밖이면 안 깔림.', 63, []),
        ],
    },
    {
        'author': 3, 'outcome': 'conflict', 'at': (22, 10, 30), 'views': 83, 'likes': [6, 7],
        'python_version': '3.10', 'package': 'pandas', 'package_version': '3.1.2',
        'title': '팀원 한 명만 pandas가 안 깔리던 사연',
        'body': '셋은 잘 되는데 한 분만 pandas==3.1.2를 못 찾았어요. 알고 보니 그 PC만 Python 3.10이었답니다. pandas 3 계열은 3.11 이상에서만 깔려요.\n\n'
                '그날부터 저희는 파이썬 버전부터 맞추고 문서에 적어 둬요.',
        'comments': [
            (4, '버전 안 맞으면 "그런 버전 없음"만 떠서 사람 바보 만듦', 45, []),
        ],
    },
    {
        'author': 1, 'outcome': 'info', 'at': (22, 15, 30), 'views': 109, 'likes': [2, 3],
        'legacy_title': 'requirements.txt에 버전을 꼭 ==로 적어야 하나요?',
        'title': '이름만 적었더니 팀원 버전이 다름. ==로 박기로 함',
        'body': 'requirements.txt에 requests처럼 이름만 적어 놨더니 일주일 뒤에 깐 팀원은 딴 버전이 깔림.\n\n'
                '그래서 ==로 고정하고, 업데이트는 날 잡아서 하기로 함. 끝.',
        'comments': [
            (2, '환영합니다, 형제여. 다만 고정한 버전은 저절로 안 올라갑니다. 나중에 취약점이 알려져도 그대로이니 가끔 다시 분석하고, '
                '버전을 바꾼 뒤에는 테스트를 돌리십시오.', 2, []),
        ],
    },
    {
        'author': 7, 'outcome': 'question', 'at': (23, 13, 12), 'views': 37, 'likes': [],
        'title': 'requirements.txt 대청소 하고 싶습니다. 뭘 버려야 하죠',
        'body': '80줄이 넘었는데 절반은 왜 들였는지 기억이 안 납니다. 하나씩 지워 보는 것 말고 좋은 수거 방법 있을까요?',
        'comments': [
            (5, '저는 코드에서 import를 먼저 검색해 후보를 뽑고, 새 가상 환경에 남길 것만 깔아서 테스트를 돌립니다. '
                '설정 파일에서만 쓰는 패키지도 있으니 import가 없다고 바로 버리지는 마세요.', 52, []),
        ],
    },
    {
        'author': 8, 'outcome': 'info', 'at': (23, 20, 4), 'views': 21, 'likes': [3],
        'title': '설치 전에 버전 목록 훔쳐보는 법',
        'body': 'pip으로도 지금 파이썬에 깔 수 있는 버전 목록이 보임. 아직 실험 기능이라고 경고가 뜰 수는 있다냥.\n\n'
                '```\npython -m pip index versions requests\n```',
        'comments': [],
    },
    {
        'author': 9, 'outcome': 'info', 'at': (12, 23, 18), 'views': 402, 'likes': [4], 'extra_likes': 2,
        'title': '==로 박는 사람들 솔직히 겁쟁이 아님?',
        'body': '다 박아 두면 몇 달 뒤에 올릴 때 한꺼번에 터지잖아. 난 이름만 적고 항상 최신 씀. '
                '그때그때 찔끔찔끔 고치는 게 훨씬 편함. 반박 받는다.',
        'comments': [
            (2, '반박하겠습니다. 어제 되던 배포가 오늘 안 되면 원인을 어디서 찾을 겁니까? 코드는 그대로인데 패키지만 바뀝니다.', 7, [
                (9, '그건 테스트가 잡아줌ㅋ', 11),
                (2, '잡아 주긴 하지요. 그런데 어제 뭐가 깔렸는지 적어 둔 게 없으니 되돌릴 버전을 모릅니다.', 16),
                (9, '어... 그건 좀 아프네. 그래도 1년 묵히는 것보단 낫지 않음?', 24),
                (2, '그러니까 고정하고, 올리는 날을 정하자는 겁니다. 고정과 방치는 다릅니다.', 29),
            ]),
            (5, '두 분 말을 합치면 이렇습니다. 배포에는 lock 파일이나 ==로 고정하고, 주기적으로 새 버전으로 올려 테스트한 뒤 다시 고정하기.', 45, [
                (9, 'lock은 써 봄. 최신은 포기 못 함.', 61),
            ]),
            (6, '구경만 했는데 "고정이랑 방치는 다르다"는 건 외워 갑니다...', 130, []),
        ],
    },
    {
        'author': 10, 'outcome': 'security', 'at': (17, 8, 55), 'views': 357, 'likes': [2, 5, 7], 'extra_likes': 6,
        'title': '"우린 그 기능 안 써요"라며 취약점 알림을 닫지 말지어다',
        'body': '안 쓰는 기능이라 괜찮다고 닫아 둔 알림은, 훗날 그 기능을 쓰기 시작하는 순간 그대로 구멍이 되느니라.\n\n'
                '고친 버전이 있으면 올리는 게 원칙. 못 올리겠거든 왜 못 올리는지와 다시 볼 날짜를 적어 두시오.',
        'comments': [
            (1, '원칙은 ㅇㅈ. 근데 금요일 밤에 주 버전 올리는 건 반대. 영향 범위부터 보고 순서 정해야지.', 22, [
                (10, '미루는 것은 죄가 아니오. 기록 없이 미루는 것이 죄요.', 35),
                (1, '그건 맞음. 우리는 이슈에 날짜 박아 둠.', 41),
                (10, '그거면 되었소.', 44),
                (9, '평소에 최신 쓰면 이런 고민 자체가 없는데?', 70),
                (10, '최신에도 새 취약점은 올라오는 법. 그래서 다시 확인하는 것이오.', 76),
            ]),
        ],
    },
    {
        'author': 9, 'outcome': 'conflict', 'at': (20, 1, 12), 'views': 198, 'likes': [], 'extra_likes': 1,
        'title': '새 파이썬 나오자마자 올렸다가 전부 멈춤ㅋㅋ 나만 이럼?',
        'body': '못 참고 바로 올렸는데 몇몇 패키지가 소스 빌드로 넘어가면서 컴파일러를 내놓으라 함.',
        'comments': [
            (4, '반갑다 동지여. 새 파이썬용 wheel 아직 안 나온 패키지는 소스로 빌드하려고 함.', 540, [
                (9, '그럼 기다려야 됨?', 552),
                (4, '급하지 않으면 한 단계 아래 파이썬으로 가상 환경 따로 파는 게 빠름.', 561),
            ]),
            (2, '그래서 파이썬 버전도 박는 겁니다.', 600, [
                (9, '또 박는 얘기야', 615),
            ]),
        ],
    },
    {
        'author': 11, 'outcome': 'conflict', 'at': (3, 2, 41), 'views': 176, 'likes': [4, 16, 19], 'extra_likes': 5,
        'python_version': '3.12', 'package': 'pandas', 'package_version': '2.1.4',
        'title': '새벽 두 시에 pandas랑 numpy가 싸우고 있어요',
        'body': '선배가 물려준 분석 코드에 pandas==2.1.4가 적혀 있고, 저는 별생각 없이 numpy==2.0.0을 추가했어요. 그랬더니 이렇게 나옵니다.\n\n'
                '```\nERROR: Cannot install numpy==2.0.0 and pandas==2.1.4 because these package versions have conflicting dependencies.\n```\n\n'
                '내일 랩미팅인데 둘 중 누구를 보내 줘야 할까요...',
        'comments': [
            (16, 'pandas 2.1.4는 numpy 2 미만만 받는다네. numpy 2를 받아 주는 건 pandas 2.2.2부터일세. 급하면 numpy를 1.26.4로 내리게나.', 14, [
                (11, '1.26.4로 내리니까 바로 깔렸어요. 어르신도 안 주무시네요.', 21),
                (16, '학습 돌려 놓고 loss 보는 중이라네.', 25),
            ]),
            (5, '랩미팅이 끝나면 pandas 2.2.2 이상으로 올리는 것도 생각해 보세요. 물려받은 코드는 고정한 이유가 적혀 있지 않으면 계속 그 버전에 묶입니다.', 430, [
                (11, '미팅 살아서 돌아왔습니다. 주말에 올려 볼게요.', 905),
            ]),
        ],
    },
    {
        'author': 13, 'outcome': 'question', 'at': (4, 12, 25), 'views': 221, 'likes': [3, 19], 'extra_likes': 9,
        'package': 'openpyxl',
        'title': 'pandas를 설치했는데 엑셀 파일만 못 읽습니다',
        'body': '안녕하세요. 개발자는 아니고 매달 하는 정산을 자동으로 해 보려는 회사원입니다.\n\n'
                'csv는 잘 읽히는데 read_excel로 xlsx를 열면 openpyxl이 없다는 오류가 납니다. pandas를 설치하면 다 같이 설치되는 게 아닌가요?',
        'comments': [
            (3, '엑셀을 읽는 기능은 선택 사항이라 openpyxl을 따로 설치해야 해요. 이거 한 줄이면 됩니다.\n```\npython -m pip install openpyxl\n```', 11, [
                (13, '됩니다! 점심시간에 해결했네요. 감사합니다.', 19),
                (3, '다른 PC에서도 쓰실 거면 requirements.txt에 openpyxl도 꼭 적어 두세요.', 26),
            ]),
            (19, '저도 똑같은 데서 하루 썼습니다. 정산 자동화 응원합니다.', 95, [
                (13, '두 시간 걸리던 일이 3분으로 줄었습니다. 팀장님께는 아직 비밀입니다.', 1580),
            ]),
        ],
    },
    {
        'author': 17, 'outcome': 'conflict', 'at': (5, 16, 48), 'views': 193, 'likes': [1, 12, 14], 'extra_likes': 4,
        'package': 'flask', 'package_version': '2.2.2',
        'title': '몇 년 잘 돌던 Flask 앱이 새 서버에서 안 켜집니다 (url_quote)',
        'body': '커피 한 잔 내려 놓고 서버만 옮기면 끝날 줄 알았는데 첫 줄에서 멈췄습니다.\n\n'
                '```\nImportError: cannot import name \'url_quote\' from \'werkzeug.urls\'\n```\n\n'
                'requirements.txt에는 flask==2.2.2 한 줄뿐이고 코드는 한 글자도 안 고쳤습니다.',
        'comments': [
            (12, 'Flask 2.2.2는 Werkzeug를 2.2.2 이상이라고만 적어 둬서, 지금 설치하면 3.x가 따라옵니다. url_quote는 Werkzeug 3에서 빠졌고요.\n\n'
                 '당장 켜려면 이렇게 적으면 됩니다.\n```\nflask==2.2.5\nwerkzeug<3\n```', 18, [
                     (17, '켜졌습니다. 식은 커피도 맛있네요.', 33),
                     (12, '임시로만 쓰세요. Werkzeug 2.x에는 3.x에서만 고쳐진 취약점이 남아 있어서 결국 Flask 3으로 가야 합니다.', 38),
                     (17, '다음 주에 날 잡고 Flask 3으로 올리겠습니다.', 45),
                 ]),
            (2, '직접 적은 것만 고정하고 딸려 오는 것을 놔두면 이렇게 됩니다.', 120, [
                (17, '맞는 말씀이라 할 말이 없습니다.', 131),
            ]),
        ],
    },
    {
        'author': 12, 'outcome': 'conflict', 'at': (6, 10, 17), 'views': 248, 'likes': [2, 5, 10, 17], 'extra_likes': 7,
        'package': 'bcrypt', 'package_version': '5.0.0',
        'title': '비밀번호가 8자인데 72바이트를 넘는다고 할 때',
        'body': '회원가입 테스트가 갑자기 전부 실패했습니다. 비밀번호는 test1234였습니다.\n\n'
                '```\nValueError: password cannot be longer than 72 bytes\n```\n\n'
                '원인은 비밀번호가 아니라 passlib 1.7.4와 bcrypt 5.0.0 조합이었습니다. passlib이 처음 한 번 bcrypt를 점검할 때 일부러 긴 값을 넣는데, '
                'bcrypt 5부터는 그걸 자르지 않고 오류로 돌려줍니다.\n\n'
                'bcrypt를 4.0.1로 내리면 돌아가고, passlib을 1.9.6으로 올려도 됩니다. 저는 passlib을 올렸습니다.',
        'comments': [
            (15, '어제 저희 팀이 비밀번호 길이 검사만 세 번 고쳤는데... 이거였네요.', 41, [
                (12, '오류 문구만 보면 다들 거기부터 봅니다. traceback을 위로 올리면 passlib 파일이 보여요.', 52),
            ]),
            (18, 'bcrypt는 requirements.txt에 없었던 거죠?', 66, [
                (12, '네. passlib만 고정돼 있었습니다. 지금은 둘 다 고정했어요.', 74),
                (18, '그럼 가입, 로그인, 예전 비밀번호로 로그인까지 세 개만 확인하면 되겠네요.', 80),
            ]),
        ],
    },
    {
        'author': 16, 'outcome': 'security', 'at': (7, 21, 6), 'views': 214, 'likes': [2, 10, 11], 'extra_likes': 6,
        'package': 'torch', 'vulnerability': 'GHSA-53q9-r3pm-6pq6',
        'title': '남이 깎은 모델 함부로 열지 말게 (torch.load)',
        'body': '인터넷에서 받은 .pt 파일을 torch.load로 열면 그 안의 코드가 실행될 수 있네. weights_only=True만 믿는 젊은이가 많은데, '
                'torch 2.6.0 전에는 그걸 켜도 뚫렸다네(GHSA-53q9-r3pm-6pq6).\n\n'
                '2.6.0에서 멈추지도 말게. 체크포인트 파일로 코드가 실행되는 취약점이 하나 더 있고(GHSA-63cw-57p8-fm3p) 그건 2.10.0에서 고쳐졌네.',
        'comments': [
            (11, '연구실 서버가 2.5.1인데요... 교수님이 받아 오신 모델도 많은데요...', 27, [
                (16, '올리기 전까지는 출처 모르는 파일을 열지 말게. 가중치만 필요하면 safetensors로 올라온 걸 찾아보고.', 36),
                (11, '버전 올리자고 내일 말씀드려 볼게요. 떨리네요.', 44),
            ]),
            (10, '파일 하나 여는 것도 실행이라는 사실을 아는 이가 드물도다.', 150, []),
        ],
    },
    {
        'author': 15, 'outcome': 'info', 'at': (8, 18, 30), 'views': 267, 'likes': [3, 5, 6, 14, 18], 'extra_likes': 13,
        'title': '팀플에서 "내 컴퓨터에선 되는데" 안 듣는 법',
        'body': '네 명이서 한 학기 하면서 이 말을 스무 번쯤 들었어요. 결국 규칙 세 개로 정리했습니다.\n\n'
                '1. 파이썬 버전은 첫날 맞춘다\n2. 패키지를 추가하면 requirements.txt도 같은 커밋에 넣는다\n3. pull 받고 안 되면 묻기 전에 설치부터 다시 한다\n\n'
                '3번이 제일 안 지켜지지만 2번만 지켜도 단톡방이 조용해져요.',
        'comments': [
            (6, '3번 때문에 팀장님한테 혼난 적 있어요. 저희 팀 아니시죠...?', 22, [
                (15, '혹시 월요일 아침에 "서버 안 켜져요"라고 보내셨나요?', 27),
                (6, '아니에요. 저는 화요일이었어요.', 31),
            ]),
            (18, '4번으로 "main은 새 가상 환경에서 한 번 켜 보고 합친다"를 추천합니다. requirements.txt에서 빠진 패키지는 새 환경에서만 드러나요.', 58, [
                (15, '오늘부터 4번 생겼습니다.', 64),
            ]),
        ],
    },
    {
        'author': 19, 'outcome': 'question', 'at': (9, 22, 12), 'views': 184, 'likes': [3, 13], 'extra_likes': 8,
        'platforms': ['macos'],
        'title': '맥북에서 pip install이 아예 거부당합니다',
        'body': '마흔 넘어 파이썬을 시작했습니다. 책에 나온 대로 입력했는데 책에 없는 말이 나옵니다.\n\n'
                '```\nerror: externally-managed-environment\n```\n\n'
                '검색하니 --break-system-packages를 붙이라는데, 이름부터 무서워서 여쭤봅니다.',
        'comments': [
            (3, '안 붙이시길 잘하셨어요! Homebrew가 관리하는 파이썬이라 직접 설치하지 못하게 막아 둔 거예요. 프로젝트 폴더에서 가상 환경을 만들면 됩니다.\n'
                '```bash\npython3 -m venv .venv\nsource .venv/bin/activate\npython -m pip install requests\n```', 9, [
                    (19, '설치됐습니다. 터미널을 껐다 켜면 source 줄은 다시 입력해야 하나요?', 24),
                    (3, '네, 새 터미널마다 한 번씩이요. 프롬프트 앞에 (.venv)가 보이면 켜진 거예요.', 28),
                    (19, '책 여백에 적어 뒀습니다. 고맙습니다.', 35),
                ]),
            (14, '우분투도 23.04부터는 똑같이 막습니다. 저는 서버에서 그 옵션 붙였다가 사수님께 불려 갔어요.', 610, []),
        ],
    },
    {
        'author': 20, 'outcome': 'question', 'at': (10, 11, 3), 'views': 139, 'likes': [8, 17], 'extra_likes': 3,
        'platforms': ['macos'], 'package': 'fastapi',
        'title': '문서 그대로 복사했는데 no matches found가 떠요!',
        'body': 'FastAPI 문서 보고 따라 하는 중인데 맥 터미널에서 이래요.\n\n'
                '```\n$ pip install fastapi[standard]\nzsh: no matches found: fastapi[standard]\n```\n\n'
                'PyPI에 fastapi 있는 거 확인했어요! 오타도 없어요!',
        'comments': [
            (8, 'pip까지 가지도 못했다냥. zsh가 대괄호를 파일 이름 찾는 기호로 읽은 것. 따옴표로 감싸라냥.\n```bash\npip install "fastapi[standard]"\n```', 5, [
                (20, '와 됐다! 근데 대괄호가 무슨 뜻이에요?', 9),
                (8, '같이 쓰면 좋은 패키지까지 묶어서 깔아 달라는 뜻. 전문 용어로 extras다냥.', 13),
                (20, '오늘 하나 배웠어요!', 15),
            ]),
        ],
    },
    {
        'author': 14, 'outcome': 'question', 'at': (11, 15, 22), 'views': 157, 'likes': [4, 5, 12], 'extra_likes': 2,
        'platforms': ['linux'], 'package': 'opencv-python-headless',
        'title': 'alpine 이미지로 바꿨더니 빌드가 안 끝납니다',
        'body': '이미지 용량 줄여 보라는 말을 듣고 python:3.12-slim을 python:3.12-alpine으로 바꿨습니다.\n\n'
                '그 뒤로 opencv-python-headless 설치에서 넘어가질 않습니다. slim에서는 금방 끝났는데, 제가 뭘 빠뜨린 걸까요?',
        'comments': [
            (4, 'alpine은 musl이라 musllinux wheel이 있어야 함. 그 패키지는 그게 없어서 소스로 빌드하는 중인 거임. 나도 거기 앉아 있어 봄.', 16, [
                (14, '그럼 기다리면 되긴 하나요?', 22),
                (4, '컴파일러 없으면 기다린 다음에 실패함. slim으로 돌아가는 게 빠름.', 27),
                (14, '되돌리니 금방 끝났습니다. 사수님께는 "검토 결과 slim이 적합"이라고 보고했습니다.', 49),
            ]),
            (12, '용량이 목적이면 slim에서 pip install --no-cache-dir부터 해 보세요. 그것만으로도 꽤 줄어듭니다.', 85, []),
        ],
    },
    {
        'author': 12, 'outcome': 'security', 'at': (12, 14, 9), 'views': 169, 'likes': [1, 2, 10], 'extra_likes': 4,
        'package': 'pymysql', 'vulnerability': 'GHSA-v9hf-5j83-6xpp',
        'title': 'PyMySQL 1.1.0 이하, JSON을 그대로 넘기고 있다면 확인하세요',
        'body': '값을 따로 넘기면 SQL 인젝션은 끝난 이야기라고 생각했는데 예외가 있었습니다.\n\n'
                'PyMySQL 1.1.0까지는 딕셔너리를 값으로 넘길 때 키를 이스케이프하지 않습니다. 사용자가 보낸 JSON을 검사 없이 execute에 넘기면 키로 SQL을 넣을 수 있어요. '
                'GHSA-v9hf-5j83-6xpp(CRITICAL)이고 1.1.1에서 고쳐졌습니다.\n\n'
                '버전을 올리고, 요청 본문은 필요한 값만 꺼내서 넘기세요.',
        'comments': [
            (18, '재현하는 테스트를 하나 남겨 두면 좋겠네요. 키에 따옴표가 든 JSON을 보내서 400이 나오는지 보는 정도로요.', 37, [
                (12, '좋네요. 추가했습니다. 지금은 문자열이 아니면 바로 400입니다.', 96),
            ]),
        ],
    },
    {
        'author': 18, 'outcome': 'info', 'at': (13, 9, 34), 'views': 151, 'likes': [2, 5, 12, 15], 'extra_likes': 7,
        'title': '패키지 버전 올리는 날 제가 확인하는 순서',
        'body': '한꺼번에 올렸다가 범인을 못 찾은 뒤로 이 순서를 지킵니다.\n\n'
                '1. 올리기 전에 테스트가 통과하는지 먼저 본다. 원래 깨져 있던 걸 버전 탓으로 돌리는 일이 많습니다.\n'
                '2. 주 버전이 바뀌는 패키지는 하나씩 따로 올린다.\n'
                '3. 설치한 뒤 pip check를 돌린다.\n'
                '4. 테스트를 돌릴 때 경고도 읽는다. 다음에 깨질 곳이 거기 적혀 있습니다.\n\n'
                '4번은 이렇게 보면 편합니다.\n```\npython -W default -m pytest\n```',
        'comments': [
            (9, '한 번에 다 올리고 안 터지면 이득 아님?', 48, [
                (18, '터지면 몇 개를 의심해야 하나요?', 53),
                (9, '...서른두 개', 60),
                (18, '네.', 61),
            ]),
            (6, '저는 1번에서 이미 빨간불이에요.', 200, [
                (18, '그걸 안 게 1번의 성과입니다. 거기부터 고치면 돼요.', 212),
            ]),
        ],
    },
    {
        'author': 11, 'outcome': 'question', 'at': (14, 3, 8), 'views': 126, 'likes': [6, 16], 'extra_likes': 4,
        'title': '주피터에서만 설치한 패키지를 못 찾아요',
        'body': '터미널에서 설치하고 터미널에서 import하면 되는데, 노트북 셀에서는 ModuleNotFoundError가 나요. 커널 재시작도 세 번 했어요.\n\n'
                '이제 패키지가 아니라 제가 문제인 것 같아요.',
        'comments': [
            (16, '노트북 커널이 다른 파이썬을 쓰고 있는 게야. 셀에서 이렇게 깔면 지금 커널에 들어간다네.\n```\n%pip install seaborn\n```', 12, [
                (11, '느낌표 붙인 !pip이랑 다른 건가요?', 18),
                (16, '!pip은 다른 파이썬의 pip을 부를 수도 있네. %pip은 지금 커널 것을 쓰고.', 24),
                (11, '됐어요. 이제 자러 갑니다.', 30),
            ]),
            (3, '프로젝트마다 가상 환경을 쓰신다면 그 환경에 ipykernel을 설치하고 노트북에서 그 커널을 골라 주세요. 그러면 헷갈릴 일이 줄어요.', 380, []),
        ],
    },
    {
        'author': 14, 'outcome': 'security', 'at': (15, 17, 40), 'views': 202, 'likes': [1, 10, 12, 18], 'extra_likes': 5,
        'package': 'certifi', 'vulnerability': 'GHSA-6q48-6c7w-9gw2',
        'title': 'certifi는 requirements.txt에 없어도 한번 보셔야 합니다',
        'body': '서버를 점검하다가 GHSA-6q48-6c7w-9gw2(CRITICAL)를 봤습니다. certifi에 들어 있던 루트 인증서 하나가 문제였는데, '
                '그 아래 중간 인증 기관의 키가 유출돼서 가짜 사이트가 진짜처럼 보일 수 있다고 합니다.\n\n'
                '권고문은 2026.10.19 이상으로 올리라고 합니다. requests를 쓰면 certifi도 같이 깔려 있습니다.\n\n'
                '```\npython -m pip show certifi\n```\n\n'
                '도커를 쓰시면 이미지도 다시 빌드하셔야 합니다. 저는 PC만 올리고 끝난 줄 알았습니다.',
        'comments': [
            (10, '막내가 큰일을 하였도다.', 25, [
                (14, '감사합니다. 사수님도 그렇게 말씀해 주시면 좋겠습니다.', 34),
            ]),
            (13, '저는 정산 프로그램에 requests를 쓰는데 저도 해당되나요?', 70, [
                (14, '네, 위 명령으로 버전을 보시고 2026.10.19보다 낮으면 python -m pip install -U certifi로 올리시면 됩니다.', 78),
                (13, '올렸습니다. 이런 건 알려 주시는 분이 없으면 모르고 지나가겠네요.', 92),
            ]),
        ],
    },
    {
        'author': 15, 'outcome': 'security', 'at': (16, 1, 27), 'views': 311, 'likes': [2, 6, 10, 12, 14], 'extra_likes': 15,
        'title': '팀원이 .env를 깃허브에 올렸어요. 지우면 끝인가요?',
        'body': '새벽에 알림 보고 심장이 내려앉았어요. API 키가 든 .env가 공개 저장소에 올라가 있네요.\n\n'
                '일단 파일 지우는 커밋은 올렸는데 이걸로 끝인가요? 발표가 모레예요.',
        'comments': [
            (12, '아니요. 커밋 기록에 그대로 남아 있습니다. 키부터 폐기하고 새로 발급받으세요. 기록 정리는 그다음입니다.', 6, [
                (15, '폐기했어요. 새 키로 바꾸니 서버도 다시 돌아가요.', 19),
                (12, '사용 내역도 확인하세요. 모르는 호출이 있으면 바로 문의하시고요.', 23),
                (15, '다행히 저희가 쓴 것만 있어요. 수명이 3년은 줄었네요.', 37),
            ]),
            (7, '.gitignore에 .env를 넣어도 이미 올라간 파일은 계속 추적됩니다. git rm --cached .env로 빼고, 값은 비운 .env.example만 남겨 두세요.', 420, [
                (15, '팀 규칙 5번으로 넣었습니다. 규칙이 계속 늘어나네요.', 455),
            ]),
        ],
    },
    {
        'author': 17, 'outcome': 'info', 'at': (17, 14, 20), 'views': 238, 'likes': [8, 19], 'extra_likes': 6,
        'title': '저는 아직도 작은 서비스는 Flask로 만듭니다',
        'body': '요즘 새로 만든다고 하면 다들 FastAPI냐고 물어보십니다. 좋은 도구인 건 압니다.\n\n'
                '그래도 화면 서너 개에 폼 하나 있는 사내 도구라면 Flask가 편합니다. 파일 하나로 시작해서 필요할 때 늘리면 되니까요. 다들 뭘로 시작하시나요?',
        'comments': [
            (12, '관리자 화면과 로그인이 필요하면 Django로 시작합니다. 직접 만들면 결국 Django를 다시 만들게 되더라고요.', 26, [
                (17, '그건 인정합니다. 로그인 붙이다가 후회한 적이 있습니다.', 40),
            ]),
            (20, '저는 FastAPI요! 문서 화면이 저절로 생기는 거 보고 반했어요!', 55, [
                (17, '그 화면은 저도 부럽습니다.', 63),
            ]),
            (1, '팀이 아는 걸로 해. 제일 빨리 끝남.', 140, [
                (12, '사실 이게 정답입니다.', 152),
            ]),
        ],
    },
    {
        'author': 16, 'outcome': 'conflict', 'at': (18, 20, 15), 'views': 144, 'likes': [5, 11], 'extra_likes': 3,
        'title': 'conda와 pip을 섞다가 환경 하나를 태워 먹었네',
        'body': 'conda로 numpy를 깔고 pip으로 다른 걸 올린 다음, 다시 conda로 하나 더 깔았더니 멀쩡하던 import가 죄다 깨졌네. '
                'conda는 pip이 바꿔 놓은 걸 제대로 모른다네.\n\n'
                '내 나름의 규칙은 이렇다네. conda로 깔 것을 먼저 다 깔고, pip은 맨 마지막에 쓰고, 그 뒤로 conda가 또 필요하면 환경을 새로 만든다.',
        'comments': [
            (11, '저는 이미 네 번쯤 섞었는데 아직 살아 있어요. 건드리지 말까요?', 33, [
                (16, '살아 있을 때 목록을 뽑아 두게. conda env export로 남기면 pip으로 깐 것도 같이 적힌다네.', 42),
                (11, '유언장 쓰는 기분으로 저장했습니다.', 50),
            ]),
        ],
    },
    {
        'author': 19, 'outcome': 'info', 'at': (19, 21, 50), 'views': 279, 'likes': [3, 6, 11, 13, 17, 20], 'extra_likes': 17,
        'title': '석 달 전의 저에게 해 주고 싶은 말',
        'body': '파이썬을 시작하고 석 달 동안 문법보다 설치에서 더 많이 막혔습니다. 그때 알았으면 좋았을 것들입니다.\n\n'
                '- 오류는 맨 아랫줄부터 읽는다. 대개 거기에 이유가 있습니다.\n'
                '- 책의 버전과 제 버전이 다르면 책이 틀린 게 아니라 시간이 지난 겁니다.\n'
                '- 가상 환경은 망가지면 지우고 다시 만들면 됩니다. 고치려고 밤새울 필요가 없습니다.\n\n'
                '늦게 시작해서 느리지만 어제보다는 덜 무섭습니다.',
        'comments': [
            (6, '세 번째 읽고 울컥했어요. 저 어제 밤새웠거든요.', 18, [
                (19, '저도 그랬습니다. 오늘은 지우고 주무세요.', 29),
            ]),
            (13, '저도 비슷한 시기에 시작했습니다. 첫 번째 것을 회사 모니터에 붙여 두겠습니다.', 44, []),
            (8, '근데 pip 충돌은 맨 아랫줄 말고 그 위에 답이 있다냥. 예외도 하나 적어 둬라냥.', 73, [
                (19, '역시 끝이 없군요. 적어 두겠습니다.', 88),
            ]),
        ],
    },
    {
        'author': 20, 'outcome': 'info', 'at': (20, 18, 10), 'views': 132, 'likes': [5, 17, 18, 19], 'extra_likes': 8,
        'title': '오픈소스에 첫 PR 보냈어요! 오타 하나지만요',
        'body': '문서에 있는 오타 하나 고쳤는데 합쳐졌어요! 코드 받아서 돌려 보다가 막힌 것도 있어서 적어 둬요.\n\n'
                '받은 저장소를 고치면서 바로 실행해 보려면 이렇게 설치하면 돼요.\n```bash\npython -m pip install -e .\n```\n\n'
                '-e를 빼면 설치할 때의 코드가 복사돼서 제가 고친 게 반영이 안 돼요. 30분 동안 왜 안 바뀌지 하고 있었어요.',
        'comments': [
            (17, '축하합니다. 문서 오타를 고쳐 주는 분이 제일 고맙습니다.', 21, [
                (20, '다음엔 코드도 고쳐 볼래요!', 28),
            ]),
            (18, '다음에는 CONTRIBUTING 문서부터 보세요. 테스트 돌리는 방법이 적혀 있는 저장소가 많습니다.', 64, [
                (20, '헉 있었어요. 거기에 -e도 적혀 있었어요...', 71),
            ]),
        ],
    },
    {
        'author': 13, 'outcome': 'question', 'at': (21, 15, 50), 'views': 118, 'likes': [14], 'extra_likes': 3,
        'platforms': ['windows'],
        'title': '집에서는 되는데 회사에서만 pip이 인증서 오류를 냅니다',
        'body': '같은 노트북인데 회사 네트워크에 연결하면 pip install이 안 됩니다.\n\n'
                '```\nSSL: CERTIFICATE_VERIFY_FAILED\n```\n\n'
                '검색해 보니 --trusted-host를 붙이면 된다고 합니다. 그냥 써도 괜찮을까요?',
        'comments': [
            (14, '회사 보안 장비가 통신을 중간에서 확인하느라 회사 인증서로 바꿔 보내는 경우가 많습니다. --trusted-host는 그 확인을 꺼 버리는 거라 권하지 않습니다.\n\n'
                 '전산팀에 회사 루트 인증서 파일을 받아서 이렇게 알려 주시면 됩니다.\n```\npython -m pip config set global.cert C:\\certs\\company.pem\n```', 23, [
                     (13, '전산팀에 물어보니 파일을 바로 주셨습니다. 잘 됩니다.', 175),
                     (14, '다행입니다. 저희 회사는 받는 데 사흘 걸렸습니다.', 188),
                 ]),
            (2, '확인을 끄는 옵션은 한 번 쓰면 계속 쓰게 됩니다. 잘 물어보셨습니다.', 240, []),
        ],
    },
    {
        'author': 18, 'outcome': 'conflict', 'at': (22, 12, 58), 'views': 97, 'likes': [2, 4, 12], 'extra_likes': 2,
        'package': 'setuptools', 'package_version': '84.2.1',
        'title': "No module named 'pkg_resources'가 갑자기 나온다면",
        'body': '어제까지 통과하던 CI가 오늘 새 환경에서 멈췄습니다.\n\n'
                '```\nModuleNotFoundError: No module named \'pkg_resources\'\n```\n\n'
                'pkg_resources는 setuptools에 들어 있던 모듈인데 최근 버전에서 빠졌습니다. 84.2.1에는 없습니다. 오래된 패키지가 아직 이걸 부르고 있었어요.\n\n'
                '당장은 setuptools<82로 막았고, 그 패키지는 나중에 새 버전으로 올리려고 따로 적어 뒀습니다.',
        'comments': [
            (4, '3.12부터는 venv에 setuptools도 안 들어 있어서 같은 오류가 나기도 함. 깔려 있는지부터 보셈.', 31, [
                (18, '맞아요. pip show setuptools로 있는지, 몇 버전인지 먼저 보는 게 순서겠네요.', 39),
            ]),
        ],
    },
    {
        'author': 12, 'outcome': 'conflict', 'at': (22, 19, 2), 'views': 88, 'likes': [5, 17], 'extra_likes': 1,
        'package': 'openai', 'package_version': '1.54.0',
        'title': "openai 1.54.0에서 proxies 오류가 나면 httpx를 보세요",
        'body': '재배포만 했는데 클라이언트를 만드는 줄에서 멈췄습니다. 프록시는 쓴 적도 없습니다.\n\n'
                '```\nTypeError: Client.__init__() got an unexpected keyword argument \'proxies\'\n```\n\n'
                'openai 1.54.0은 httpx를 1 미만이면 다 받습니다. 그래서 새로 설치하면 proxies 인자가 없어진 최신 httpx가 들어옵니다. openai를 1.55.3으로 올리니 해결됐습니다.',
        'comments': [
            (17, '제가 겪은 url_quote와 똑같은 이야기네요. 저는 가만히 있었는데 옆집이 이사를 갔습니다.', 34, [
                (12, '정확합니다. 그래서 저도 이제 lock 파일을 씁니다.', 42),
                (5, '한 분 더 모셨습니다.', 55),
            ]),
        ],
    },
    {
        'author': 15, 'outcome': 'question', 'at': (23, 16, 10), 'views': 43, 'likes': [20],
        'title': '팀원이 새 패키지 넣자고 할 때 뭘 보고 정하세요?',
        'body': '한 명은 requests로 충분하다고 하고, 한 명은 비동기까지 되는 httpx로 가자고 해요. 둘 다 맞는 말이라 제가 정해야 하는 분위기예요.\n\n'
                '취향 싸움이 되기 전에 기준을 만들고 싶은데, 다들 팀에서는 어떻게 정하시나요?',
        'comments': [
            (12, '지금 필요한 기능이 있는지부터 봅니다. 비동기로 부를 곳이 없으면 requests로 가고, 생기면 그때 바꿔도 늦지 않아요.', 47, [
                (15, '찾아보니 비동기로 부르는 곳이 하나도 없네요. 회의가 5분으로 줄겠어요.', 58),
            ]),
        ],
    },
]
