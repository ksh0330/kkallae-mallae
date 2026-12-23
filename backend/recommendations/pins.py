"""버전을 `==`로 고정하지 않은 줄마다 지정할 버전을 추천한다.

후보와 기본 추천은 조합 계산(uv)과 취약점 조회로 정하고, AI는 후보 중 하나를 고르고 이유를 쓴다.
AI를 쓸 수 없거나 답이 후보를 벗어나면 규칙으로 고른 결과를 그대로 쓴다. 파일을 바꾸거나 저장하지 않는다.
설치 조건이 성립한다는 뜻이며 호환성이나 안전을 보장하지 않는다.
"""

import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.utils import timezone
from packaging.specifiers import SpecifierSet

from analysis.lookup import NO_KNOWN
from analysis.requirements_parser import VERSION_NOT_PINNED
from analysis.resolver import RESOLVED, UNKNOWN, _supports, overall, requirement_text, solve_all, usable_lines
from analysis.services import NEW_RELEASE_DAYS, project_environments
from config.exceptions import AppAPIException
from packages.external import ExternalAPIError, fetch_all
from packages.models import PackageVersion
from packages.pypi import fetch_project
from packages.versions import parse_version
from projects.files import as_file_set
from projects.requirements_text import apply_requirement
from vulnerabilities.grouping import count_vulnerabilities
from vulnerabilities.judgement import AFFECTED
from vulnerabilities.osv import Source

from .pin_advice import advise, build_evidence

PIN_SECONDS = 30
LOOKUP_SECONDS = 20  # 조회가 느려도 후보의 조합을 계산할 시간을 남긴다
RECHECK_SECONDS = 10
CANDIDATES = 3
MAX_ROUNDS = 3

RECOMMENDED = 'recommended'
DIFFERS = 'differs_by_environment'
NOT_INSTALLED = 'not_installed'
SKIPPED = 'skipped'

REASONS = {
    NO_KNOWN: '함께 설치되는 패키지까지 맞는 조합으로 고른 버전입니다. 이 버전에서 알려진 취약점을 찾지 못했습니다.',
    AFFECTED: '함께 설치되는 패키지까지 맞는 버전이지만 알려진 취약점이 있습니다. 취약점이 더 적은 버전은 찾지 못했습니다.',
    UNKNOWN: '함께 설치되는 패키지까지 맞는 버전입니다. 취약점은 모두 확인하지 못했습니다.',
    DIFFERS: '팀 환경마다 설치되는 버전이 달라 한 버전으로 지정하지 않았습니다.',
    NOT_INSTALLED: '줄에 적힌 환경 조건 때문에 팀 환경에서는 설치되지 않습니다.',
    SKIPPED: '같은 패키지가 여러 줄에 있거나 특별한 조건이 있어 바꾸지 않았습니다. 직접 확인하세요.',
    'conflict': '파일의 패키지들이 함께 설치되는 조합이 없어 지정할 버전을 고르지 못했습니다.',
    'unresolved': '버전 조합을 계산하지 못해 지정할 버전을 고르지 못했습니다.',
}


@dataclass(frozen=True)
class _Option:
    version: str
    parsed: object
    released_at: datetime | None
    # (취약점 수, 같으면 그 OSV 기록 수, 판정할 수 없는 기록 수, 배포 직후인지). 작을수록 낫다
    tier: tuple


# 더 높은 버전이 있는데 그렇지 않다고 읽히는 말
_CLAIMS_HIGHEST = re.compile(r'가장\s*(?:높|최신|새)|최신\s*버전')


def explain_newer(reason, by_ai, version, options, fallback):
    """고른 버전보다 높은 버전을 후보에 넣지 않았으면 이유가 화면의 다른 버전과 어긋나지 않게 한다.

    (이유, AI가 쓴 이유인지)를 돌려준다. options는 [(해석한 버전, 버전, 배포 직후인지)]이다.
    """
    chosen = parse_version(version)
    newer = sorted((parsed, raw, is_new) for parsed, raw, is_new in options if parsed > chosen)
    if not newer:
        return reason, by_ai
    if by_ai and _CLAIMS_HIGHEST.search(reason):
        reason, by_ai = fallback, False
    skipped = [raw for _, raw, is_new in newer if is_new]
    if skipped:
        reason = f'{skipped[-1]} 버전은 배포한 지 {NEW_RELEASE_DAYS}일이 지나지 않아 고르지 않았습니다. {reason}'
    return reason, by_ai


