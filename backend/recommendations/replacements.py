"""문제가 있는 추가 요청 대신 쓸 다른 버전이나 대체 패키지를 하나 추천한다.

버전 후보는 PyPI의 실제 버전에서 알려진 취약점이 없고 지금 파일과 함께 설치되는 것만 만든다. AI는 순서와 이유를 정하고,
고른 것은 추가 요청과 같은 판정(evaluate)을 다시 받는다. 통과한 첫 번째만 추천하며 아무것도 저장하지 않는다.
"""

import time
from concurrent.futures import ThreadPoolExecutor

from django.utils import timezone
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from analysis.requirements_parser import parse_requirements
from analysis.resolver import RESOLVED, requirement_text, solve_all
from analysis.services import existing_lines, project_environments
from config.exceptions import AppAPIException
from packages.external import ExternalAPIError, fetch_all
from packages.models import Package
from packages.popularity import similar_popular_name
from packages.pypi import fetch_project
from packages.versions import parse_version
from projects.files import current_file_set
from projects.models import PackageRequest
from projects.package_requests import evaluate
from vulnerabilities.osv import Source

from .pins import installable_releases, is_new_release
from .replacement_advice import MAX_CHOICES, build_evidence, choose
from .similarity import suggest

FIND_SECONDS = 30
CHECK_SECONDS = 60  # 이만큼 지나면 다음 후보를 새로 검사하지 않는다
VERSIONS = 3
VERSION, PACKAGE = 'version', 'package'

VERSION_REASON = '같은 패키지에서 알려진 취약점을 찾지 못했고 지금 파일과 함께 설치되는 버전입니다.'
PACKAGE_REASON = '용도가 비슷하고 지금 파일과 함께 설치되는 패키지입니다.'
TYPO_REASON = '요청한 이름과 철자가 비슷한 인기 패키지입니다. 찾던 패키지가 맞는지 확인하세요.'
NONE_MESSAGE = '검사를 통과한 다른 버전이나 대체 패키지를 찾지 못했습니다.'
UNKNOWN_MESSAGE = '확인하지 못한 후보가 있어 추천하지 않았습니다. 잠시 후 다시 시도하세요.'


def can_recommend(package_request):
    """통과한 요청은 팀원이 거절했을 때만 다른 것을 찾는다."""
    return (
        package_request.verdict != PackageRequest.Verdict.PASS
        or package_request.status == PackageRequest.Status.REJECTED)


class _Finder:
    """지금 파일에 넣을 수 있는 버전을 찾는다."""

    def __init__(self, project, files):
        self.files, self.environments = files, project_environments(project)
        self.deadline = time.monotonic() + FIND_SECONDS
        self.source = Source(self.deadline)
        self.projects, self.is_incomplete = {}, False

    def load(self, names):
        names = [name for name in names if name not in self.projects]
        for name, found in fetch_all(lambda name: fetch_project(name, self.deadline), names).items():
            self.is_incomplete |= isinstance(found, ExternalAPIError)
            self.projects[name] = None if isinstance(found, ExternalAPIError) else found
        self.is_incomplete |= not all(item.complete for item in self.source.advisories(names).values())

    def releases(self, name):
        """알려진 취약점이나 판정하지 못한 기록이 없고 갓 배포되지 않은 정식 버전. {버전: Release}, 낮은 버전부터"""
        advisories = self.source.advisories([name])[name]
        if self.projects[name] is None or not advisories.complete:
            return {}
        clean = [
            (parsed, release) for parsed, release in installable_releases(self.projects[name], self.environments)
            if not is_new_release(release.released_at) and not any(advisories.judge(release.version))
        ]
        return {release.version: release for _, release in sorted(clean, key=lambda pair: pair[0])}

    def solve(self, name, requirement, limits=()):
        """requirement를 지금 파일에 넣은 조합에서 모든 팀 환경이 함께 쓰는 버전. 없으면 빈 문자열."""
        others, _ = existing_lines(self.files, name)
        solutions = solve_all(
            [*map(requirement_text, others), requirement], self.environments, limits, deadline=self.deadline)
        versions = {solution.pins.get(name, '') for solution in solutions}
        return versions.pop() if len(versions) == 1 and all(s.status == RESOLVED for s in solutions) else ''

    def best(self, name, releases, text=None):
        """releases 중 지금 파일과 함께 설치되는 가장 높은 버전."""
        if not releases:
            return ''
        limit = name + ','.join(f'!={raw}' for raw in self.projects[name].releases if parse_version(raw) and raw not in releases)
        version = self.solve(name, text or name, [limit] if limit != name else [])
        return next((raw for raw in releases if parse_version(raw) == parse_version(version)), '')


