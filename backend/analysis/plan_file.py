"""고른 버전을 적용한 의존성 파일 내용. 저장은 apply_to_files()만 한다."""

from django.db import transaction
from rest_framework import status

from config.exceptions import AppAPIException
from projects.files import current_file_set
from projects.models import DependencyFile, Project
from projects.requirements_text import apply_requirement
from projects.services import update_dependency_file
from projects.validators import find_content_problem

from .models import AnalysisRun
from .requirements_parser import RequirementsFileError, parse_requirements
from .resolver import RESOLVED, requirement_text


def set_version(content, name, version):
    """그 패키지의 줄을 `==version`으로 바꾼 내용. 줄이 없으면 그대로, 한 줄로 고칠 수 없으면 None."""
    lines = [line for line in parse_requirements(content) if line.normalized_name == name]
    if not lines:
        return content
    if len(lines) != 1:
        return None
    [line] = lines
    text = requirement_text(line, f'=={version}').removeprefix(line.normalized_name)
    return apply_requirement(content, f'{line.package_name}{text}')


def join_contents(names, contents):
    """여러 파일을 requirements.txt 하나로 합친 내용. 파일이 하나이면 그대로이다."""
    if len(contents) == 1:
        return contents[0]
    return '\n'.join(
        f'# {name}\n{content}' + ('' if content.endswith('\n') else '\n') for name, content in zip(names, contents))


def _apply(files, plan):
    contents, skipped = [file.raw_content for file in files], set()
    for change in plan['changes']:
        if not change['direct']:
            continue  # 딸려 오는 패키지는 파일에 더하지 않는다
        changed = [set_version(content, change['package'], change['to']) for content in contents]
        if None in changed or change.get('environments'):
            skipped.add(change['package'])  # 환경마다 버전이 달라 한 줄로 고칠 수 없다
            continue
        contents = changed
    names = [file.display_name for file in files]
    return {
        'strategy': plan['strategy'], 'requirements_txt': join_contents(names, contents), 'skipped': sorted(skipped),
        'files': [
            {'dependency_file': file.pk, 'name': file.display_name, 'requirements_txt': content}
            for file, content in zip(files, contents)]}


def run_files(run):
    """분석한 파일. 파일은 고칠 수 없으므로 분석 당시의 내용과 같다. 지워진 파일이 있으면 저장해 둔 내용으로 만든다."""
    found = DependencyFile.objects.in_bulk([pk for pk in run.file_ids if pk])
    if all(pk in found for pk in run.file_ids):
        return [found[pk] for pk in run.file_ids]
    return [DependencyFile(raw_content=run.snapshot_content)]


def plan_files(files, plans):
    """[{strategy, requirements_txt, skipped[], files[]}]. 모든 환경에서 조합을 찾은 안만 담는다."""
    try:
        return [
            _apply(files, plan) for plan in plans
            if plan['environments'] and all(row['status'] == RESOLVED for row in plan['environments'])]
    except RequirementsFileError:
        return []


def _refuse(code, message):
    raise AppAPIException(message, code=code, status_code=status.HTTP_409_CONFLICT)


@transaction.atomic
def apply_to_files(run, versions):
    """버전 {패키지: 버전}을 분석한 파일 모두에 적용해 새 버전으로 저장하고 FileSet을 돌려준다.

    어느 파일에도 없는 패키지는 새 줄로 더한다. 하나라도 적용할 수 없으면 아무것도 저장하지 않는다.
    """
    # 승인이나 다른 적용과 동시에 실행되어 한쪽 변경이 가려지지 않도록 프로젝트를 잠근다.
    project = Project.objects.select_for_update().get(pk=run.project_id)
    current = current_file_set(project)
    if run.status not in (AnalysisRun.Status.COMPLETED, AnalysisRun.Status.PARTIAL) or (
        current is None or set(current.ids) != set(run.file_ids)
    ):
        _refuse('FILES_CHANGED', '이 분석을 한 뒤에 의존성 파일이 변경되었습니다. 새 파일로 다시 분석하세요.')
    contents, missing = {file.pk: file.raw_content for file in current.files}, []
    for name, version in versions.items():
        found = False
        for file in current.files:
            changed = set_version(contents[file.pk], name, version)
            if changed is None:
                _refuse('CANNOT_APPLY', f'{file.display_name}에 {name}이 여러 줄이라 자동으로 변경할 수 없습니다. 직접 고쳐 주세요.')
            found |= any(line.normalized_name == name for line in parse_requirements(changed))
            contents[file.pk] = changed
        if not found:
            missing.append(f'{name}=={version}')
    for requirement in missing:
        contents[current.main.pk] = apply_requirement(contents[current.main.pk], requirement)

    changed = [file for file in current.files if contents[file.pk] != file.raw_content]
    if not changed:
        _refuse('NOTHING_TO_APPLY', '파일에 변경되는 내용이 없습니다.')
    for file in changed:
        if '--hash=' in file.raw_content:
            _refuse('CANNOT_APPLY', f'{file.display_name}에 해시(--hash)가 있어 자동으로 변경할 수 없습니다. 해시와 함께 직접 고쳐 주세요.')
        problem = find_content_problem(contents[file.pk])
        if problem:
            _refuse('CANNOT_APPLY', f'{file.display_name}: {problem[0]}')
    for file in reversed(changed):  # 파일의 순서를 유지한다
        update_dependency_file(file, contents[file.pk], DependencyFile.Source.VERSION)
    return current_file_set(project)


def plan_versions(run, strategy):
    """안의 {패키지: 버전}. 적용할 수 없는 안이면 409."""
    plan = next((plan for plan in run.plans if plan['strategy'] == strategy), None)
    if plan is None or not plan['environments'] or any(row['status'] != RESOLVED for row in plan['environments']):
        _refuse('CANNOT_APPLY', '모든 팀 환경에서 함께 설치되는 조합을 찾지 못한 방법입니다.')
    if any(change.get('environments') for change in plan['changes']):
        _refuse('CANNOT_APPLY', '운영체제마다 버전이 달라 자동으로 변경할 수 없습니다. 직접 고쳐 주세요.')
    return {change['package']: change['to'] for change in plan['changes']}
