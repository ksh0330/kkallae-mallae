"""비교 수치 측정: 패키지마다 따로 올리는 방식과 두 가지 안을 같은 파일에서 비교한다. 서비스에서는 쓰지 않는다.

'따로 올리기'는 취약점이 있는 패키지마다 알려진 취약점이 없는 가장 낮은 상위 버전으로 바꾸고, 바꾼 버전끼리
함께 설치되는지는 보지 않는 방식이다. 특정 도구를 실행한 결과가 아니다.
"""

import random

from packages.models import Package, PackageVersion
from packages.pypi import fetch_project
from packages.versions import parse_version
from vulnerabilities.grouping import group_ids

from .requirements_parser import parse_requirements
from .resolver import CONFLICT, RESOLVED, _supports, make_plans, requirement_text, solve_all

METHODS = ('separate', 'keep_major', 'resolve_all')
GONE = (PackageVersion.YankedStatus.ALL, PackageVersion.YankedStatus.NO_FILES)


def old_version(package, before, python_version):
    """before 날짜까지 나온 정식 버전 중 가장 높은 것. 없으면 None."""
    releases = [
        release for release in package.versions.filter(released_at__date__lte=before, is_prerelease=False)
        if release.yanked_status not in GONE and parse_version(release.version)
        and _supports(release, [python_version])
    ]
    return max(releases, key=lambda r: parse_version(r.version)).version if releases else None


def sample_files(seed, size, before, python_version, top):
    """다운로드 상위 top개에서 size개씩 뽑아 before 당시 버전으로 고정한 파일을 끝없이 만든다."""
    picker = random.Random(seed)
    packages = list(Package.objects.filter(download_rank__lte=top).order_by('download_rank'))
    pinned = {}
    for package in packages:
        version = old_version(package, before, python_version)
        if version:
            pinned[package.normalized_name] = version
    while True:
        yield [f'{name}=={pinned[name]}' for name in sorted(picker.sample(sorted(pinned), size))]


def _solve(requirements, environments, deadline):
    """함께 설치되면 pin 집합, 조합이 없으면 None. 계산하지 못했으면 오류."""
    solutions = solve_all(requirements, environments, deadline=deadline)
    if any(solution.status == CONFLICT for solution in solutions):
        return None
    if any(solution.status != RESOLVED for solution in solutions):
        raise RuntimeError(f'조합 계산 실패: {[solution.error_code for solution in solutions]}')
    return {pin for solution in solutions for pin in solution.pins.items()}


def _known(pins, source):
    """{(이름, 버전): 영향이 있는 osv_id 목록}. 조회가 불완전하면 0건으로 세지 않고 오류로 둔다."""
    advisories = source.advisories(sorted({name for name, _ in pins}))
    if not all(item.complete for item in advisories.values()):
        raise RuntimeError('OSV 조회 실패')
    return {pin: advisories[pin[0]].judge(pin[1])[0] for pin in pins}


def _count(pins, source):
    """별칭을 하나로 묶은 취약점 수. 패키지가 다르면 따로 센다."""
    total = 0
    for name in {name for name, _ in pins}:
        records = source.advisories([name])[name].records
        groups = group_ids(records, [
            (osv_id, alias) for osv_id, record in records.items() if record for alias in record.aliases])
        ids = {i for pin, found in _known([p for p in pins if p[0] == name], source).items() for i in found}
        total += len({groups[osv_id] for osv_id in ids})
    return total


def _clean_version(name, version, environments, source, deadline):
    """알려진 취약점이 없는 가장 낮은 상위 버전. 없으면 None."""
    project, advisories = fetch_project(name, deadline), source.advisories([name])[name]
    pythons = {python for python, _ in environments}
    for release in sorted(
        (r for r in project.releases.values() if parse_version(r.version)), key=lambda r: parse_version(r.version),
    ) if project else []:
        parsed = parse_version(release.version)
        if (
            parsed > parse_version(version) and not parsed.is_prerelease and release.has_wheel
            and release.yanked_status not in GONE and _supports(release, pythons)
            and not advisories.judge(release.version)[0]
        ):
            return release.version
    return None


def _result(before, after, direct, source):
    if after is None:
        return {'installable': False, 'vulnerabilities': None, 'major': None}
    # 코드를 고칠 부담을 보려는 값이라 파일에 직접 적은 패키지만 센다.
    old = {name: parse_version(version).major for name, version in before if name in direct}
    return {
        'installable': True, 'vulnerabilities': _count(after, source),
        'major': len({n for n, v in after if n in old and parse_version(v).major != old[n]}),
    }


def measure(lines, environments, source, deadline=None):
    """파일 하나의 결과. 처음부터 함께 설치되지 않는 파일이면 None."""
    parsed = parse_requirements('\n'.join(lines))
    before = _solve([requirement_text(line) for line in parsed], environments, deadline)
    if before is None:
        return None

    fixes = {}
    for (name, version), found in sorted(_known(before, source).items()):
        clean = _clean_version(name, version, environments, source, deadline) if found else None
        if clean:
            fixes[name] = clean
    direct = {line.normalized_name for line in parsed}
    requirements = [
        requirement_text(line, f'=={fixes[line.normalized_name]}' if line.normalized_name in fixes else None)
        for line in parsed
    ] + [f'{name}=={version}' for name, version in fixes.items() if name not in direct]
    result = {
        'files': lines, 'before': {'installable': True, 'vulnerabilities': _count(before, source)},
        'separate': _result(before, _solve(requirements, environments, deadline), direct, source),
    }
    for plan in make_plans(parsed, environments, source, deadline):
        if plan['status'] != RESOLVED:
            raise RuntimeError(f'{plan["strategy"]} 안 계산 실패: {plan["status"]}')
        # 안의 변경 내용을 실제로 적용한 조합을 다시 계산해, 방식마다 같은 기준으로 센다.
        # 환경마다 버전이 다르면 첫 환경의 버전을 쓴다.
        changes = {change['package']: change['to'] for change in reversed(plan['changes'])}
        applied = [
            requirement_text(line, f'=={changes[line.normalized_name]}' if line.normalized_name in changes else None)
            for line in parsed
        ] + [f'{name}=={version}' for name, version in changes.items() if name not in direct]
        result[plan['strategy']] = _result(before, _solve(applied, environments, deadline), direct, source)
    return result


def summarize(cases):
    """함께 설치되지 않는 변경은 적용할 수 없으므로 취약점이 원래대로 남는다고 센다."""
    result = {'before': {
        'files': len(cases), 'vulnerabilities': sum(case['before']['vulnerabilities'] for case in cases)}}
    for method in METHODS:
        installed = [case[method] for case in cases if case[method]['installable']]
        kept = sum(case['before']['vulnerabilities'] for case in cases if not case[method]['installable'])
        result[method] = {
            'installable': len(installed), 'vulnerabilities': kept + sum(r['vulnerabilities'] for r in installed),
            'major': sum(r['major'] for r in installed),
        }
    return result
