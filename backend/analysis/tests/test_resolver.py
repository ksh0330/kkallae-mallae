import subprocess
import time
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase

from vulnerabilities.osv import Source

from .. import resolver
from ..requirements_parser import parse_requirements
from ..resolver import make_plans, solve, solve_all
from .helpers import World, advisory, needs_uv

ENVIRONMENTS = [('3.11.9', 'windows'), ('3.11.9', 'macos')]


class SolveCommandTests(SimpleTestCase):
    """uv를 실행하는 방법과 실제 uv 0.14의 메시지 해석."""

    def solve(self, code=0, stderr='', effect=None, **options):
        done = subprocess.CompletedProcess([], code, b'', stderr.encode())
        with (
            patch.object(resolver, 'uv_path', lambda: 'uv'),
            patch.object(subprocess, 'run', side_effect=effect, return_value=done) as self.run_mock,
        ):
            return solve(['demo==1.0'], '3.11.9', 'windows', **options)

    def test_security_options_are_always_used(self):
        with patch.dict('os.environ', {'GMS_API_KEY': 'secret', 'UV_INDEX_URL': 'https://x', 'PATH': 'p'}):
            self.solve()
        command, options = self.run_mock.call_args.args[0], self.run_mock.call_args.kwargs
        for option in ('--no-config', '--no-python-downloads'):
            self.assertIn(option, command)
        self.assertEqual(command[command.index('--only-binary') + 1], ':all:')
        self.assertEqual(command[command.index('--python-version') + 1], '3.11.9')
        self.assertFalse(options.get('shell'))
        self.assertLessEqual(options['timeout'], 20)
        self.assertFalse({'GMS_API_KEY', 'UV_INDEX_URL', 'PATH'} & set(options['env']))

    def test_failures_are_classified(self):
        head = 'error: No solution found when resolving dependencies\n  cause: Because '
        for stderr, code, expected in (
            (head + 'django==4.2 depends on asgiref>=3.6.0,<4 and you require', 1, ('conflict', 'conflict')),
            (head + 'zzz was not found in the package registry and you', 1, ('conflict', 'package_not_found')),
            (head + 'docopt==0.6.2 has no usable wheels and you', 1, ('unknown', 'no_wheel')),
            (head + 'pywin32==308 has no wheels with a matching platform tag (e.g., `x`)', 1, ('unknown', 'no_wheel')),
            ('error: Request failed after 3 retries in 15.9s', 2, ('unknown', 'lookup_failed')),
        ):
            with self.subTest(stderr):
                result = self.solve(code, stderr)
                self.assertEqual((result.status, result.error_code, result.pins), (*expected, {}))

    def test_timeout_and_missing_uv_are_unknown(self):
        result = self.solve(effect=subprocess.TimeoutExpired('uv', 20))
        self.assertEqual((result.status, result.error_code), ('unknown', 'timeout'))
        self.assertEqual(self.solve(deadline=time.monotonic() - 1).error_code, 'timeout')
        self.run_mock.assert_not_called()
        with patch.object(resolver, 'uv_path', lambda: None):
            self.assertEqual(solve(['a'], '3.11.9', 'windows').error_code, 'resolver_unavailable')


