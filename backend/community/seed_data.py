"""seed_community가 넣는 시연용 글. 버전과 취약점 번호는 제출용 카탈로그(PyPI, OSV)에서 확인한 값만 쓴다."""

# (이메일의 번호, 사용자 이름). 1, 2번은 예전 예시 계정(예시사용자1, 2)을 이어서 쓴다.
USERS = [
    (1, '새벽배포'),
    (2, '핀고정러'),
    (3, '가상환경요정'),
    (4, '휠없는날'),
    (5, '락파일수집가'),
    (6, '도커초보자'),
    (7, '의존성청소부'),
    (8, '터미널고양이'),
    (9, '최신버전주의자'),
    (10, '보안깐깐이'),
]

# 글은 쓰지 않고 좋아요만 누르는 계정. 이메일 번호는 101부터이다.
LURKERS = [
    '눈팅하는감자', '월요일의컴파일', '세미콜론수집', '빌드대기중', '로그읽는밤', '커밋전심호흡', '캐시지운사람', '오늘도임포트',
    '들여쓰기네칸', '포트번호8000', '주석은나중에', '테스트는내일', '브랜치산책', '에러복붙장인', '환경변수어디', '머지충돌구경',
    '리드미먼저', '타입힌트새싹', '배포는금요일X', '패키지방랑자',
]