def is_new_release(released_at):
    return bool(released_at and released_at > timezone.now() - timedelta(days=NEW_RELEASE_DAYS))


def installable_releases(found, environments):
    """설치 파일이 있고 팀의 Python에서 쓸 수 있는 정식 버전. [(해석한 버전, Release)]"""
    gone = (PackageVersion.YankedStatus.ALL, PackageVersion.YankedStatus.NO_FILES)
    pythons = {python for python, _ in environments}
    return [
        (parsed, release) for release in found.releases.values()
        if (parsed := parse_version(release.version)) is not None and not parsed.is_prerelease and release.has_wheel
        and release.yanked_status not in gone and _supports(release, pythons)
    ]


def _resolved(solutions):
    return all(solution.status == RESOLVED for solution in solutions)


class _Pinner:
    """줄 번호를 기준으로 지정할 버전을 정한다. pins는 {줄 번호: 버전}이다."""

    def __init__(self, project, lines):
        self.environments = project_environments(project)
        self.deadline = time.monotonic() + PIN_SECONDS
        self.source = Source(self.deadline)
        self.lines = usable_lines(lines)
        self.incomplete_input = len(self.lines) != len(lines)
        counts = Counter(line.normalized_name for line in self.lines)
        self.open_lines = [line for line in self.lines if line.input_status == VERSION_NOT_PINNED]
        self.targets = [
            line for line in self.open_lines
            if counts[line.normalized_name] == 1 and '===' not in line.specifier and '--hash=' not in line.raw_line
        ]
        self.pins, self.options, self.candidates, self.limits = {}, {}, {}, []
        self.solutions = self._solve({}) if self.targets else []
        if self.targets and _resolved(self.solutions):
            self._load_options()
            self._avoid_known_problems()
            self._avoid_dependency_problems()
            self._pin()
            self._find_candidates()

    def _solve(self, pins, limits=()):
        """딸려 오는 패키지까지 모두 푼 조합. 실제 설치와 같도록 앞 결과의 버전을 우선하지 않는다."""
        return solve_all([
            requirement_text(line, f'=={pins[line.line_number]}' if line.line_number in pins else None)
            for line in self.lines
        ], self.environments, limits, deadline=self.deadline)

    def _versions(self, name):
        """환경 순서대로 설치되는 서로 다른 버전. 환경 조건 때문에 설치하지 않는 환경은 뺀다."""
        return list(dict.fromkeys(s.pins[name] for s in self.solutions if name in s.pins))

    def _tier(self, name, version, released_at=None):
        affected, unclear = self.source.advisories([name])[name].judge(version)
        return count_vulnerabilities(affected), len(affected), len(unclear), is_new_release(released_at)

    def _load_options(self):
        """PyPI에서 줄의 조건에 맞고 설치 파일이 있는 정식 버전."""
        names = [line.normalized_name for line in self.targets]
        self.source.deadline = min(self.deadline, time.monotonic() + LOOKUP_SECONDS)
        projects = fetch_all(lambda name: fetch_project(name, self.deadline), names)
        self.source.advisories(names)
        self.source.deadline = self.deadline
        for line in self.targets:
            name, allowed = line.normalized_name, SpecifierSet(line.specifier)
            found = projects[name]
            releases = [] if found is None or isinstance(found, ExternalAPIError) else (
                installable_releases(found, self.environments))
            self.options[name] = [
                _Option(r.version, parsed, r.released_at, self._tier(name, r.version, r.released_at))
                for parsed, r in releases if allowed.contains(parsed)
            ]

    def _option(self, name, version):
        """PyPI 조회에 실패했으면 조합 계산이 고른 버전만으로 만든다."""
        parsed = parse_version(version)
        return next(
            (option for option in self.options[name] if option.parsed == parsed),
            _Option(version, parsed, None, self._tier(name, version)))

    def _avoid_known_problems(self):
        """지금 설치되는 버전보다 나은 버전이 있으면 그 버전만 허용해 다시 계산한다.

        한꺼번에 맞지 않으면 하나씩 더하고, 가장 나은 버전이 맞지 않으면 지금보다 나은 버전까지 허용한다.
        """
        wanted = {}
        for line in self.targets:
            name, versions = line.normalized_name, self._versions(line.normalized_name)
            if not versions or not self.options[name]:
                continue
            current = max(self._option(name, version).tier for version in versions)
            best = min(option.tier for option in self.options[name])
            if best < current:
                def limit(accept, name=name):
                    return name + ','.join(f'!={o.version}' for o in self.options[name] if not accept(o.tier))
                wanted[name] = [limit(lambda tier: tier <= best), limit(lambda tier: tier < current)]
        if not wanted:
            return
        together = self._solve({}, [best for best, _ in wanted.values()])
        if _resolved(together):
            self.solutions, self.limits = together, [best for best, _ in wanted.values()]
            return
        for levels in wanted.values():
            for level in dict.fromkeys(levels):
                solutions = self._solve({}, [*self.limits, level])
                if _resolved(solutions):
                    self.solutions = solutions
                    self.limits.append(level)
                    break

    def _avoid_dependency_problems(self):
        """딸려 오는 패키지에 알려진 취약점이 있으면, 그 버전을 부르지 않는 직접 패키지의 버전을 찾는다.

        파일에는 직접 적은 패키지만 고정하므로, 제약 없이 다시 풀어도 취약점이 줄 때만 받아들인다.
        """
        direct, tried = {line.normalized_name for line in self.lines}, set()
        for _ in range(MAX_ROUNDS):
            pins = {pin for solution in self.solutions for pin in solution.pins.items() if pin[0] not in direct | tried}
            advisories = self.source.advisories(sorted({name for name, _ in pins}))
            names = sorted({name for name, version in pins if advisories[name].judge(version)[0]})
            if not names:
                return
            tried.update(names)
            projects, limits = fetch_all(lambda name: fetch_project(name, self.deadline), names), []
            for name in names:
                if projects[name] is None or isinstance(projects[name], ExternalAPIError):
                    continue
                releases = [raw for raw in projects[name].releases if parse_version(raw)]
                affected = [raw for raw in releases if advisories[name].judge(raw)[0]]
                if len(affected) < len(releases):
                    limits.append(name + ','.join(f'!={raw}' for raw in affected))
            if len(limits) > 1 and self._limit_dependencies(limits):
                continue
            for limit in limits:
                self._limit_dependencies([limit])

    def _limit_dependencies(self, limits):
        limits = [*self.limits, *limits]
        limited = self._solve({}, limits)
        if not _resolved(limited):
            return False
        pins = {}
        for line in self.targets:
            versions = {s.pins[line.normalized_name] for s in limited if line.normalized_name in s.pins}
            if len(versions) == 1:
                pins[line.line_number] = versions.pop()
        solutions = self._solve(pins)
        if not _resolved(solutions) or self.affected_count(solutions) >= self.affected_count(self.solutions):
            return False
        self.solutions, self.limits = solutions, limits
        return True

    def _pin(self):
        """환경마다 버전이 다르면 모든 환경에 맞는 하나를 찾고, 없으면 고정하지 않는다."""
        names = {line.line_number: line.normalized_name for line in self.targets}
        for number, name in names.items():
            versions = self._versions(name)
            if len(versions) == 1:
                self.pins[number] = versions[0]
        for number, name in names.items():
            if number in self.pins:
                continue
            for version in sorted(self._versions(name), key=parse_version):
                pins = {**self.pins, number: version}
                solutions = self._solve(pins)
                if _resolved(solutions):
                    self.pins, self.solutions = pins, solutions
                    break

    def affected_count(self, solutions):
        """(취약점 수, 같으면 비교할 OSV 기록 수)"""
        pins = {pin for solution in solutions for pin in solution.pins.items()}
        advisories = self.source.advisories(sorted({name for name, _ in pins}))
        found = [advisories[name].judge(version)[0] for name, version in pins]
        return sum(map(count_vulnerabilities, found)), sum(map(len, found))

    def is_acceptable(self, solutions):
        """조합이 성립하고, 간접 의존성까지 포함해 알려진 취약점이 규칙으로 고른 조합보다 많지 않은지."""
        return _resolved(solutions) and self.affected_count(solutions) <= self.affected_count(self.solutions)

    def _find_candidates(self):
        """추천 버전과 그보다 낮은 버전 몇 개. 나머지 줄을 고정한 채 바꿔도 조합이 맞는 것만 남긴다.

        비슷한 버전만 모이지 않도록 바로 아래 메이저와 마이너 버전대에서 가장 높은 것을 고른다.
        """
        trials = []
        for line in self.targets:
            number, name = line.line_number, line.normalized_name
            if number not in self.pins:
                continue
            pick = self._option(name, self.pins[number])
            self.candidates[number] = [pick]
            majors, minors = {}, {}
            for option in sorted(self.options[name], key=lambda item: item.parsed):
                if option.parsed < pick.parsed and option.tier <= pick.tier:
                    major, minor = (option.parsed.epoch, option.parsed.major), option.parsed.minor
                    if major != (pick.parsed.epoch, pick.parsed.major):
                        majors[major] = option
                    elif minor != pick.parsed.minor:
                        minors[minor] = option
            older, near = list(majors.values())[::-1], list(minors.values())[::-1]
            trials.extend((number, option) for option in [*older[:1], *near, *older[1:]][:CANDIDATES - 1])
        with ThreadPoolExecutor(max_workers=4) as pool:
            solved = list(pool.map(
                lambda trial: self._solve({**self.pins, trial[0]: trial[1].version}), trials))
        for (number, option), solutions in zip(trials, solved):
            if self.is_acceptable(solutions):
                self.candidates[number].append(option)
        for options in self.candidates.values():
            options.sort(key=lambda option: option.parsed, reverse=True)

    def apply(self, changes):
        """AI가 바꾼 버전을 함께 적용한다. 맞지 않으면 규칙으로 고른 조합을 유지하고 False."""
        if not changes:
            return True
        self.deadline = self.source.deadline = time.monotonic() + RECHECK_SECONDS
        pins = {**self.pins, **changes}
        solutions = self._solve(pins)
        if not self.is_acceptable(solutions):
            return False
        self.pins, self.solutions = pins, solutions
        return True

    def _security(self, name, version):
        """(security_status, 영향이 있는 osv_id 목록)"""
        advisories = self.source.advisories([name])[name]
        affected, unclear = advisories.judge(version)
        status = AFFECTED if affected else UNKNOWN if unclear or not advisories.complete else NO_KNOWN
        return status, sorted(affected)

    def describe_candidate(self, name, option):
        status, ids = self._security(name, option.version)
        return {
            'version': option.version, 'released_at': option.released_at, 'is_new': option.tier[-1],
            'security_status': status, 'evidence_ids': ids,
        }

    def environment_versions(self, name):
        """환경 조건 때문에 설치하지 않는 환경의 version은 빈 문자열이다."""
        return [
            {'python_version': python, 'platform': platform, 'version': solution.pins.get(name, '')}
            for (python, platform), solution in zip(self.environments, self.solutions)
        ]

    def describe_line(self, line):
        number, name = line.line_number, line.normalized_name
        version, candidates = self.pins.get(number, ''), []
        if line not in self.targets:
            status = SKIPPED
        elif version:
            status = RECOMMENDED
            candidates = [self.describe_candidate(name, option) for option in self.candidates[number]]
        elif not _resolved(self.solutions):
            status = overall([solution.status for solution in self.solutions])
        else:
            status = DIFFERS if self._versions(name) else NOT_INSTALLED
        reason = candidates[0]['security_status'] if candidates else 'unresolved' if status == UNKNOWN else status
        text = REASONS[reason]
        if status == RECOMMENDED:
            text, _ = self.explain(name, version, text, False, reason)
        return {
            'line_number': number, 'package': name, 'specifier': line.specifier, 'status': status,
            'version': version, 'source': 'rule' if version else '', 'reason': text,
            'candidates': candidates,
            'environment_versions': self.environment_versions(name) if status in (RECOMMENDED, DIFFERS) else [],
        }

    def explain(self, name, version, reason, by_ai, security_status):
        options = [(option.parsed, option.version, option.tier[-1]) for option in self.options.get(name, [])]
        return explain_newer(reason, by_ai, version, options, REASONS[security_status])

    def describe_combination(self):
        """추천을 모두 적용한 조합. packages는 딸려 오는 패키지까지 전부이고, remaining의 형식은 두 가지 안(plans)과 같다."""
        direct = {line.normalized_name for line in self.lines}
        found = sorted({pin for solution in self.solutions for pin in solution.pins.items()})
        advisories = self.source.advisories(sorted({name for name, _ in found}))
        statuses = [solution.status for solution in self.solutions]
        status = overall(statuses) if statuses else UNKNOWN
        if self.incomplete_input or not all(item.complete for item in advisories.values()):
            status = UNKNOWN if status == RESOLVED else status
        return {
            'status': status,
            'environments': [
                {'python_version': python, 'platform': platform, 'status': solution.status}
                for (python, platform), solution in zip(self.environments, self.solutions)
            ],
            'packages': [
                {
                    'package': name, 'version': version, 'direct': name in direct,
                    'security_status': self._security(name, version)[0],
                } for name, version in sorted(found, key=lambda pin: (pin[0] not in direct, pin))
            ],
            'remaining': [
                {'package': name, 'version': version, 'judgement': judgement, 'evidence_ids': ids}
                for name, version in found
                for judgement, ids in zip((AFFECTED, UNKNOWN), advisories[name].judge(version)) if ids
            ],
        }


