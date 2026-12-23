"""대체 패키지 후보에 최신 버전의 취약점 상태와 프로젝트에서의 설치 조건을 붙인다."""

import time
from concurrent.futures import ThreadPoolExecutor

from analysis.resolver import RESOLVED, UNKNOWN, overall, requirement_text, solve_all
from analysis.services import existing_lines, project_environments
from packages.models import Package
from projects.files import current_file_set
from vulnerabilities.catalog import NONE_KNOWN, catalog_links, version_status
from vulnerabilities.judgement import AFFECTED

from .similarity import find_similar

CANDIDATES = 5
SOLVE_SECONDS = 20


def _solve(project, name, candidates):
    """후보마다 기존 패키지를 후보로 바꾼 조합을 계산한다. {후보: (버전, 환경별 결과)}"""
    environments = project_environments(project)
    lines, skipped = existing_lines(current_file_set(project), name)
    deadline = time.monotonic() + SOLVE_SECONDS

    def run(candidate):
        others = [requirement_text(line) for line in lines if line.normalized_name != candidate]
        solutions = solve_all([*others, candidate], environments, deadline=deadline)
        version = next((s.pins[candidate] for s in solutions if candidate in s.pins), '')
        # 읽지 못한 줄이 있으면 전체 조합을 확인한 것이 아니다.
        statuses = [UNKNOWN if skipped and s.status == RESOLVED else s.status for s in solutions]
        return version, [
            {'python_version': python_version, 'platform': platform, 'status': status}
            for (python_version, platform), status in zip(environments, statuses)
        ]

    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(candidates, pool.map(run, candidates)))


def alternatives(package, project=None):
    """추천 순서의 후보 목록. 최신 버전에 알려진 취약점이 있는 패키지는 제외한다."""
    matches = find_similar(package.normalized_name)
    packages = {p.normalized_name: p for p in Package.objects.filter(
        normalized_name__in=[match.name for match in matches])}
    links = catalog_links(packages.values())

    def status_of(name, version):
        return version_status(packages[name], version, links[packages[name].pk])[0]

    matches = [m for m in matches if status_of(m.name, packages[m.name].latest_version) != AFFECTED][:CANDIDATES]
    solved = _solve(project, package.normalized_name, [m.name for m in matches]) if project and matches else {}

    results = []
    for match in matches:
        candidate = packages[match.name]
        version, environments = solved.get(match.name, ('', []))
        version = version or candidate.latest_version
        results.append({
            'package': match.name, 'score': match.score, 'summary': candidate.summary,
            'version': version, 'latest_released_at': candidate.latest_released_at,
            'shared': list(match.shared[:5]), 'security_status': status_of(match.name, version),
            'environments': environments,
        })
    order = {'resolved': 0, 'unknown': 1, 'conflict': 2}
    return sorted(results, key=lambda item: (  # 같은 조건에서는 점수 순서를 유지한다
        order[overall([env['status'] for env in item['environments']])], item['security_status'] != NONE_KNOWN))
