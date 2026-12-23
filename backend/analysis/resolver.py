"""팀 환경에서 함께 설치되는 버전 조합을 uv로 계산하고 두 가지 안을 만든다.

보안 규칙(docs/team-plan.md 6절): 패키지를 설치하거나 빌드하지 않고, 업로드 원문이 아니라 해석한
이름·extras·버전 조건·marker만 uv에 넘긴다. 결과는 설치 조건이 성립한다는 뜻이며 호환성이나
안전을 보장하지 않는다.
"""

import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from django.conf import settings
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.utils import canonicalize_name

from packages.external import ExternalAPIError, fetch_all
from packages.models import PackageVersion
from packages.pypi import fetch_project
from packages.versions import parse_version

from .requirements_parser import VALID, VERSION_NOT_PINNED

RESOLVED = 'resolved'
CONFLICT = 'conflict'
UNKNOWN = 'unknown'

KEEP_MAJOR = 'keep_major'
RESOLVE_ALL = 'resolve_all'

SOLVE_SECONDS = 20
MAX_ROUNDS = 5


@dataclass(frozen=True)
class Solution:
    status: str  # resolved / conflict / unknown
    error_code: str = ''
    pins: dict = field(default_factory=dict)  # {정규화 이름: 버전}
    mentioned: frozenset = field(default=frozenset(), compare=False)  # 조합이 없는 이유에 나온 이름


def uv_path():
    try:
        import uv
        return uv.find_uv_bin()
    except (ImportError, FileNotFoundError):
        return None


def cache_folder():
    return os.path.join(tempfile.gettempdir(), 'depverdict-uv-cache')


def _index_options():
    return ['--default-index', f'{settings.PYPI_BASE_URL}/simple']


def _environment(folder):
    """서버의 비밀값이나 uv 설정이 전달되지 않도록 필요한 변수만 넘긴다."""
    return {
        **{name: os.environ[name] for name in ('SYSTEMROOT',) if name in os.environ},
        'TEMP': folder, 'TMP': folder, 'TMPDIR': folder, 'HOME': folder,
        'UV_CACHE_DIR': cache_folder(), 'UV_HTTP_RETRIES': '1', 'UV_HTTP_TIMEOUT': '10',
    }


def _classify(returncode, stderr):
    text = ' '.join(stderr.split())
    if returncode != 1 or 'No solution found' not in text:
        return Solution(UNKNOWN, 'lookup_failed')
    if 'no usable wheels' in text or 'no wheels with a matching' in text:
        return Solution(UNKNOWN, 'no_wheel')
    if 'was not found in the package registry' in text:
        return Solution(CONFLICT, 'package_not_found')
    words = re.findall(r'[A-Za-z0-9](?:[\w.-]*[A-Za-z0-9])?', text)
    return Solution(CONFLICT, 'conflict', mentioned=frozenset(map(canonicalize_name, words)))


def solve(requirements, python_version, platform, constraints=(), preferences=None, deadline=None):
    """한 환경에서 requirements가 함께 설치되는 조합. preferences의 버전을 가능한 한 유지한다."""
    uv = uv_path()
    if uv is None:
        return Solution(UNKNOWN, 'resolver_unavailable')
    timeout = SOLVE_SECONDS if deadline is None else min(SOLVE_SECONDS, deadline - time.monotonic())
    if timeout <= 0:
        return Solution(UNKNOWN, 'timeout')
    with tempfile.TemporaryDirectory(prefix='depverdict-', ignore_cleanup_errors=True) as folder:
        files = {
            'requirements.in': requirements, 'constraints.txt': constraints,
            'pins.txt': [f'{name}=={version}' for name, version in sorted((preferences or {}).items())],
        }
        for name, lines in files.items():
            Path(folder, name).write_text(''.join(f'{line}\n' for line in lines), encoding='utf-8')
        command = [
            uv, 'pip', 'compile', 'requirements.in', '--constraints', 'constraints.txt',
            '--output-file', 'pins.txt', '--only-binary', ':all:', '--no-config', '--no-python-downloads',
            '--python', sys.executable, '--python-version', python_version, '--python-platform', platform,
            '--no-header', '--no-annotate', '--color', 'never', '--quiet', *_index_options(),
        ]
        try:
            done = subprocess.run(
                command, cwd=folder, env=_environment(folder), timeout=timeout,
                stdin=subprocess.DEVNULL, capture_output=True,
            )
        except subprocess.TimeoutExpired:
            return Solution(UNKNOWN, 'timeout')
        except OSError:
            return Solution(UNKNOWN, 'resolver_unavailable')
        if done.returncode:
            return _classify(done.returncode, done.stderr.decode('utf-8', 'replace'))
        pins = {}
        for line in Path(folder, 'pins.txt').read_text(encoding='utf-8').splitlines():
            name, found, version = line.partition('==')
            if found:
                pins[canonicalize_name(name.strip())] = version.strip()
        return Solution(RESOLVED, pins=pins)