# 계정의 성격: 1 짧고 단호한 실무자, 2 버전을 꼭 고정하는 사람, 3 친절한 해결사, 4 겪고 나서 배우는 사람, 5 정리하는 사람,
# 6 막 배우는 초보, 7 안 쓰는 것을 치우는 사람, 8 터미널을 좋아하는 사람, 9 늘 최신 버전을 쓰는 사람, 10 보안에 깐깐한 사람.
# extra_likes는 LURKERS 앞에서부터 그 수만큼 더 누른다.
# 글: at은 12월의 (일, 시, 분, 한국 시간), views는 조회 수, likes는 좋아요를 누른 계정 번호.
# comments의 항목은 (작성자, 내용, 글을 쓴 뒤 지난 분, 대댓글 목록)이다.
POSTS = [
    {
        'author': 1, 'outcome': 'conflict', 'at': (2, 21, 14), 'views': 143, 'likes': [2, 3, 5],
        'python_version': '3.11.9', 'package': 'urllib3', 'package_version': '1.20',
        'title': 'requests가 있는 프로젝트에 urllib3 1.20을 고정하면 왜 같이 설치가 안 되나요?',
        'body': '예전 코드에 맞추려고 requirements.txt에 urllib3==1.20을 추가하려고 합니다. 이미 requests==2.31.0을 쓰고 있어요.\n\n'
                '추가 요청을 올려 보니 Python 3.11.9 기준으로 Windows, macOS, Linux 모두 같이 설치되는 버전이 없다고 나옵니다. '
                '둘 다 PyPI에 있는 버전인데 왜 안 되는 건가요? requests와 urllib3 중에 무엇을 바꿔야 할까요?',
        'comments': [
            (2, 'requests 2.31.0은 urllib3 1.21.1 이상 3 미만을 요구합니다. 1.20은 이 범위 밖이라 pip도 두 패키지를 함께 설치하지 못합니다.\n\n'
                'requests를 내리기보다 urllib3 고정을 푸는 쪽을 먼저 보세요. 1.20에는 알려진 취약점도 여러 개 있습니다. '
                '1.x에서 2.x로 올리면 코드를 고쳐야 할 수 있으니 테스트도 돌려 보세요.', 25, [
                    (1, '1.20을 꼭 써야 하는 코드가 있는지 다시 봤는데 없었습니다. 고정을 빼 볼게요.', 48),
                ]),
        ],
    },
    {
        'author': 2, 'outcome': 'security', 'at': (3, 10, 5), 'views': 231, 'likes': [1, 3, 4, 6, 8],
        'package': 'python-jose', 'package_version': '3.3.0',
        'title': 'python-jose 3.3.0에서 취약점이 나오는데, 버전만 올리면 되나요?',
        'body': 'FastAPI 로그인에 python-jose==3.3.0으로 JWT를 만들고 있습니다. 추가 요청을 올렸더니 "확인 필요"가 나왔고, '
                '이유에 GHSA-6c5p-j8vq-pqhj와 GHSA-cjwg-qfpm-7377이 있습니다.\n\n'
                '3.4.0 이상으로 올리면 해결되나요, 아니면 PyJWT로 바꾸는 게 나을까요? 토큰은 HS256으로 서명하고 확인하는 것만 씁니다.',
        'comments': [
            (1, '적어 주신 두 개는 3.4.0에서 고쳐졌습니다. 다만 3.5.0에도 GHSA-3qf3-8w2g-rqmx가 남아 있고, '
                '함께 설치되는 ecdsa에도 고친 버전이 없는 GHSA-wj6h-64fc-37mp가 있습니다.\n\n'
                'HS256만 쓴다면 PyJWT로 바꾸는 것도 방법입니다. 바꿀 때는 algorithms를 꼭 적어야 해요.\n'
                '```python\njwt.decode(token, key, algorithms=["HS256"])\n```', 12, [
                    (2, '암호화된 토큰(JWE)은 안 쓰니까 바꿔도 되겠네요.', 30),
                    (1, '네. JWE를 쓴다면 PyJWT는 지원하지 않아서 다른 패키지를 찾아야 합니다.', 41),
                    (2, '바꾸고 로그인 테스트 통과했습니다. 감사합니다!', 190),
                ]),
            (7, '바꾼 뒤에는 requirements.txt에서 python-jose 줄을 지우는 것도 잊지 마세요. 남아 있으면 ecdsa가 계속 깔립니다.', 240, []),
        ],
    },
    {
        'author': 3, 'outcome': 'question', 'at': (4, 9, 40), 'views': 188, 'likes': [6], 'extra_likes': 11,
        'platforms': ['windows'],
        'title': 'PowerShell에서 가상 환경 activate가 실행이 안 됩니다',
        'body': 'python -m venv .venv까지는 됐는데 .venv\\Scripts\\Activate.ps1을 실행하면 "이 시스템에서 스크립트를 실행할 수 없으므로"라고 나옵니다. '
                '제가 뭘 잘못 만든 걸까요?',
        'comments': [
            (8, '가상 환경은 잘 만들어졌고 PowerShell의 실행 정책 때문이에요. 파이썬 공식 문서에도 나오는 방법인데, 아래처럼 지금 사용자에게만 풀면 됩니다.\n'
                '```powershell\nSet-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser\n```\n'
                '학교나 회사 PC라서 정책을 못 바꾸면 activate 없이 .venv\\Scripts\\python.exe를 직접 불러도 됩니다.', 8, [
                    (3, '바로 됐어요. activate를 안 해도 되는 줄은 몰랐네요.', 19),
                ]),
        ],
    },
    {
        'author': 8, 'outcome': 'info', 'at': (5, 23, 2), 'views': 97, 'likes': [3, 6], 'extra_likes': 12,
        'title': 'pip 대신 python -m pip을 쓰면 헷갈릴 일이 줄어요',
        'body': '파이썬이 여러 개 깔린 PC에서는 pip 명령이 내가 실행하는 python과 다른 곳을 가리킬 수 있습니다.\n\n'
                '```powershell\npython -m pip install requests\npython -c "import sys; print(sys.executable)"\n```\n\n'
                '이렇게 하면 지금 python에 설치되고, 둘째 줄로 그 python이 어디 있는지도 확인할 수 있어요.',
        'comments': [],
    },
    {
        'author': 6, 'outcome': 'question', 'at': (6, 14, 27), 'views': 312, 'likes': [1, 3, 8], 'extra_likes': 20,
        'title': '설치했는데 ModuleNotFoundError가 납니다',
        'body': 'pip install로 설치가 성공했다고 나왔는데 실행하면 아래처럼 나옵니다.\n\n'
                '```\nModuleNotFoundError: No module named \'requests\'\n```\n\n'
                'VS Code에서 실행 버튼으로 돌리고 있어요.',
        'comments': [
            (3, '설치한 python과 실행하는 python이 다를 가능성이 커요. 코드 맨 위에 이 두 줄을 넣고 실행해 보세요.\n'
                '```python\nimport sys\nprint(sys.executable)\n```', 6, [
                    (6, 'C:\\Users 밑의 파이썬이 나오네요. 저는 .venv에 설치했는데요.', 15),
                    (3, '그럼 VS Code가 .venv를 안 쓰고 있는 거예요. 명령 팔레트에서 Python: Select Interpreter를 누르고 .venv를 고르세요.', 22),
                    (6, '골랐더니 잘 됩니다. 터미널도 새로 열어야 하나요?', 29),
                    (3, '네, 새로 연 터미널부터 그 환경이 적용돼요.', 33),
                    (6, '확인했습니다. 감사합니다!', 40),
                ]),
            (8, '이름이 다른 패키지도 있으니 같이 알아 두면 좋아요. pillow는 import PIL, pyyaml은 import yaml입니다.', 75, []),
        ],
    },
    {
        'author': 7, 'outcome': 'info', 'at': (7, 11, 50), 'views': 164, 'likes': [1, 2, 4, 5], 'extra_likes': 14,
        'title': '설치 이름과 import 이름이 다른 패키지 모음',
        'body': '자주 헷갈려서 적어 둡니다. 왼쪽이 pip install에 쓰는 이름, 오른쪽이 코드에서 import하는 이름입니다.\n\n'
                '```\nbeautifulsoup4        bs4\npillow                PIL\npyyaml                yaml\npyjwt                 jwt\n'
                'python-dotenv         dotenv\ndjangorestframework   rest_framework\ndjango-cors-headers   corsheaders\nopencv-python         cv2\n```\n\n'
                'import 이름 그대로 설치하면 다른 패키지가 깔릴 수 있으니 조심하세요.',
        'comments': [
            (6, 'pip install jwt 했다가 왜 안 되나 했는데 이거였군요.', 130, [
                (7, '네, PyJWT를 쓰려면 jwt를 지우고 pyjwt를 설치해야 합니다.', 141),
            ]),
        ],
    },
    {
        'author': 4, 'outcome': 'conflict', 'at': (8, 22, 18), 'views': 256, 'likes': [3, 5, 6],
        'python_version': '3.12', 'package': 'pyyaml', 'package_version': '6.0',
        'title': 'Python 3.12에서 PyYAML 6.0 설치가 빌드 중에 실패해요',
        'body': '작년에 만든 프로젝트를 새 PC(Python 3.12)에 설치하는데 pyyaml==6.0에서 멈춥니다. 오류에는 AttributeError: cython_sources가 보여요.\n\n'
                '예전 PC(3.10)에서는 아무 문제 없었습니다.',
        'comments': [
            (5, '6.0에는 3.12용 wheel이 없어서 소스로 빌드하려다 실패하는 거예요. 3.12 wheel이 있는 6.0.1 이상으로 올리면 됩니다.', 34, [
                (4, '6.0.3으로 올리니까 바로 설치됐습니다.', 58),
            ]),
            (2, '파이썬 버전을 올릴 때는 고정해 둔 패키지가 그 버전용 wheel을 내는지 먼저 보면 이런 일이 줄어요.', 90, []),
        ],
    },
    {
        'author': 5, 'outcome': 'info', 'at': (9, 13, 33), 'views': 121, 'likes': [2, 7], 'extra_likes': 6,
        'title': 'requirements.txt와 lock 파일은 뭐가 다른지 정리',
        'body': 'requirements.txt에 이름만 적으면 설치하는 날에 따라 버전이 달라집니다. lock 파일(uv.lock, poetry.lock, pdm.lock 등)은 '
                '간접 의존성까지 정확한 버전을 적어 둬서 언제 설치해도 같은 조합이 됩니다.\n\n'
                '직접 쓰는 것만 느슨하게 적는 파일과, 실제 설치에 쓰는 고정 파일을 나눠 두면 관리가 편합니다.',
        'comments': [
            (8, 'pip만 쓴다면 pip freeze > requirements.txt로도 비슷하게 할 수 있어요. 다만 그 환경에 깔린 게 전부 들어갑니다.', 55, []),
        ],
    },
    {
        'author': 6, 'outcome': 'question', 'at': (10, 16, 8), 'views': 89, 'likes': [],
        'package': 'psycopg2-binary',
        'title': 'psycopg2 설치하다가 pg_config를 찾을 수 없다고 합니다',
        'body': 'Django에서 PostgreSQL을 연결하려고 pip install psycopg2를 했더니 pg_config executable not found가 나옵니다. '
                'PostgreSQL을 따로 깔아야 하나요?',
        'comments': [
            (4, 'psycopg2는 소스에서 빌드할 때 PostgreSQL 개발 도구가 필요해요. 개발용이라면 미리 빌드된 psycopg2-binary를 설치하면 됩니다. '
                '운영 서버에는 psycopg2 문서가 소스 빌드를 권하니 그 점은 알아 두세요.', 17, []),
        ],
    },
    {
        'author': 2, 'outcome': 'security', 'at': (11, 20, 45), 'views': 204, 'likes': [1, 4, 7, 8],
        'package': 'requests', 'package_version': '2.31.0', 'vulnerability': 'GHSA-9hjg-9r4m-mvj7',
        'title': 'requests 2.31.0을 쓰고 있다면 한 번 확인하세요',
        'body': '2.31.0 뒤에 알려진 취약점이 더 나왔습니다.\n\n'
                '- GHSA-9wx4-h78v-vm56: 2.32.0에서 수정\n- GHSA-9hjg-9r4m-mvj7: 2.32.4에서 수정\n- GHSA-gc5v-m9x4-r6x2: 2.33.0에서 수정\n\n'
                '2.33.0은 Python 3.10 이상이 필요해서, 3.9를 쓰는 곳은 파이썬부터 올려야 합니다.',
        'comments': [
            (5, '팀에 3.9 서버가 하나 있었는데 덕분에 먼저 확인했어요.', 65, []),
            (1, 'requests만 올리고 끝내지 말고 urllib3도 같이 보세요. 2.8.0에서 여러 개가 고쳐졌습니다.', 108, []),
        ],
    },
    {
        'author': 3, 'outcome': 'info', 'at': (12, 10, 12), 'views': 76, 'likes': [6],
        'title': '가상 환경 폴더 이름은 팀에서 .venv로 맞추는 게 편해요',
        'body': '사람마다 venv, env, myenv로 만들면 .gitignore에 다 적어야 하고 안내 문서도 달라집니다. .venv로 정해 두면 '
                'VS Code도 잘 찾고, 명령을 그대로 복사해 쓸 수 있어요.\n\n'
                '```\npython -m venv .venv\n```',
        'comments': [],
    },
    {
        'author': 8, 'outcome': 'conflict', 'at': (13, 15, 56), 'views': 147, 'likes': [2, 4], 'extra_likes': 18,
        'title': 'ResolutionImpossible 메시지 읽는 법',
        'body': 'pip install에서 ResolutionImpossible이 나오면 겁먹지 말고 그 위의 줄을 보세요. "The conflict is caused by:" 아래에 '
                '누가 무엇을 요구하는지 적혀 있습니다.\n\n'
                '보통은 내가 ==로 고정한 줄 하나가 다른 패키지의 요구 범위를 벗어난 경우입니다. 그 고정을 풀고 다시 설치해 보면 원인이 금방 좁혀져요.\n\n'
                '설치한 뒤에는 pip check로 어긋난 것이 없는지 확인할 수 있습니다.',
        'comments': [
            (6, '맨 아래 줄만 보고 있었어요. 위를 봐야 하는군요.', 210, []),
        ],
    },
    {
        'author': 4, 'outcome': 'question', 'at': (14, 19, 31), 'views': 133, 'likes': [],
        'python_version': '3.10', 'package': 'django', 'package_version': '6.0.11',
        'title': 'Django 6.0이 설치 목록에 안 보이는 이유가 뭘까요?',
        'body': 'pip install django==6.0.11을 했더니 그런 버전이 없다고 합니다. PyPI에는 분명히 있는데 제 PC에서만 안 보여요. Python은 3.10입니다.',
        'comments': [
            (2, 'Django 6.0부터는 Python 3.12 이상이 필요해요. pip은 지금 파이썬에 맞지 않는 버전을 후보에서 빼기 때문에 "없다"고 보입니다. '
                '3.10을 유지해야 하면 5.2 계열을 쓰세요.', 9, [
                    (4, '그렇군요. 5.2.20으로 갑니다.', 21),
                ]),
        ],
    },
    {
        'author': 1, 'outcome': 'security', 'at': (15, 8, 20), 'views': 289, 'likes': [2, 3, 5, 6, 7, 8], 'extra_likes': 8,
        'package': 'django', 'vulnerability': 'GHSA-c7wh-8726-4mmj',
        'title': 'Django SQL 인젝션(GHSA-c7wh-8726-4mmj) 수정 버전 정리',
        'body': '심각도가 CRITICAL인 항목이라 공유합니다. 고쳐진 버전은 계열마다 다릅니다.\n\n'
                '```\n5.2 계열  5.2.20\n6.0 계열  6.0.11\n6.1 계열  6.1.4\n```\n\n'
                '쓰던 계열 안에서 올리면 바꿀 것이 가장 적습니다.',
        'comments': [
            (7, '저희는 5.2라서 5.2.20으로 올렸고 테스트는 그대로 통과했어요.', 47, []),
            (4, '6.0 쓰는 분들은 파이썬이 3.12 이상인지도 같이 보세요.', 83, []),
        ],
    },
    {
        'author': 5, 'outcome': 'conflict', 'at': (16, 17, 3), 'views': 118, 'likes': [1],
        'title': '같은 패키지가 requirements.txt와 Dockerfile에 다른 버전으로 적혀 있었어요',
        'body': '로컬에서는 잘 되는데 배포한 곳에서만 동작이 달라서 한참 찾았습니다. Dockerfile 안의 pip install 줄에 gunicorn==20.1.0이 따로 '
                '적혀 있었고 requirements.txt에는 22.0.0이 있었어요.\n\n'
                'Dockerfile에서는 버전을 따로 적지 말고 파일을 읽게 하는 게 안전합니다.\n'
                '```dockerfile\nCOPY requirements.txt .\nRUN pip install -r requirements.txt\n```',
        'comments': [
            (8, '게다가 gunicorn 20.1.0은 요청 밀반입 취약점도 있어요. GHSA-w3h3-4rj7-4ph4, GHSA-hc5x-x2vx-497g 둘 다 22.0.0에서 고쳐졌습니다.', 36, [
                (5, '그건 몰랐네요. 바로 맞췄습니다.', 52),
            ]),
        ],
    },
    {
        'author': 6, 'outcome': 'question', 'at': (17, 21, 49), 'views': 265, 'likes': [3, 7], 'extra_likes': 7,
        'platforms': ['windows', 'linux'],
        'title': '팀원은 Windows, 서버는 Linux인데 pip freeze 결과를 그대로 써도 되나요?',
        'body': 'Windows에서 pip freeze로 만든 requirements.txt를 Linux 서버에 설치했더니 pywin32에서 실패했습니다. 보통 어떻게 하시나요?',
        'comments': [
            (5, 'pywin32는 Windows 전용이라 그래요. freeze는 그 PC에 깔린 걸 조건 없이 적습니다.', 14, [
                (6, '그럼 그 줄만 지우면 되나요?', 23),
                (5, '지워도 되지만 Windows 팀원에게 필요하면 조건을 붙이세요.\n```\npywin32; sys_platform == "win32"\n```', 31),
                (6, '이렇게 적으면 Linux에서는 건너뛰는 거죠?', 44),
                (5, '맞아요. 조건이 안 맞는 줄은 pip이 설치하지 않습니다.', 49),
                (6, '해결됐어요. 앞으로 freeze 결과는 한 번 읽어 보고 올릴게요.', 120),
            ]),
            (2, '애초에 직접 쓰는 패키지만 손으로 적고, 고정은 lock 도구에 맡기면 이런 게 덜 생깁니다.', 95, []),
        ],
    },
    {
        'author': 7, 'outcome': 'security', 'at': (18, 12, 6), 'views': 171, 'likes': [2, 8], 'extra_likes': 5,
        'package': 'pyyaml', 'vulnerability': 'GHSA-8q59-q68h-6hv4',
        'title': 'yaml.load 대신 yaml.safe_load를 쓰세요',
        'body': '설정 파일 읽는 코드에서 yaml.load를 발견했습니다. 믿을 수 없는 내용을 읽으면 코드가 실행될 수 있어요.\n\n'
                '```python\nimport yaml\n\nwith open("config.yml", encoding="utf-8") as file:\n    config = yaml.safe_load(file)\n```\n\n'
                '버전도 5.4 미만이면 GHSA-8q59-q68h-6hv4에 해당하니 함께 올리세요.',
        'comments': [
            (3, '검색해 보니 저희 코드에도 한 군데 있었네요.', 140, []),
        ],
    },
    {
        'author': 2, 'outcome': 'info', 'at': (19, 9, 15), 'views': 68, 'likes': [],
        'title': 'constraints 파일로 간접 의존성 버전만 묶어 두기',
        'body': '직접 쓰지 않는 패키지까지 requirements.txt에 적으면 무엇이 진짜 필요한지 흐려집니다. 버전 제한만 따로 파일에 적고 '
                '-c로 넘기면 설치 대상은 늘지 않고 버전만 맞춰집니다.\n\n'
                '```\npip install -r requirements.txt -c constraints.txt\n```',
        'comments': [],
    },
    {
        'author': 8, 'outcome': 'security', 'at': (20, 14, 41), 'views': 156, 'likes': [1, 5],
        'package': 'pillow', 'vulnerability': 'GHSA-5x8w-8jj5-q52h',
        'title': '이미지 업로드를 받는 서비스라면 Pillow 버전 확인하세요',
        'body': 'FlashPix 이미지 해석에서 힙 버퍼 오버플로가 나는 GHSA-5x8w-8jj5-q52h(CRITICAL)가 13.0.0에서 고쳐졌습니다. '
                '사용자가 올린 파일을 그대로 여는 곳이라면 우선순위를 높게 두는 게 좋겠습니다.',
        'comments': [
            (6, '13.0.0은 주 버전이 바뀐 건데 코드가 깨지진 않을까요?', 28, [
                (8, '바뀐 점을 릴리스 노트에서 확인하고, 이미지 처리 테스트를 돌려 본 뒤 올리는 걸 추천해요.', 39),
                (6, '네, 테스트 먼저 만들어 볼게요.', 47),
            ]),
        ],
    },
    {
        'author': 4, 'outcome': 'question', 'at': (21, 11, 24), 'views': 54, 'likes': [],
        'title': '패키지가 유지보수되고 있는지 어떻게 판단하세요?',
        'body': '비슷한 일을 하는 패키지가 두 개 있을 때 저는 최근 릴리스 날짜와 지원하는 파이썬 버전을 봅니다. 다들 또 어떤 걸 보시나요?',
        'comments': [],
    },
    {
        'author': 5, 'outcome': 'security', 'at': (21, 22, 7), 'views': 92, 'likes': [2],
        'package': 'urllib3',
        'title': '직접 설치하지 않은 패키지에서 취약점이 나올 때',
        'body': 'urllib3를 적은 적이 없는데 취약점 목록에 나와서 당황했습니다. requests가 데려온 간접 의존성이더라고요.\n\n'
                '이럴 때는 상위 패키지를 올리거나, 요구 범위 안에서 urllib3 최소 버전을 적으면 됩니다.\n```\nurllib3>=2.8.0\n```',
        'comments': [
            (1, '적기 전에 상위 패키지가 그 버전을 허용하는지 꼭 확인하세요. 범위 밖이면 설치가 안 됩니다.', 63, []),
        ],
    },
    {
        'author': 3, 'outcome': 'conflict', 'at': (22, 10, 30), 'views': 83, 'likes': [6, 7],
        'python_version': '3.10', 'package': 'pandas', 'package_version': '3.1.2',
        'title': '팀원 한 명만 pandas 설치가 안 되던 이유',
        'body': '저희 셋은 잘 되는데 한 명만 pandas==3.1.2를 못 찾았습니다. 알고 보니 그 PC만 Python 3.10이었어요. pandas 3 계열은 3.11 이상이 필요합니다.\n\n'
                '팀에서 파이썬 버전부터 맞추고 문서에 적어 두기로 했습니다.',
        'comments': [
            (4, '버전 안 맞을 때 오류 메시지가 "그런 버전 없음"으로만 보여서 더 헷갈리죠.', 45, []),
        ],
    },
    {
        'author': 1, 'outcome': 'info', 'at': (22, 15, 30), 'views': 109, 'likes': [2, 3],
        'title': 'requirements.txt에 버전을 꼭 ==로 적어야 하는지에 대해',
        'body': '팀 프로젝트에서 requirements.txt에 requests처럼 이름만 적어 두었더니, 일주일 뒤에 설치한 팀원은 다른 버전이 깔렸습니다.\n\n'
                '같은 버전을 쓰려면 ==로 고정하고, 업데이트는 날을 정해서 하는 것으로 정했습니다.',
        'legacy_title': 'requirements.txt에 버전을 꼭 ==로 적어야 하나요?',
        'comments': [
            (2, '고정한 버전은 저절로 올라가지 않습니다. 나중에 취약점이 알려져도 그대로이니 가끔 다시 분석하고, '
                '버전을 바꾼 뒤에는 테스트를 돌려 보세요.', 2, []),
        ],
    },
    {
        'author': 7, 'outcome': 'question', 'at': (23, 13, 12), 'views': 37, 'likes': [],
        'title': '안 쓰는 패키지는 어떻게 골라내시나요?',
        'body': 'requirements.txt가 80줄이 넘었는데 절반은 왜 넣었는지 모르겠습니다. 하나씩 지워 보는 방법 말고 좋은 방법이 있을까요?',
        'comments': [
            (5, '저는 코드에서 import를 먼저 검색해서 후보를 뽑고, 새 가상 환경에 남길 것만 설치해 테스트를 돌립니다. '
                '설정 파일에서만 쓰는 패키지도 있으니 import가 없다고 바로 지우지는 마세요.', 52, []),
        ],
    },
    {
        'author': 8, 'outcome': 'info', 'at': (23, 20, 4), 'views': 21, 'likes': [3],
        'title': '설치 전에 어떤 버전이 있는지 보고 싶을 때',
        'body': 'pip으로도 지금 파이썬에 설치할 수 있는 버전 목록을 볼 수 있어요. 아직 실험 기능이라는 경고가 나올 수 있습니다.\n\n'
                '```\npython -m pip index versions requests\n```',
        'comments': [],
    },
    {
        'author': 9, 'outcome': 'info', 'at': (12, 23, 18), 'views': 402, 'likes': [4], 'extra_likes': 2,
        'title': '버전 고정 그만하고 그냥 최신 쓰면 안 되나요?',
        'body': '솔직히 ==로 다 박아 두면 몇 달 뒤에 올릴 때 한꺼번에 터지잖아요. 저는 이름만 적고 항상 최신을 씁니다. '
                '그때그때 조금씩 고치는 게 훨씬 편해요. 반박 환영합니다.',
        'comments': [
            (2, '반박합니다. 어제 되던 배포가 오늘 안 되면 원인을 어디서 찾으실 건가요? 코드는 그대로인데 패키지만 바뀝니다.', 7, [
                (9, '그건 테스트가 잡아 주죠.', 11),
                (2, '테스트는 잡아 주지만 되돌릴 버전을 모르잖아요. 어제 뭐가 깔렸는지 적어 둔 게 없으니까요.', 16),
                (9, '음… 그건 인정. 그래도 1년씩 묵히는 것보단 낫지 않나요.', 24),
                (2, '그러니까 고정하고, 올리는 날을 정하자는 거예요. 고정과 방치는 다릅니다.', 29),
            ]),
            (5, '두 분 말을 합치면 이렇게 됩니다. 배포에는 lock 파일이나 ==로 고정하고, 주기적으로 새 버전으로 올려 테스트한 뒤 다시 고정하기.', 45, [
                (9, '정리 감사합니다. lock은 써 볼게요. 최신은 포기 못 합니다.', 61),
            ]),
            (6, '초보라 구경만 했는데 "고정"과 "방치"가 다르다는 말이 도움이 됐어요.', 130, []),
        ],
    },
    {
        'author': 10, 'outcome': 'security', 'at': (17, 8, 55), 'views': 357, 'likes': [2, 5, 7], 'extra_likes': 6,
        'title': '취약점 알림, "우리는 그 기능 안 써요"로 넘기지 마세요',
        'body': '안 쓰는 기능이라 괜찮다고 닫아 둔 알림이 나중에 그 기능을 쓰기 시작하면 그대로 구멍이 됩니다. '
                '고친 버전이 있으면 올리는 게 원칙이고, 못 올리면 왜 못 올리는지와 다시 볼 날짜를 적어 두세요.',
        'comments': [
            (1, '원칙은 동의하는데, 금요일 밤에 주 버전 올리는 건 반대입니다. 영향 범위부터 보고 순서를 정해야죠.', 22, [
                (10, '미루는 건 괜찮아요. 기록 없이 미루는 게 문제입니다.', 35),
                (1, '그건 맞습니다. 저희는 이슈에 날짜 박아 둡니다.', 41),
                (10, '그거면 충분해요.', 44),
                (9, '그냥 평소에 최신 쓰면 이런 고민이 없는데요.', 70),
                (10, '최신 버전에도 새 취약점은 올라옵니다. 그래서 다시 확인하는 겁니다.', 76),
            ]),
        ],
    },
    {
        'author': 9, 'outcome': 'conflict', 'at': (20, 1, 12), 'views': 198, 'likes': [], 'extra_likes': 1,
        'title': '새 파이썬 나오자마자 올렸다가 설치가 전부 멈췄습니다',
        'body': '새 버전은 못 참아서 바로 올렸는데, 몇몇 패키지가 소스 빌드로 넘어가면서 컴파일러를 찾더라고요. 저만 이런가요?',
        'comments': [
            (4, '저만 겪는 줄 알았네요. 새 파이썬용 wheel이 아직 안 나온 패키지는 소스로 빌드하려고 해요.', 540, [
                (9, '그럼 기다려야 하나요?', 552),
                (4, '급하지 않으면 한 단계 아래 파이썬으로 가상 환경을 따로 만드는 게 빨라요.', 561),
            ]),
            (2, '그래서 파이썬 버전도 고정하는 겁니다.', 600, [
                (9, '또 고정 얘기…', 615),
            ]),
        ],
    },
]
