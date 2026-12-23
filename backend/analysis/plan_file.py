"""두 가지 안을 적용한 requirements.txt 내용. 저장하지 않고 조회할 때 만든다."""

from projects.requirements_text import apply_requirement

from .requirements_parser import RequirementsFileError, parse_requirements
from .resolver import RESOLVED, requirement_text


def _apply(content, plan):
    skipped = set()
    for change in plan['changes']:
        if not change['direct']:
            continue  # 딸려 오는 패키지는 파일에 더하지 않는다
        lines = [line for line in parse_requirements(content) if line.normalized_name == change['package']]
        if len(lines) != 1 or change.get('environments'):
            skipped.add(change['package'])  # 환경마다 버전이 달라 한 줄로 고칠 수 없다
            continue
        [line] = lines
        text = requirement_text(line, f'=={change["to"]}').removeprefix(line.normalized_name)
        content = apply_requirement(content, f'{line.package_name}{text}')
    return {'strategy': plan['strategy'], 'requirements_txt': content, 'skipped': sorted(skipped)}


def plan_files(content, plans):
    """[{strategy, requirements_txt, skipped[]}]. 모든 환경에서 조합을 찾은 안만 담는다."""
    try:
        return [
            _apply(content, plan) for plan in plans
            if plan['environments'] and all(row['status'] == RESOLVED for row in plan['environments'])]
    except RequirementsFileError:
        return []