def _ask_ai(user, project, pinner, items):
    """AI의 선택을 items와 pinner에 반영하고 AI 사용 결과를 돌려준다."""
    try:
        picks = advise(user, build_evidence(project, items))
    except AppAPIException as exc:
        return {'used': False, 'code': exc.error_code, 'message': exc.error_message}
    chosen = {item['line_number']: picks[item['package']] for item in items if item['package'] in picks}
    changes = {number: pick['version'] for number, pick in chosen.items() if pick['version'] != pinner.pins[number]}
    applied = pinner.apply(changes)
    if not applied:
        chosen = {number: pick for number, pick in chosen.items() if number not in changes}
    for item in items:
        pick = chosen.get(item['line_number'])
        if pick:
            reason, by_ai = pinner.explain(
                item['package'], pick['version'], pick['reason'], True,
                next(c['security_status'] for c in item['candidates'] if c['version'] == pick['version']))
            item.update(
                version=pick['version'], reason=reason, source='ai' if by_ai else 'rule',
                environment_versions=pinner.environment_versions(item['package']))
    result = {'used': bool(chosen), 'code': '', 'message': ''}
    if not applied:
        result.update(code='AI_CONFLICT', message='AI가 고른 버전들이 함께 맞지 않아 규칙으로 고른 버전을 보여줍니다.')
    elif len(chosen) < len(items):
        result.update(code='AI_PARTIAL', message='AI 답변을 쓸 수 없는 패키지는 규칙으로 고른 버전을 보여줍니다.')
    return result