def same_version(left, right):
    return left == right or (parse_version(left) is not None and parse_version(left) == parse_version(right))


def solve_all(requirements, environments, constraints=(), preferences=None, deadline=None):
    """환경 순서대로의 Solution 목록. 환경끼리 같은 버전을 쓰도록 앞 결과를 우선한다."""
    def run(extra=()):
        solutions, wanted = [], dict(preferences or {})
        for python_version, platform in environments:
            solution = solve(
                requirements, python_version, platform, [*constraints, *extra], wanted, deadline)
            solutions.append(solution)
            wanted.update(solution.pins)
        return solutions

    solutions = run()
    seen, limits = {}, {}
    for solution in solutions:
        for name, version in solution.pins.items():
            other = seen.setdefault(name, version)
            if not same_version(other, version):
                lowest = min(other, version, limits.get(name, version), key=parse_version)
                limits[name] = lowest
    if limits:
        # 뒤 환경에서만 낮은 버전이 필요했던 경우이다. 맞출 수 없으면 환경별 결과를 그대로 둔다.
        aligned = run([f'{name}<={version}' for name, version in limits.items()])
        if all(solution.status == RESOLVED for solution in aligned):
            return aligned
    return solutions


def overall(statuses):
    return CONFLICT if CONFLICT in statuses else UNKNOWN if UNKNOWN in statuses else RESOLVED


def requirement_text(line, specifier=None):
    """해석한 값만으로 다시 쓴 요구사항."""
    extras = f'[{",".join(line.extras)}]' if line.extras else ''
    marker = f' ; {line.environment_marker}' if line.environment_marker else ''
    return f'{line.normalized_name}{extras}{line.specifier if specifier is None else specifier}{marker}'


def usable_lines(lines):
    return [line for line in lines if line.input_status in (VALID, VERSION_NOT_PINNED)]


def _major(version):
    parsed = parse_version(version)
    return parsed.epoch, parsed.major


def _next_major(version):
    epoch, major = _major(version)
    return f'{epoch}!{major + 1}' if epoch else str(major + 1)


def _range(version, strategy):
    limit = f',<{_next_major(version)}' if strategy == KEEP_MAJOR else ''
    return f'>={parse_version(version).public}{limit}'


def _supports(release, pythons):
    try:
        allowed = SpecifierSet(release.requires_python)
    except InvalidSpecifier:
        return False
    return all(allowed.contains(python, prereleases=True) for python in pythons)


