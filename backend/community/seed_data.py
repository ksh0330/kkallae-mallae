"""seed_community가 넣는 시연용 글. 버전과 취약점 번호는 제출용 카탈로그(PyPI, OSV)에서 확인한 값만 쓴다.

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
]

# 글은 쓰지 않고 좋아요만 누르는 계정. 이메일 번호는 101부터이다.
LURKERS = [
    '눈팅만3년', '컴파일되면퇴근', '세미콜론어디감', '빌드도는중커피', '내PC에선됨', '커밋메시지ㅇㅇ', '캐시탓하는중',
    'import못함', '탭vs스페이스', '포트8000점유중', '주석은미래의나', '테스트는마음속', '머지충돌났어요', '에러복붙마스터',
    '환경변수실종', 'rm하고후회', '리드미안읽음', 'Any타입애호가', '금요일배포금지', 'pip또너야',
]

# 말투: 1 무뚝뚝한 반말, 2 단호한 설교체, 3 친절한 존댓말, 4 디시풍 음슴체, 5 차분한 정리, 6 울먹이는 초보,
# 7 청소에 진심, 8 냥체가 섞인 능청, 9 도발하는 반말, 10 근엄한 말투.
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
            (2, 'requests 2.31.0은 urllib3 1.21.1 이상 3 미만을 요구합니다. 1.20은 그 범위 밖이라 pip도 두 개를 같이 못 깝니다.\n\n'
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
            (5, '6.0에는 3.12용 wheel이 없어서 소스 빌드를 시도하다 실패하는 겁니다. 3.12 wheel이 있는 6.0.1 이상으로 올리면 됩니다.', 34, [
                (4, '6.0.3 가니까 3초 컷. 나 뭐 한 거임', 58),
            ]),
            (2, '파이썬을 올릴 때는 고정해 둔 패키지가 그 버전용 wheel을 내는지부터 확인하십시오. 고정은 관리까지가 고정입니다.', 90, []),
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
                '근데 운영 서버는 psycopg2 문서가 소스 빌드 권하니까 그건 알아두셈.', 17, []),
        ],
    },
    {
        'author': 2, 'outcome': 'security', 'at': (11, 20, 45), 'views': 204, 'likes': [1, 4, 7, 8],
        'package': 'requests', 'package_version': '2.31.0', 'vulnerability': 'GHSA-9hjg-9r4m-mvj7',
        'title': 'requests 2.31.0 아직 쓰는 분, 손 들고 읽으십시오',
        'body': '2.31.0 뒤에 알려진 취약점이 더 나왔습니다.\n\n'
                '- GHSA-9wx4-h78v-vm56: 2.32.0에서 수정\n- GHSA-9hjg-9r4m-mvj7: 2.32.4에서 수정\n- GHSA-gc5v-m9x4-r6x2: 2.33.0에서 수정\n\n'
                '2.33.0은 Python 3.10 이상이 필요합니다. 3.9 쓰는 곳은 파이썬부터 올리고, 올린 다음 다시 박으십시오.',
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
                '보통은 네가 ==로 박아 둔 줄 하나가 딴 패키지 요구 범위를 벗어난 거임. 그 고정 풀고 다시 깔아 보면 범인이 금방 좁혀진다냥.\n\n'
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
            (2, 'Django 6.0부터는 Python 3.12 이상이 필요합니다. pip은 지금 파이썬에 안 맞는 버전을 후보에서 빼기 때문에 "없다"고 보이는 겁니다. '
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
        'body': '설정 파일 읽는 코드에서 yaml.load를 주웠습니다. 믿을 수 없는 내용을 읽으면 코드가 실행될 수 있어요.\n\n'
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
        'body': 'FlashPix 이미지 해석에서 힙 버퍼 오버플로 나는 GHSA-5x8w-8jj5-q52h(CRITICAL)가 13.0.0에서 고쳐짐. '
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
                '이럴 때는 상위 패키지를 올리거나, 요구 범위 안에서 urllib3 최소 버전을 적으면 됩니다.\n```\nurllib3>=2.8.0\n```',
        'comments': [
            (1, '적기 전에 상위 패키지가 그 버전 허용하는지 봐라. 범위 밖이면 안 깔림.', 63, []),
        ],
    },
    {
        'author': 3, 'outcome': 'conflict', 'at': (22, 10, 30), 'views': 83, 'likes': [6, 7],
        'python_version': '3.10', 'package': 'pandas', 'package_version': '3.1.2',
        'title': '팀원 한 명만 pandas가 안 깔리던 사연',
        'body': '셋은 잘 되는데 한 분만 pandas==3.1.2를 못 찾았어요. 알고 보니 그 PC만 Python 3.10이었답니다. pandas 3 계열은 3.11 이상이 필요해요.\n\n'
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
]