def _version_candidates(finder, line, version):
    """같은 패키지의 다른 버전. 앞 숫자가 같은 것, 함께 설치되는 가장 높은 것, 바로 위의 것 순서이다."""
    name, base = line.normalized_name, parse_version(version)
    releases = {raw: release for raw, release in finder.releases(name).items() if parse_version(raw) != base}

    def is_same_major(raw):
        parsed = parse_version(raw)
        return bool(base) and (parsed.epoch, parsed.major) == (base.epoch, base.major)

    same = [raw for raw in releases if is_same_major(raw)]
    above = [raw for raw in releases if base and parse_version(raw) > base]
    best = finder.best(name, releases, requirement_text(line, ''))
    wanted = list(dict.fromkeys([*same[-1:], *([best] if best else []), *above[:1]]))
    with ThreadPoolExecutor(max_workers=3) as pool:
        solved = list(pool.map(
            lambda raw: raw == best or finder.solve(name, requirement_text(line, f'=={raw}')), wanted))
    return [{
        'type': VERSION, 'package': name, 'version': raw, 'requirement': requirement_text(line, f'=={raw}'),
        'released_on': releases[raw].released_at.date().isoformat() if releases[raw].released_at else None,
        'same_major': is_same_major(raw), 'reason': VERSION_REASON,
    } for raw, fits in zip(wanted, solved) if fits][:VERSIONS]


def _package_candidates(finder, names, reason=PACKAGE_REASON):
    finder.load(names)
    results = []
    for name in names:
        releases = finder.releases(name)
        version = finder.best(name, releases)
        if version:
            released_at = releases[version].released_at
            results.append({
                'type': PACKAGE, 'package': name, 'version': version, 'requirement': f'{name}=={version}',
                'released_on': released_at.date().isoformat() if released_at else None,
                'summary': finder.projects[name].summary[:200], 'reason': reason,
            })
    return results


def _find_candidates(finder, package_request, line, version, current):
    name = line.normalized_name
    codes = {reason.get('code') for reason in package_request.verdict_detail.get('reasons') or []}
    typo = similar_popular_name(name)
    finder.load([name])
    # 악성으로 알려졌거나 이름이 의심스러운 패키지는 다른 버전도 추천하지 않는다.
    versions = [] if typo or 'MALICIOUS' in codes else _version_candidates(finder, line, version)
    others = [item['package'] for item in suggest(name, finder.projects[name])]
    return [
        *(_package_candidates(finder, [typo], TYPO_REASON) if typo and typo not in current else []),
        *versions, *_package_candidates(finder, [other for other in others if other not in current | {typo}]),
    ]


def _choices(user, finder, evidence, candidates):
    """(검사할 후보를 추천 순서로, AI 사용 결과)"""
    ai = {'used': False, 'code': '', 'message': ''}
    try:
        picks = choose(user, evidence)
    except AppAPIException as exc:
        return candidates[:MAX_CHOICES], {**ai, 'code': exc.error_code, 'message': exc.error_message}
    known = {(item['package'], item['version']): item for item in candidates}
    # AI가 더한 패키지는 수집해 둔 실제 패키지일 때만 쓰고, 버전은 여기서 찾는다.
    added = [pick['package'] for pick in picks if not pick['version']]
    added = [name for name in added if Package.objects.filter(normalized_name=name).exists()]
    finder.deadline = finder.source.deadline = time.monotonic() + FIND_SECONDS
    known.update({(item['package'], ''): item for item in _package_candidates(finder, added)})
    chosen = [
        {**item, 'source': 'ai', 'reason': pick['reason'] or item['reason']}
        for pick in picks if (item := known.get((pick['package'], pick['version'])))
    ]
    if not chosen and candidates:
        return candidates[:MAX_CHOICES], {
            **ai, 'code': 'AI_INVALID_RESPONSE', 'message': 'AI가 고른 것을 쓸 수 없어 규칙으로 고른 후보를 검사했습니다.'}
    return chosen, {**ai, 'used': True}


def recommend_replacement(user, package_request):
    """추천 응답(dict). 판정을 통과한 것이 없으면 recommendation이 None이다."""
    project, detail = package_request.project, package_request.verdict_detail
    files, line = current_file_set(project), parse_requirements(package_request.requirement)[0]
    name = canonicalize_name(Requirement(package_request.requirement).name)
    current = {item.normalized_name for item in existing_lines(files, name)[0]}
    version = line.pinned_version or detail.get('resolved_version') or ''
    finder = _Finder(project, files)
    candidates = _find_candidates(finder, package_request, line, version, current)
    chosen, ai = _choices(
        user, finder, build_evidence(package_request, project, name, version, candidates, current), candidates)

    recommendation, checked, started = None, [], time.monotonic()
    for item in chosen:
        if time.monotonic() - started > CHECK_SECONDS:
            finder.is_incomplete = True
            break
        result = evaluate(project, item['requirement'])
        shown = {key: item[key] for key in ('type', 'package', 'version', 'requirement')}
        checked.append({**shown, 'verdict': result['verdict'], 'reasons': result['reasons']})
        finder.is_incomplete |= result['verdict'] == PackageRequest.Verdict.UNKNOWN
        if result['verdict'] == PackageRequest.Verdict.PASS:
            recommendation = {
                **shown, 'reason': item['reason'], 'source': item.get('source', 'rule'),
                'verdict': result['verdict'], 'verdict_detail': result,
            }
            break
    return {
        'package_request': package_request.pk, 'recommendation': recommendation,
        'message': '' if recommendation else UNKNOWN_MESSAGE if finder.is_incomplete else NONE_MESSAGE,
        'checked': checked, 'ai': ai, 'checked_at': timezone.now(),
    }
