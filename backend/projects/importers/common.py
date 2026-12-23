import re
import tomllib

from packaging.requirements import InvalidRequirement, Requirement

from analysis.requirements_parser import (
    MAX_LINES, PARSE_ERROR, UNSUPPORTED, RequirementsFileError, mask_urls, parse_requirements,
)

MAX_TEXT = 200
MAX_UNREAD = 100
MAX_PACKAGES = 3000  # lock 파일에 적힌 전체 패키지. 넘으면 읽지 않는다
MAX_READ = 1000  # 이보다 많으면 세지 않고 멈춘다

URL_REASON = '인터넷 주소나 내 컴퓨터의 폴더에서 설치하는 패키지라 PyPI 기록으로 확인할 수 없습니다.'
OTHER_INDEX_REASON = 'PyPI가 아닌 저장소에서 설치하는 패키지라 확인할 수 없습니다.'
SYNTAX_REASON = '패키지 이름이나 버전 조건을 읽을 수 없습니다.'
GROUP_REASON = '기본 설치에 들어가지 않는 묶음이라 넣지 않았습니다. 확인하려면 따로 올려 주세요.'
OPTION_REASON = '설치 옵션이나 다른 파일을 가리키는 줄이라 읽지 않았습니다.'
UNGROUPED_REASON = '개발용 묶음이 구분되어 있지 않은 파일이라 모든 패키지를 넣었습니다.'


class UnreadableFile(ValueError):
    """파일 전체를 읽을 수 없음. 메시지를 사용자에게 보여준다."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class Converted:
    """바꾼 결과. lines는 requirements 줄, unread는 읽지 못한 항목, python_version은 Dockerfile에 적힌 값."""

    def __init__(self, label, content):
        self.label, self.unread, self.python_version, self._seen = label, [], '', {}
        self.source_lines = content.splitlines()

    @property
    def lines(self):
        return list(self._seen)


    def _find_line(self, text):
        """따옴표 안에 그 값이 있는 첫 줄. 찾지 못하면 None."""
        return next((
            number for number, line in enumerate(self.source_lines, 1) if f'"{text}"' in line or f"'{text}'" in line), None)

    def skip(self, text, reason, *, is_package=True, line_number=None):
        """is_package는 실제로 설치되는 패키지를 확인하지 못했는지. 분석을 '일부 미확인'으로 만든다."""
        text = ' '.join(str(text).split())
        # 항목마다 파일을 다시 훑으므로 보여줄 만큼만 줄 번호를 찾는다.
        number = line_number or (self._find_line(text) if len(self.unread) < MAX_UNREAD else None)
        text = mask_urls(text)
        self.unread.append({
            'line_number': number, 'text': text if len(text) <= MAX_TEXT else f'{text[:MAX_TEXT - 1]}…',
            'reason': reason, 'is_package': is_package,
        })

    def add(self, text, *, shown=None, line_number=None):
        """requirements 한 줄. 분석과 같은 규칙으로 읽을 수 있는 것만 넣는다."""
        shown = text if shown is None else shown
        try:
            parsed = parse_requirements(text) if isinstance(text, str) and '\n' not in text else []
        except RequirementsFileError:
            parsed = []
        if len(parsed) != 1 or parsed[0].input_status == PARSE_ERROR or '===' in parsed[0].specifier or (
            re.search(r'\bextra\b', parsed[0].environment_marker)  # 함께 쓰지 않는 묶음의 조건. 줄로 옮기면 뜻이 달라진다
        ):
            self.skip(shown, SYNTAX_REASON, line_number=line_number)
        elif parsed[0].input_status == UNSUPPORTED:
            self.skip(shown, OPTION_REASON if text.startswith('-') else URL_REASON, line_number=line_number)
        else:
            [line] = parsed
            extras = f'[{",".join(line.extras)}]' if line.extras else ''
            marker = f' ; {line.environment_marker}' if line.environment_marker else ''
            line = f'{line.package_name}{extras}{line.specifier}{marker}'
            self._seen[line] = None
            if len(self._seen) > MAX_READ:
                raise UnreadableFile('too_many_lines', f'패키지가 {MAX_READ}개보다 많습니다. {MAX_LINES - 1}개까지 분석할 수 있습니다.')

    def finish(self):
        if not self.lines:
            first = next((entry for entry in self.unread if entry['is_package']), None)
            detail = f' {first["text"]}: {first["reason"]}' if first else ''
            raise UnreadableFile('no_requirements', f'{self.label}에서 분석할 패키지를 찾지 못했습니다.{detail}')
        if len(self.lines) > MAX_LINES - 1:  # 첫 줄은 설명이다
            raise UnreadableFile(
                'too_many_lines', f'패키지가 {len(self.lines)}개입니다. {MAX_LINES - 1}개까지 분석할 수 있습니다.')
        if len(self.unread) > MAX_UNREAD:
            rest = self.unread[MAX_UNREAD - 1:]
            self.unread[MAX_UNREAD - 1:] = [{
                'line_number': None, 'text': f'그 밖의 {len(rest)}개', 'reason': '읽지 못한 항목이 많아 줄였습니다.',
                'is_package': any(entry['is_package'] for entry in rest)}]

    @property
    def requirements_txt(self):
        header = f'# {self.label}에서 바꾼 내용입니다.'
        if self.unread:
            header += f' 넣지 못한 항목: {len(self.unread)}개'
        return '\n'.join([header, *self.lines]) + '\n'


def load_toml(content, label):
    try:
        return tomllib.loads(content)
    except (tomllib.TOMLDecodeError, RecursionError, ValueError):
        raise UnreadableFile('invalid_format', f'{label} 형식이 올바르지 않아 읽을 수 없습니다.') from None


def table(data, *keys):
    """중첩된 표. 없거나 표가 아니면 빈 dict."""
    for key in keys:
        data = data.get(key) if isinstance(data, dict) else None
    return data if isinstance(data, dict) else {}


def rows(value):
    """표의 목록. 종류가 다른 값은 뺀다."""
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def check_count(packages):
    if len(packages) > MAX_PACKAGES:
        raise UnreadableFile('too_many_lines', f'파일에 적힌 패키지가 {MAX_PACKAGES}개보다 많아 읽을 수 없습니다.')
    return packages


def requirement_name(text):
    try:
        return Requirement(text).name
    except (InvalidRequirement, RecursionError, TypeError):
        return ''
