"""고른 항목의 템플릿을 하나의 .gitignore로 합친다. 외부를 조회하지 않는다.

템플릿은 github/gitignore(CC0-1.0)를 저장해 둔 data/templates.json과, 거기에 없어 직접 적은 EXTRA이다.
"""

import json
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).parent / 'data' / 'templates.json'
MAX_TEMPLATES = 30

# 화면과 결과 파일에 나오는 순서. 바탕이 되는 언어가 도구보다 먼저 나온다.
CATEGORIES = ('os', 'editor', 'agent', 'language', 'tool')
OS = {'windows', 'macos', 'linux'}
EDITORS = {
    'anjuta', 'cloud9', 'cursor', 'darteditor', 'dreamweaver', 'eclipse', 'eiffelstudio', 'emacs', 'ensime', 'espresso',
    'flexbuilder', 'jdeveloper', 'jetbrains', 'kate', 'kdevelop4', 'lazarus', 'metals', 'momentics', 'monodevelop',
    'netbeans', 'notepadpp', 'redcar', 'slickedit', 'stm32cubeide', 'sublimetext', 'textmate', 'vim', 'visualstudio',
    'visualstudiocode', 'xcode', 'zed',
}
AGENTS = {'agents', 'claude-code', 'gemini-cli', 'aider'}
LANGUAGES = {
    'actionscript', 'ada', 'agda', 'al', 'ballerina', 'c', 'clojure', 'commonlisp', 'coq', 'cpp', 'cuda', 'd', 'dart',
    'delphi', 'dotnet', 'elisp', 'elixir', 'elm', 'erlang', 'fancy', 'fortran', 'gleam', 'go', 'haskell', 'haxe', 'idris',
    'java', 'julia', 'kotlin', 'lean', 'lua', 'luau', 'matlab', 'mercury', 'modelica', 'moonbit', 'nim', 'node', 'objectivec',
    'ocaml', 'octave', 'opa', 'perl', 'processing', 'purescript', 'python', 'r', 'racket', 'raku', 'rescript', 'ruby',
    'rust', 'rux', 'scala', 'scheme', 'smalltalk', 'solidityremix', 'stata', 'swift', 'tex', 'vba', 'xojo', 'zephir', 'zig',
}

# github/gitignore에 없는 항목. base의 규칙을 함께 넣는다.
EXTRA = {
    'django': {
        'name': 'Django', 'base': 'python',
        'content': '# 사용자가 올린 파일과 collectstatic으로 모은 파일\nmedia/\nstaticfiles/\n\n# 로컬 데이터베이스\n*.sqlite3\n*.sqlite3-journal',
    },
    'vite': {
        'name': 'Vite', 'base': 'node',
        'content': '# 빌드 결과와 개인 설정\ndist/\ndist-ssr/\n*.local',
    },
    # AI 에이전트별 항목은 github/gitignore의 Agents 템플릿에서 주석이 아닌 규칙만 나눈 것이다.
    'claude-code': {
        'name': 'Claude Code',
        'content': '# 개인 설정, 로그, 작업 트리\n.claude/*.local.json\n.claude/**/*.log\n.claude/worktrees/\nCLAUDE.local.md',
    },
    'gemini-cli': {'name': 'Gemini CLI', 'content': 'gemini-debug.log\n.gemini-clipboard/'},
    'aider': {
        'name': 'Aider',
        'content': '.aider.input.history\n.aider.chat.history.md\n.aider.llm.history\n.aider.tags.cache.v*',
    },
}

NAMES = {
    'node': 'Node.js', 'visualstudiocode': 'Visual Studio Code', 'visualstudio': 'Visual Studio', 'dotnet': '.NET',
    'nextjs': 'Next.js', 'nestjs': 'NestJS', 'bun': 'Bun', 'agents': 'AI 에이전트 공통', 'sublimetext': 'Sublime Text',
    'notepadpp': 'Notepad++', 'unrealengine': 'Unreal Engine', 'githubpages': 'GitHub Pages', 'microsoftoffice': 'Microsoft Office',
}

# 이름으로 찾기 어려운 말. 화면에서 검색할 때만 쓴다.
ALIASES = {
    'windows': ['윈도우', '윈도'], 'macos': ['맥', '맥북', 'mac', 'osx'], 'linux': ['리눅스', 'ubuntu', '우분투'],
    'python': ['파이썬', 'Flask', 'FastAPI', 'Jupyter', 'Streamlit', 'Scrapy', 'Celery', 'uv', 'Poetry'],
    'django': ['장고', 'DRF'], 'node': ['자바스크립트', '타입스크립트', 'JavaScript', 'TypeScript', 'Express', 'npm', '노드'],
    'vite': ['Vue', 'React', 'Svelte', '뷰', '리액트', '비트'], 'nextjs': ['React', '리액트'], 'nestjs': ['네스트'],
    'java': ['자바'], 'gradle': ['Spring', '스프링'], 'maven': ['Spring', '스프링'], 'kotlin': ['코틀린'], 'c': ['씨언어'],
    'cpp': ['씨플플'], 'dotnet': ['C#', 'csharp', '닷넷'], 'go': ['Golang', '고랭'], 'rust': ['러스트'], 'ruby': ['루비'],
    'swift': ['스위프트', 'iOS'], 'dart': ['다트'], 'flutter': ['플러터'], 'android': ['안드로이드'],
    'visualstudiocode': ['VS Code', 'vscode', '비주얼 스튜디오 코드'], 'visualstudio': ['비주얼 스튜디오', 'C#'],
    'jetbrains': ['PyCharm', 'IntelliJ', 'WebStorm', 'CLion', 'Android Studio', '파이참', '인텔리제이'], 'eclipse': ['이클립스'],
    'agents': ['AI', '에이전트', 'LLM', 'Codex', 'Copilot', 'ChatGPT', 'GPT'], 'unity': ['유니티'],
    'claude-code': ['Claude', '클로드', 'AI', 'LLM'], 'gemini-cli': ['Gemini', '제미나이', 'AI', 'LLM'],
    'aider': ['AI', 'LLM'],
    'unrealengine': ['언리얼'], 'laravel': ['PHP', '라라벨'], 'composer': ['PHP'], 'wordpress': ['PHP', '워드프레스'],
    'rails': ['레일즈'], 'terraform': ['테라폼'], 'vim': ['빔', 'Neovim'], 'tex': ['LaTeX', '라텍'],
}

