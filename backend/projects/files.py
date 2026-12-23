"""프로젝트가 지금 쓰는 의존성 파일의 묶음. 분석, 추가 요청 판정, 내보내기가 같은 묶음을 쓴다."""

import re
from dataclasses import replace

from analysis.requirements_parser import RequirementsFileError, parse_requirements

DEFAULT_NAME = 'requirements.txt'
MAX_TOTAL_LINES = 300  # 여러 파일을 합친 줄 수
_INCLUDE = re.compile(r'(?:pip install )?(?:-r|--requirement)[\s=]+(\S+)$')


def _included_name(text):
    """`-r requirements.txt`가 가리키는 파일 이름. 다른 줄이면 빈 문자열."""
    match = _INCLUDE.match(' '.join(text.split()))
    return match[1].strip('\'"').replace('\\', '/').rsplit('/', 1)[-1].casefold() if match else ''


def _line_count(content):
    return len(re.split(r'\r\n|\r|\n', content))


class FileSet:
    """최신순 파일 묶음. 파일이 하나이면 그 파일과 똑같이 동작한다.

    줄 번호는 첫 파일부터 이어서 센다. 그래서 첫 파일의 줄 번호는 원래와 같고, 나머지는 source_of()로 원래 위치를 찾는다.
    """

    def __init__(self, files):
        self.files = list(files)
        self.primary = self.files[0]
        self.pk, self.project_id = self.primary.pk, self.primary.project_id
        self._names = {file.display_name.casefold() for file in self.files}
        self.offsets, total = [], 0
        for file in self.files:
            self.offsets.append(total)
            total += _line_count(file.raw_content)
        self.total_lines = total

    @property
    def ids(self):
        return [file.pk for file in self.files]

    @property
    def main(self):
        """새 패키지를 적을 파일. requirements 형식으로 올린 파일을 먼저 쓴다."""
        return next((file for file in self.files if not file.format), self.primary)

    @property
    def raw_content(self):
        return '\n'.join(file.raw_content for file in self.files)

    @property
    def unread(self):
        """읽지 못한 항목. 묶음에 있는 파일을 가리키는 -r은 그 파일을 읽었으므로 뺀다."""
        several = len(self.files) > 1
        return [
            {**entry, 'file': file.display_name} if several else entry
            for file in self.files for entry in self.without_included(file.unread)]

    @property
    def has_unread_packages(self):
        return any(entry['is_package'] for entry in self.unread)

    def without_included(self, entries):
        """읽지 못한 항목 가운데 묶음에 있는 파일을 가리키는 -r을 뺀 것"""
        return [entry for entry in entries if not self._is_included(entry['text'])]

    def _is_included(self, text):
        return _included_name(text) in self._names

    def parse(self):
        """RequirementLine 목록. 줄 번호는 묶음 전체에서 하나뿐이다."""
        if len(self.files) > 1 and self.total_lines > MAX_TOTAL_LINES:
            raise RequirementsFileError(
                'too_many_total_lines', f'파일을 모두 합쳐 {MAX_TOTAL_LINES}줄 이하만 분석할 수 있습니다.')
        return [
            replace(line, line_number=line.line_number + offset)
            for file, offset in zip(self.files, self.offsets)
            for line in parse_requirements(file.raw_content) if not self._is_included(line.raw_line)]

    def source_of(self, line_number):
        """(파일, 그 파일에서의 줄 번호)"""
        index = max(i for i, offset in enumerate(self.offsets) if offset < line_number)
        return self.files[index], line_number - self.offsets[index]

    def files_with(self, name):
        """그 패키지를 적은 파일"""
        return [
            file for file in self.files
            if any(line.normalized_name == name for line in parse_requirements(file.raw_content))]

    def snapshot(self):
        """분석 기록에 남길 파일 정보. 내용은 raw_content의 first_line부터이다."""
        return [
            {'dependency_file': file.pk, 'name': file.display_name, 'format': file.format, 'first_line': offset + 1}
            for file, offset in zip(self.files, self.offsets)]


def as_file_set(files):
    return files if isinstance(files, FileSet) else FileSet([files])


def current_files(project):
    """이름마다 최신 파일 하나씩, 최신순. 뺀 파일은 넣지 않는다.

    이름을 기록하기 전에는 새 파일이 이전 파일을 대신했으므로, 이름이 없는 것은 가장 최근 하나만 쓴다.
    """
    found, has_unnamed = {}, False
    for file in project.dependency_files.all():
        if not file.name:
            if has_unnamed:
                continue
            has_unnamed = True
        found.setdefault(file.display_name.casefold(), file)
    return [file for file in found.values() if file.removed_at is None]


def current_file_set(project):
    """파일이 없으면 None."""
    files = current_files(project)
    return FileSet(files) if files else None