@needs_uv
class PlanTests(TestCase):
    def plans(self, world, text, **options):
        with world.running():
            keep, everything = make_plans(parse_requirements(text), ENVIRONMENTS, Source(), **options)
        self.assertEqual((keep['strategy'], everything['strategy']), ('keep_major', 'resolve_all'))
        return keep, everything

    def moves(self, plan):
        return [(c['package'], c['from'], c['to'], c['direct'], c['major']) for c in plan['changes']]

    def test_nothing_changes_without_known_vulnerabilities(self):
        for plan in self.plans(World({'web': {'1.0': [], '1.1': [], '2.0': []}}), 'web==1.0'):
            self.assertEqual((plan['status'], plan['changes'], plan['remaining']), ('resolved', [], []))
            self.assertEqual(plan['environments'], [
                {'python_version': '3.11.9', 'platform': 'windows', 'status': 'resolved'},
                {'python_version': '3.11.9', 'platform': 'macos', 'status': 'resolved'},
            ])

    def test_lowest_clean_version_is_chosen(self):
        world = World(
            {'web': {'1.0': [], '1.1': [], '1.2': [], '1.3': [], '2.0': []}},
            [advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1')),
             advisory('GHSA-2', 'web', ('introduced', '1.1'), ('fixed', '1.2'))])
        for plan in self.plans(world, 'web==1.0'):
            self.assertEqual(self.moves(plan), [('web', '1.0', '1.2', True, False)])
            self.assertEqual(plan['remaining'], [])

    def test_major_change_only_in_the_second_plan(self):
        world = World(
            {'web': {'1.0': [], '1.1': [], '2.0': []}},
            [advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '2.0'))])
        keep, everything = self.plans(world, 'web==1.0')
        self.assertEqual(self.moves(keep), [])
        self.assertEqual(keep['remaining'], [
            {'package': 'web', 'version': '1.0', 'judgement': 'affected', 'evidence_ids': ['GHSA-1']}])
        self.assertEqual(self.moves(everything), [('web', '1.0', '2.0', True, True)])
        self.assertEqual(everything['remaining'], [])

    def test_vulnerable_transitive_dependency_is_moved(self):
        world = World(
            {'web': {'1.0': ['core>=1']}, 'core': {'1.0': [], '1.5': [], '1.6': []}},
            [advisory('GHSA-1', 'core', ('introduced', '1.6'))])
        keep, _ = self.plans(world, 'web==1.0')
        # 가장 높은 1.6이 취약하고 상위 버전이 없으므로 낮은 버전으로 추정해 내리지 않는다.
        self.assertEqual(self.moves(keep), [])
        self.assertEqual(keep['remaining'][0]['package'], 'core')

        world = World(
            {'web': {'1.0': ['core<1.6'], '1.1': ['core']}, 'core': {'1.5': [], '1.6': []}},
            [advisory('GHSA-1', 'core', ('introduced', '0'), ('fixed', '1.6'))])
        keep, _ = self.plans(world, 'web==1.0')
        self.assertEqual(self.moves(keep), [
            ('web', '1.0', '1.1', True, False), ('core', '1.5', '1.6', False, False)])

    def test_fix_that_breaks_the_combination_is_not_forced(self):
        world = World(
            {'web': {'1.0': ['core<2']}, 'core': {'1.0': [], '2.0': []}, 'other': {'1.0': [], '1.1': []}},
            [advisory('GHSA-1', 'core', ('introduced', '0'), ('fixed', '2.0')),
             advisory('GHSA-2', 'other', ('introduced', '0'), ('fixed', '1.1'))])
        _, everything = self.plans(world, 'web==1.0\nother==1.0')
        self.assertEqual(everything['status'], 'resolved')
        self.assertEqual(self.moves(everything), [('other', '1.0', '1.1', True, False)])
        self.assertEqual([r['package'] for r in everything['remaining']], ['core'])

    def test_better_version_is_used_when_the_best_one_does_not_fit(self):
        # 실제 사례: djangorestframework 3.18은 Django 5.2 이상이 필요해 Django 4.2에는 3.17이 최선이다.
        world = World(
            {'base': {'4.0': [], '5.0': []}, 'rest': {'3.16': [], '3.17': [], '3.18': ['base>=5']}},
            [advisory('GHSA-1', 'rest', ('introduced', '0'), ('fixed', '3.17')),
             advisory('GHSA-2', 'rest', ('introduced', '0'), ('fixed', '3.18'))])
        keep, _ = self.plans(world, 'base==4.0\nrest==3.16')
        self.assertEqual(self.moves(keep), [('rest', '3.16', '3.17', True, False)])
        self.assertEqual(keep['remaining'][0]['evidence_ids'], ['GHSA-2'])

    def test_vulnerable_version_in_only_one_environment_is_improved(self):
        # 실제 사례: pillow 9.5.0은 macOS용 wheel이 없어 macOS에서만 새 버전이 설치되었다.
        advisories = [advisory('GHSA-1', 'core', ('introduced', '0'), ('fixed', '2.0'))]
        world = World({'core': {'1.0': [], '2.0': []}}, advisories)
        real = resolver.solve

        def without_old_core_on_macos(requirements, python_version, platform, constraints=(), *rest):
            extra = ['core>=2'] if platform == 'macos' else []
            return real(requirements, python_version, platform, [*constraints, *extra], *rest)

        with patch.object(resolver, 'solve', without_old_core_on_macos):
            keep, everything = self.plans(world, 'core==1.0')
        self.assertEqual([e['status'] for e in keep['environments']], ['resolved', 'conflict'])
        self.assertEqual(self.moves(everything), [('core', '1.0', '2.0', True, True)])
        self.assertNotIn('environments', everything['changes'][0])
        self.assertEqual((everything['status'], everything['remaining']), ('resolved', []))

    def test_versions_that_must_differ_are_listed_with_their_environments(self):
        world = World({
            'web': {'1.0': ['core==1.0'],
                    '1.1': ['core==1.1 ; sys_platform == "win32"', 'core==1.2 ; sys_platform != "win32"']},
            'core': {'1.0': [], '1.1': [], '1.2': []},
        }, [advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1'))])
        changes = self.plans(world, 'web==1.0')[0]['changes']
        self.assertEqual([(c['package'], c['from'], c['to'], c.get('environments')) for c in changes], [
            ('web', '1.0', '1.1', None),
            ('core', '1.0', '1.1', [{'python_version': '3.11.9', 'platform': 'windows'}]),
            ('core', '1.0', '1.2', [{'python_version': '3.11.9', 'platform': 'macos'}]),
        ])

    def test_versions_pinned_per_environment_keep_their_own_current_version(self):
        world = World({'core': {'1.0': [], '2.0': [], '2.1': []}},
                      [advisory('GHSA-1', 'core', ('introduced', '0'), ('fixed', '2.1'))])
        text = 'core==1.0 ; sys_platform == "win32"\ncore==2.0 ; sys_platform == "darwin"'
        _, everything = self.plans(world, text)
        self.assertEqual([(c['from'], c['to'], c['major'], c['environments'][0]['platform'])
                          for c in everything['changes']],
                         [('1.0', '2.1', True, 'windows'), ('2.0', '2.1', False, 'macos')])

    def test_versions_that_already_differed_are_not_changes(self):
        world = World({
            'web': {'1.0': ['core==1.1 ; sys_platform == "win32"', 'core==1.2 ; sys_platform != "win32"']},
            'core': {'1.1': [], '1.2': []},
        })
        for plan in self.plans(world, 'web==1.0'):
            self.assertEqual((plan['status'], plan['changes']), ('resolved', []))

    def test_conflict(self):
        world = World({'web': {'1.0': ['core<2']}, 'core': {'1.0': [], '2.0': []}})
        for plan in self.plans(world, 'web==1.0\ncore==2.0'):
            self.assertEqual((plan['status'], plan['changes']), ('conflict', []))
            self.assertEqual({e['status'] for e in plan['environments']}, {'conflict'})

    def test_conflicting_pins_can_be_repaired_by_moving_up(self):
        world = World({'web': {'1.0': ['core<2'], '1.1': ['core>=2']}, 'core': {'1.0': [], '2.0': []}})
        for plan in self.plans(world, 'web==1.0\ncore==2.0'):
            self.assertEqual(plan['status'], 'resolved')
            self.assertEqual(self.moves(plan), [('web', '1.0', '1.1', True, False)])

    def test_unconfirmed_results_are_unknown(self):
        catalog = {'web': {'1.0': []}}
        down = World(catalog)
        down.osv_down = True
        self.assertEqual(self.plans(down, 'web==1.0')[0]['status'], 'unknown')
        self.assertEqual(self.plans(World(catalog), 'web==1.0\n-r other.txt')[0]['status'], 'unknown')
        late = self.plans(World(catalog), 'web==1.0', deadline=time.monotonic() - 1)[0]
        self.assertEqual((late['status'], late['environments'][0]['status']), ('unknown', 'unknown'))

    def test_marker_and_extra_are_kept(self):
        world = World({'web': {'1.0': ['core ; extra == "full"']}, 'core': {'1.0': []}, 'unix': {'1.0': []}},
                      [advisory('GHSA-1', 'core', ('introduced', '0')), advisory('GHSA-2', 'unix', ('introduced', '0'))])
        text = 'web[full]==1.0\nunix==1.0 ; sys_platform == "linux"'
        self.assertEqual([r['package'] for r in self.plans(world, text)[0]['remaining']], ['core'])


@needs_uv
class EnvironmentTests(TestCase):
    def versions(self, catalog):
        with World(catalog).running():
            solutions = solve_all(['app'], ENVIRONMENTS)
        return [(solution.status, solution.pins['lib']) for solution in solutions]

    def test_environments_share_the_lower_version_when_only_a_later_one_needs_it(self):
        self.assertEqual(self.versions({
            'app': {'1.0': ['lib', 'lib<2; sys_platform == "darwin"']}, 'lib': {'1.0': [], '2.0': []},
        }), [('resolved', '1.0'), ('resolved', '1.0')])

    def test_versions_stay_different_when_they_cannot_be_shared(self):
        self.assertEqual(self.versions({
            'app': {'1.0': ['lib>=2; sys_platform == "win32"', 'lib<2; sys_platform == "darwin"']},
            'lib': {'1.0': [], '2.0': []},
        }), [('resolved', '2.0'), ('resolved', '1.0')])