def recommend_pins(user, project, dependency_file, use_ai=True):
    """추천 응답(dict). dependency_file은 파일 하나나 묶음(FileSet)이다. 해석할 수 없으면 RequirementsFileError를 낸다."""
    files = as_file_set(dependency_file)
    pinner = _Pinner(project, files.parse())
    pinner.incomplete_input |= files.has_unread_packages
    results = [pinner.describe_line(line) for line in pinner.open_lines]
    for item in results:
        file, number = files.source_of(item['line_number'])
        item['source_file'] = {'dependency_file': file.pk, 'name': file.display_name, 'line_number': number}
    items = [item for item in results if item['status'] == RECOMMENDED]
    if not items:
        ai = {'used': False, 'code': 'NO_CANDIDATES', 'message': '추천할 후보가 없어 AI를 쓰지 않았습니다.'}
    elif not use_ai:
        ai = {'used': False, 'code': 'NOT_REQUESTED', 'message': ''}
    else:
        ai = _ask_ai(user, project, pinner, items)

    contents = {file.pk: file.raw_content for file in files.files}
    for line in pinner.targets:
        version = pinner.pins.get(line.line_number)
        if version:
            pk = files.source_of(line.line_number)[0].pk
            # 이름은 사용자가 적은 표기를 유지한다. 주석과 다른 줄은 그대로 둔다.
            name = requirement_text(line, f'=={version}').removeprefix(line.normalized_name)
            contents[pk] = apply_requirement(contents[pk], f'{line.package_name}{name}')
    return {
        'dependency_file': files.pk, 'recommendations': results,
        'combination': pinner.describe_combination(), 'ai': ai, 'requirements_txt': contents[files.pk],
        'files': [
            {'dependency_file': file.pk, 'name': file.display_name, 'requirements_txt': contents[file.pk]}
            for file in files.files],
        'checked_at': timezone.now(),
    }