class _Planner:
    def __init__(self, lines, environments, source, deadline):
        self.lines = usable_lines(lines)
        self.incomplete_input = len(self.lines) != len(lines)
        self.environments, self.source, self.deadline = environments, source, deadline
        # 파일마다 다른 버전을 고정했으면 가장 높은 것을 기준으로 삼는다.
        self.pinned, self.other_pins = {}, {}
        for line in sorted(
            (l for l in self.lines if l.pinned_version), key=lambda l: parse_version(l.pinned_version), reverse=True,
        ):
            chosen = self.pinned.setdefault(line.normalized_name, line.pinned_version)
            if not same_version(chosen, line.pinned_version):
                self.other_pins.setdefault(line.normalized_name, line.pinned_version)
        self.direct = {l.normalized_name for l in self.lines}
        self.specifiers = {l.normalized_name: l.specifier for l in self.lines if not l.pinned_version}
        self.projects, self.scores = {}, {}
        self.current = solve_all(
            [requirement_text(line) for line in self.lines], environments, deadline=deadline)
        # 현재 조합이 성립하지 않아도 사용자가 고정한 버전은 '현재 버전'으로 쓴다.
        self.before = {}
        for solution in self.current:
            self.before = {**solution.pins, **self.before}
        self.before.update(self.pinned)

    def _solve(self, requirements, constraints, preferences):
        return solve_all(
            requirements, self.environments, list(constraints.values()), preferences, self.deadline)

    def _score(self, name, version):
        """(영향이 있는 권고 수, 판정할 수 없는 권고 수). 적을수록 낫다."""
        key = (name, version)
        if key not in self.scores:
            affected, unknown = self.source.advisories([name])[name].judge(version)
            self.scores[key] = len(affected), len(unknown)
        return self.scores[key]

    def _better(self, name, version, strategy):
        """(우선할 버전, 가장 나은 버전만 허용하는 제약, 지금보다 나은 버전을 허용하는 제약).

        우선할 버전은 알려진 취약점이 가장 적은 것 중 가장 낮은 상위 버전이다. 나아지지 않으면 None.
        """
        if name not in self.projects:
            self.projects.update(fetch_all(lambda key: fetch_project(key, self.deadline), [name]))
        project = self.projects[name]
        if project is None or isinstance(project, ExternalAPIError):
            return None
        allowed = SpecifierSet(','.join(filter(None, [_range(version, strategy), self.specifiers.get(name)])))
        pythons = {python for python, _ in self.environments}
        gone = (PackageVersion.YankedStatus.ALL, PackageVersion.YankedStatus.NO_FILES)
        options = []
        for release in project.releases.values():
            parsed = parse_version(release.version)
            if (
                parsed is not None and not parsed.is_prerelease and release.has_wheel
                and release.yanked_status not in gone and allowed.contains(parsed)
                and _supports(release, pythons)
            ):
                options.append((self._score(name, release.version), parsed, release.version))
        if not options:
            return None
        best, _, choice = min(options)
        current = self._score(name, version)[0]
        if best[0] >= current:
            return None

        def limit(most):
            excluded = [f'!={raw}' for score, _, raw in options if score[0] > most]
            return f'{name}{",".join([str(allowed), *excluded])}'

        return choice, limit(best[0]), limit(current - 1)

    def _improve(self, requirements, constraints, preferences, added):
        """added를 적용한 (조합, 제약, 우선 버전). 하나도 적용할 수 없으면 None.

        한꺼번에 적용할 수 없으면 하나씩 더한다. 가장 나은 버전이 맞지 않으면 지금보다 나은 버전을
        허용하고, 그래도 성립하지 않으면 그 패키지는 그대로 둔다.
        """
        def attempt(choices, base):
            _, limits, wanted = base
            limits = {**limits, **{name: limit for name, _, limit in choices}}
            wanted = {**wanted, **{name: choice for name, choice, _ in choices}}
            solutions = self._solve(requirements, limits, wanted)
            if all(solution.status == RESOLVED for solution in solutions):
                return solutions, limits, wanted
            return None

        start = (None, constraints, preferences)
        together = attempt([(name, choice, best) for name, (choice, best, _) in added.items()], start)
        if together:
            return together
        result = start
        for name, (choice, best, better) in added.items():
            for limit in dict.fromkeys([best, better]):
                applied = attempt([(name, choice, limit)], result)
                if applied:
                    result = applied
                    break
        return result if result is not start else None

    def plan(self, strategy):
        requirements = [
            requirement_text(line, _range(line.pinned_version, strategy) if line.pinned_version else None)
            for line in self.lines
        ]
        constraints, preferences, tried = {}, dict(self.before), set()
        if all(solution.status == RESOLVED for solution in self.current):
            solutions = self.current
        else:
            solutions = self._solve(requirements, constraints, preferences)
        for _ in range(MAX_ROUNDS):
            if any(solution.status != RESOLVED for solution in solutions):
                break
            found = {pin for solution in solutions for pin in solution.pins.items()}
            self.source.advisories(sorted({name for name, _ in found}))
            # 환경마다 버전이 다르면 알려진 취약점이 가장 많은 버전을 기준으로 더 나은 버전을 찾는다.
            worst = {}
            for name, version in sorted(found, key=lambda pin: (self._score(*pin), pin)):
                worst[name] = version
            added = {}
            for name, version in sorted(worst.items()):
                if name not in tried and self._score(name, version)[0]:
                    tried.add(name)
                    better = self._better(name, version, strategy)
                    if better:
                        added[name] = better
            improved = self._improve(requirements, constraints, preferences, added) if added else None
            if improved is None:
                break
            solutions, constraints, preferences = improved
        return self._describe(strategy, solutions)

    def _changes(self, solutions):
        """변경되는 버전 목록. 환경마다 결과가 다르면 버전별로 나누고 해당하는 환경을 적는다."""
        moves, installed = {}, {}
        for environment, now, solution in zip(self.environments, self.current, solutions):
            before = {**self.before, **now.pins}
            for name, version in solution.pins.items():
                if name not in before:
                    continue
                installed[name] = installed.get(name, 0) + 1
                old = before[name]
                # 기준으로 삼은 버전은 그대로여도 다르게 적은 줄은 바뀐다.
                if name in self.other_pins and now.status == CONFLICT and same_version(old, version):
                    old = self.other_pins[name]
                if not same_version(old, version):
                    moves.setdefault((name, old, version), []).append(environment)
        changes = []
        for (name, old, new), environments in sorted(
            moves.items(), key=lambda move: (move[0][0] not in self.direct, move[0][0]),
        ):
            change = {
                'package': name, 'from': old, 'to': new, 'direct': name in self.direct,
                'major': _major(old) != _major(new),
            }
            if len(environments) != installed[name]:
                change['environments'] = [
                    {'python_version': python_version, 'platform': platform}
                    for python_version, platform in environments
                ]
            changes.append(change)
        return changes

    def _describe(self, strategy, solutions):
        statuses = [solution.status for solution in solutions]
        status, remaining = overall(statuses), []
        found = sorted({pin for solution in solutions for pin in solution.pins.items()})
        advisories = self.source.advisories(sorted({name for name, _ in found}))
        for name, version in found:
            for judgement, ids in zip(('affected', 'unknown'), advisories[name].judge(version)):
                if ids:
                    remaining.append({
                        'package': name, 'version': version, 'judgement': judgement, 'evidence_ids': ids})
        if status == RESOLVED and (
            self.incomplete_input or not all(item.complete for item in advisories.values())
        ):
            status = UNKNOWN
        return {
            'strategy': strategy, 'status': status, 'changes': self._changes(solutions), 'remaining': remaining,
            'environments': [
                {'python_version': python_version, 'platform': platform, 'status': solution.status}
                for (python_version, platform), solution in zip(self.environments, solutions)
            ],
        }


def make_plans(lines, environments, source, deadline=None, incomplete_input=False):
    """[keep_major 안, resolve_all 안]. 형식은 docs/team-plan.md 5절.

    environments: [(Python 버전, 플랫폼)]. 새로 들어오거나 빠지는 간접 의존성은 changes에 넣지 않는다.
    incomplete_input: lines에 넣지 못한 패키지가 있으면 True. 조합을 모두 확인했다고 하지 않는다.
    """
    return plans_and_current(lines, environments, source, deadline, incomplete_input)[0]


def plans_and_current(lines, environments, source, deadline=None, incomplete_input=False):
    """(make_plans의 결과, 적힌 그대로 계산한 환경별 Solution)"""
    planner = _Planner(lines, environments, source, deadline)
    planner.incomplete_input |= incomplete_input
    return [planner.plan(KEEP_MAJOR), planner.plan(RESOLVE_ALL)], planner.current
