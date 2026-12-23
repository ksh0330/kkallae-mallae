"""requirements.txt가 아닌 설치 파일을 requirements 줄로 바꾼다.

파일은 읽기만 한다. 적힌 명령을 실행하거나 다른 파일과 인터넷 주소를 열지 않는다.
바꾼 뒤에는 requirements.txt와 똑같이 저장하고 분석한다. 읽지 못한 항목은 버리지 않고 이유와 함께 남긴다.
"""

import re

from projects.validators import MAX_FILE_BYTES, MAX_LOCK_BYTES

from .common import Converted, UnreadableFile
from .conda import read_conda
from .dockerfile import read_dockerfile
from .pdm_lock import read_pdm_lock
from .pipfile_lock import read_pipfile_lock
from .poetry_lock import read_poetry_lock
from .pylock import read_pylock
from .pyproject import read_pyproject
from .uv_lock import read_uv_lock

# (파일 이름을 고르는 함수, 화면에 보여줄 형식 이름, 읽는 함수). 이름은 소문자로 비교한다.
_FORMATS = [
    (lambda name: name == 'pyproject.toml', 'pyproject.toml', read_pyproject),
    (lambda name: name == 'uv.lock', 'uv.lock', read_uv_lock),
    (lambda name: name == 'poetry.lock', 'poetry.lock', read_poetry_lock),
    (lambda name: name == 'pipfile.lock', 'Pipfile.lock', read_pipfile_lock),
    (lambda name: re.fullmatch(r'pylock(\.[^.]+)?\.toml', name), 'pylock.toml', read_pylock),
    (lambda name: name == 'pdm.lock', 'pdm.lock', read_pdm_lock),
    (lambda name: name.endswith(('.yml', '.yaml')), 'environment.yml', read_conda),
    (lambda name: name == 'dockerfile' or name.startswith('dockerfile.') or name.endswith('.dockerfile'), 'Dockerfile', read_dockerfile),
]
# 설정 파일이지만 지원하지 않는 형식. requirements 줄로 읽으면 엉뚱한 오류만 나온다.
_OTHER_CONFIG = ('.toml', '.lock', '.json', '.yml', '.yaml')

__all__ = ['Converted', 'UnreadableFile', 'convert', 'max_bytes']


def max_bytes(filename):
    """올릴 수 있는 크기. 바꾼 뒤의 내용은 어느 형식이든 MAX_FILE_BYTES까지이다."""
    name = (filename or '').lower()
    is_lock = any('lock' in label and matches(name) for matches, label, _ in _FORMATS)
    return MAX_LOCK_BYTES if is_lock else MAX_FILE_BYTES


def convert(filename, content):
    """Converted. requirements 형식으로 읽을 파일이면 None, 읽을 수 없으면 UnreadableFile."""
    name = (filename or '').lower()
    for matches, label, read in _FORMATS:
        if matches(name):
            result = Converted(label, content)
            read(content, result)
            result.finish()
            return result
    if name.endswith(_OTHER_CONFIG):
        supported = ', '.join(['requirements.txt', *(label for _, label, _ in _FORMATS)])
        raise UnreadableFile('unsupported_format', f'지원하지 않는 파일입니다. 올릴 수 있는 파일: {supported}')
    return None