# 검색하기 전에 먼저 보여 줄 항목
POPULAR = (
    'windows', 'macos', 'linux', 'visualstudiocode', 'jetbrains', 'cursor', 'vim', 'eclipse', 'visualstudio',
    'python', 'node', 'java', 'kotlin', 'c', 'cpp', 'dotnet', 'go', 'rust',
    'django', 'vite', 'nextjs', 'gradle', 'android', 'flutter', 'unity', 'claude-code', 'gemini-cli', 'aider', 'agents',
)

# Python 규칙의 lib/가 웹 화면의 소스 폴더까지 빼지 않게 한다.
WEB = {'node', 'vite', 'nextjs', 'nestjs', 'angular', 'bun', 'deno'}
KEEP_SOURCE = '# Python의 lib/ 규칙이 화면 소스인 src/lib까지 빼지 않게 함\n!**/src/lib/'

# 뒤에 적은 규칙이 이기므로 항상 마지막에 넣는다.
SECRETS = """# 환경 변수. 값을 비운 .env.example만 올린다.
.env
.env.*
!.env.example

# 인증서와 개인 키
*.pem
*.key
*.p12
*.pfx
id_rsa
id_ed25519"""


@lru_cache(maxsize=1)
def _data():
    return json.loads(DATA_FILE.read_text(encoding='utf-8'))


def _category(key):
    if key in OS:
        return 'os'
    if key in EDITORS:
        return 'editor'
    if key in AGENTS:
        return 'agent'
    return 'language' if key in LANGUAGES else 'tool'


@lru_cache(maxsize=1)
def library():
    """{키: {name, category, content, base}}. 분류와 이름 순서로 정렬한다."""
    items = {}
    for key, template in {**_data()['templates'], **EXTRA}.items():
        items[key] = {
            'name': NAMES.get(key, template['name']), 'category': _category(key),
            'content': template['content'], 'base': template.get('base'),
        }
    return dict(sorted(items.items(), key=lambda item: (
        CATEGORIES.index(item[1]['category']), item[1]['name'].lower())))


def source():
    return {name: _data()[name] for name in ('source', 'license', 'commit')}


def _without_repeats(content, seen):
    """이미 나온 규칙을 뺀다. 규칙이 모두 빠진 문단은 설명도 함께 뺀다.

    ! 규칙 뒤에 같은 규칙이 다시 나오면 결과가 달라질 수 있어, 그때부터 다시 센다.
    이름에 \\r이 든 macOS 규칙 두 줄은 붙여 넣을 때 줄이 갈라져 다른 규칙이 되므로 넣지 않는다.
    """
    blocks, block = [], []

    def close():
        rules = [line for line, _ in block if line and not line.startswith('#')]
        kept = [line for line, is_new in block if is_new]
        if kept and (not rules or any(not line.startswith('#') for line in kept)):
            blocks.append('\n'.join(kept))
        block.clear()

    for line in content.split('\n'):
        if '\r' in line:
            continue
        if not line.strip():
            close()
        elif line.startswith('#'):
            block.append((line, True))
        elif line.startswith('!'):
            seen.clear()
            block.append((line, True))
        else:
            block.append((line, line not in seen))
            seen.add(line)
    close()
    return '\n\n'.join(blocks)


def build(keys, venv=''):
    """고른 항목을 합친 내용과, 바탕까지 포함해 실제로 넣은 키. venv는 가상환경 폴더 이름."""
    items = library()
    chosen = set(keys) | {items[key]['base'] for key in keys if items[key]['base']}
    included = [key for key in items if key in chosen]
    seen = set()
    parts = [f'# 깔래말래에서 만든 .gitignore\n# 템플릿 출처: {_data()["source"]} ({_data()["license"]})']
    for key in included:
        content = _without_repeats(items[key]['content'], seen)
        if content:
            parts.append(f'### {items[key]["name"]} ###\n{content}')
    if 'python' in chosen and chosen & WEB:
        parts.append(KEEP_SOURCE)
    # .venv와 venv는 늘 넣고, 적은 이름이 있으면 더한다. 앞에서 이미 나온 것은 다시 적지 않는다.
    folders = [name for name in dict.fromkeys(('.venv', 'venv', venv)) if name and not {name, f'{name}/'} & seen]
    if folders:
        parts.append('### 가상환경 폴더 ###\n' + '\n'.join(f'{name}/' for name in folders))
    parts.append(f'### 비밀 파일 ###\n{SECRETS}')
    return '\n\n'.join(parts) + '\n', included
