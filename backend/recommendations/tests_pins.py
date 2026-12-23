import json
from datetime import timedelta
from unittest import mock

import requests
from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from analysis import resolver
from analysis.tests.helpers import World, advisory, make_project, needs_uv
from explanations.models import AIExplanation
from explanations.prompt import InvalidExplanation
from explanations.tests import KEY, ON, POST, reply
from projects.models import DependencyFile
from projects.tests import make_user

from packages.versions import parse_version

from .pin_advice import parse_advice
from .pins import explain_newer


def picks(*items):
    return {'recommendations': [
        {'package': name, 'version': version, 'reason': reason} for name, version, reason in items]}


class ParseAdviceTests(SimpleTestCase):
    evidence = {'python_version': '3.11.9', 'packages': [
        {'package': 'web', 'candidates': [{'version': '2.1'}, {'version': '1.4'}]},
        {'package': 'db', 'candidates': [{'version': '7.0'}]},
    ]}

    def parse(self, *items):
        return parse_advice(json.dumps(picks(*items)), self.evidence)['picks']

    def test_keeps_a_candidate_with_a_grounded_reason(self):
        self.assertIn('web', self.parse(('web', '1.4', '후보 두 개 중 하나입니다.')))
        self.assertEqual(self.parse(('web', '1.4', '2.1보다 먼저 나온 버전입니다.')), {
            'web': {'version': '1.4', 'reason': '2.1보다 먼저 나온 버전입니다.'}})

    def test_drops_only_the_unusable_items(self):
        for bad in [
            ('web', '9.9', '새 버전입니다.'), ('web', '7.0', '다른 패키지의 후보입니다.'), ('other', '1.4', '이유'),
            ('web', '1.4', '7.0과 잘 맞습니다.'), ('web', '1.4', '안전합니다.'), ('web', '1.4', 'CVE-2024-1111을 고쳤습니다.'),
            ('web', '1.4', '장기 지원(LTS) 버전입니다.'), ('web', '1.4', '후보 세 개 중 가장 높습니다.'), ('web', '1.4', '후보 3개 중 하나입니다.'), ('web', '1.4', ''), ('web', 1.4, '이유'), ('web', '1.4', '가' * 301), (['web'], '1.4', '이유'),
        ]:
            with self.subTest(bad=bad):
                self.assertEqual(list(self.parse(bad, ('db', '7.0', '하나뿐인 후보입니다.'))), ['db'])

    def test_rejects_an_answer_without_usable_items(self):
        for answer in ('글', '{}', '{"recommendations": 1}', json.dumps(picks(('web', '9.9', '이유')))):
            with self.subTest(answer=answer), self.assertRaises(InvalidExplanation):
                parse_advice(answer, self.evidence)


@needs_uv
@override_settings(**{**ON, 'AI_EXPLANATION_ENABLED': False})
class PinRecommendationTests(APITestCase):
    def setUp(self):
        self.project = make_project()
        self.url = f'/api/projects/{self.project.pk}/recommendations/pins/'
        self.client.force_authenticate(self.project.owner)

    def ask(self, world, content, answer=None, **body):
        """(응답 본문, GMS mock). answer를 주면 AI를 켠다."""
        DependencyFile.objects.create(project=self.project, raw_content=content)
        values = {'side_effect': answer} if isinstance(answer, Exception) else {'return_value': reply(answer or {})}
        with (
            world.running(), override_settings(AI_EXPLANATION_ENABLED=answer is not None),
            mock.patch(POST, **values) as sent,
        ):
            response = self.client.post(self.url, body, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertNotIn(KEY, response.content.decode())
        return response.json(), sent

    def versions(self, body):
        return {item['package']: item['version'] for item in body['recommendations']}

    def test_rule_result_without_ai(self):
        world = World({'web': {'1.0': [], '2.0': []}, 'db': {'1.0': []}})
        body, sent = self.ask(world, '# 팀 파일\nweb[x]>=1.0  # 화면\ndb==1.0\n')
        sent.assert_not_called()
        self.assertEqual(set(body), {
            'dependency_file', 'recommendations', 'combination', 'ai', 'requirements_txt', 'checked_at', 'files'})
        item, = body['recommendations']
        self.assertEqual(set(item), {
            'line_number', 'package', 'specifier', 'status', 'version', 'source', 'reason', 'candidates',
            'environment_versions', 'source_file'})
        self.assertEqual(
            (item['line_number'], item['package'], item['specifier'], item['status'], item['version'], item['source']),
            (2, 'web', '>=1.0', 'recommended', '2.0', 'rule'))
        self.assertTrue(item['reason'])
        self.assertEqual([c['version'] for c in item['candidates']], ['2.0', '1.0'])
        self.assertEqual(item['candidates'][0], {
            'version': '2.0', 'released_at': '2020-01-01T00:00:00Z', 'is_new': False,
            'security_status': 'no_known_vulnerabilities', 'evidence_ids': []})
        self.assertEqual(body['requirements_txt'], '# 팀 파일\nweb[x]==2.0  # 화면\ndb==1.0\n')
        self.assertEqual((body['combination']['status'], body['combination']['remaining']), ('resolved', []))
        self.assertEqual((body['ai']['used'], body['ai']['code']), (False, 'AI_DISABLED'))

    def test_vulnerable_version_is_avoided(self):
        world = World(
            {'web': {'1.0': [], '1.1': [], '2.0': []}}, [advisory('GHSA-1', 'web', ('introduced', '2.0'))])
        body, _ = self.ask(world, 'web')
        self.assertEqual(self.versions(body), {'web': '1.1'})
        self.assertNotIn('2.0', [c['version'] for c in body['recommendations'][0]['candidates']])

    def test_vulnerable_version_is_shown_when_nothing_better_fits(self):
        world = World({'web': {'1.0': []}}, [advisory('GHSA-1', 'web', ('introduced', '0'))])
        body, _ = self.ask(world, 'web')
        item, = body['recommendations']
        self.assertEqual((item['version'], item['candidates'][0]['security_status']), ('1.0', 'affected'))
        self.assertEqual(item['candidates'][0]['evidence_ids'], ['GHSA-1'])
        self.assertEqual(body['combination']['remaining'], [
            {'package': 'web', 'version': '1.0', 'judgement': 'affected', 'evidence_ids': ['GHSA-1']}])

    def test_versions_fit_each_other_and_the_pinned_lines(self):
        world = World({
            'web': {'1.0': ['core<2'], '2.0': ['core>=2']}, 'core': {'1.0': [], '2.0': []},
            'api': {'1.0': ['web<2'], '2.0': ['web>=2']},
        })
        body, _ = self.ask(world, 'web\napi\ncore==1.0\n')
        self.assertEqual(self.versions(body), {'web': '1.0', 'api': '1.0'})
        self.assertEqual(body['combination']['status'], 'resolved')

    def test_one_unfixable_package_does_not_block_the_others(self):
        world = World(
            {'web': {'1.0': [], '2.0': []}, 'old': {'1.0': [], '2.0': []}, 'lock': {'1.0': ['old>=2']}},
            [advisory('GHSA-1', 'web', ('introduced', '2.0')), advisory('GHSA-2', 'old', ('introduced', '2.0'))])
        body, _ = self.ask(world, 'web\nold\nlock==1.0\n')
        self.assertEqual(self.versions(body), {'web': '1.0', 'old': '2.0'})

    def test_recent_release_is_avoided(self):
        world = World({'web': {'1.0': [], '2.0': []}})
        recent, original = (timezone.now() - timedelta(days=1)).isoformat(), World.__call__

        def handler(self, method, url, body):
            result = original(self, method, url, body)
            if '/pypi/' in url:
                data = result.json()
                data['releases']['2.0'] = [{**data['releases']['2.0'][0], 'upload_time_iso_8601': recent}]
                result._content = json.dumps(data).encode()
            return result

        with mock.patch.object(World, '__call__', handler):
            body, _ = self.ask(world, 'web')
        self.assertEqual(self.versions(body), {'web': '1.0'})

    def test_conflict_leaves_the_file_unchanged(self):
        world = World({'web': {'1.0': ['core<2']}, 'core': {'1.0': [], '2.0': []}})
        body, sent = self.ask(world, 'web\ncore==2.0\n', answer={})
        sent.assert_not_called()
        item, = body['recommendations']
        self.assertEqual((item['status'], item['version'], item['candidates']), ('conflict', '', []))
        self.assertEqual(body['requirements_txt'], 'web\ncore==2.0\n')
        self.assertEqual((body['combination']['status'], body['ai']['code']), ('conflict', 'NO_CANDIDATES'))

    def test_different_versions_per_environment_are_not_merged(self):
        world = World({
            'web': {'1.0': ['win ; sys_platform == "win32"'], '2.0': ['mac ; sys_platform == "darwin"']},
            'win': {'1.0': []}, 'mac': {'1.0': []}, 'db': {'1.0': []},
        }, without_wheel=())
        real = resolver.solve

        def solve(requirements, python_version, platform, constraints=(), preferences=None, deadline=None):
            # 환경마다 설치 파일이 달라 windows에서는 1.0만, macos에서는 2.0만 설치되는 상황
            only = 'web==1.0' if platform == 'windows' else 'web==2.0'
            return real(requirements, python_version, platform, [*constraints, only], preferences, deadline)

        with mock.patch.object(resolver, 'solve', solve):
            body, _ = self.ask(world, 'web\ndb\n')
        web, db = body['recommendations']
        self.assertEqual((web['status'], web['version'], web['candidates']), ('differs_by_environment', '', []))
        self.assertEqual(web['environment_versions'], [
            {'python_version': '3.11.9', 'platform': 'windows', 'version': '1.0'},
            {'python_version': '3.11.9', 'platform': 'macos', 'version': '2.0'}])
        self.assertEqual((db['status'], db['version']), ('recommended', '1.0'))
        self.assertEqual(body['requirements_txt'], 'web\ndb==1.0\n')

    def test_marker_is_kept_and_unused_lines_are_left(self):
        world = World({'web': {'1.0': []}, 'db': {'1.0': []}})
        body, _ = self.ask(world, 'web ; sys_platform == "win32"\ndb ; sys_platform == "linux"\n')
        self.assertEqual([item['status'] for item in body['recommendations']], ['recommended', 'not_installed'])
        self.assertEqual(body['requirements_txt'], 'web==1.0 ; sys_platform == "win32"\ndb ; sys_platform == "linux"\n')

    def test_repeated_package_and_unreadable_lines(self):
        world = World({'web': {'1.0': [], '2.0': []}, 'db': {'1.0': []}})
        content = 'web>=1\nweb<3\ndb\n-r other.txt\n'
        body, _ = self.ask(world, content)
        self.assertEqual([item['status'] for item in body['recommendations']], ['skipped', 'skipped', 'recommended'])
        self.assertEqual(body['requirements_txt'], content.replace('db', 'db==1.0'))
        self.assertEqual(body['combination']['status'], 'unknown')

    def test_lookup_failure_is_not_shown_as_no_known_vulnerability(self):
        world = World({'web': {'1.0': []}})
        world.osv_down = world.pypi_down = True
        body, _ = self.ask(world, 'web')
        item, = body['recommendations']
        self.assertEqual((item['version'], item['candidates'][0]['security_status']), ('1.0', 'unknown'))
        self.assertEqual((item['candidates'][0]['released_at'], body['combination']['status']), (None, 'unknown'))

    def test_nothing_to_pin(self):
        body, sent = self.ask(World({'web': {'1.0': []}}), 'web==1.0', answer={})
        sent.assert_not_called()
        self.assertEqual((body['recommendations'], body['requirements_txt']), ([], 'web==1.0'))

    # AI

    WORLD = {'web': {'1.0': [], '2.0': []}, 'db': {'1.0': [], '2.0': []}}

    def test_ai_choice_and_reason_are_used(self):
        body, sent = self.ask(World(self.WORLD), 'web\ndb', picks(
            ('web', '1.0', '2.0보다 먼저 나온 버전입니다.'), ('db', '2.0', '가장 새 버전입니다.')))
        web, db = body['recommendations']
        self.assertEqual((web['version'], web['source'], web['reason']), ('1.0', 'ai', '2.0보다 먼저 나온 버전입니다.'))
        self.assertEqual((db['version'], db['source']), ('2.0', 'ai'))
        self.assertEqual(body['requirements_txt'], 'web==1.0\ndb==2.0')
        self.assertEqual((body['ai'], sent.call_count), ({'used': True, 'code': '', 'message': ''}, 1))
        # 파일의 다른 내용은 보내지 않는다.
        evidence = json.loads(sent.call_args.kwargs['json']['messages'][1]['content'])
        self.assertEqual(set(evidence), {'python_version', 'platforms', 'packages'})
        self.assertEqual(AIExplanation.objects.get().user, self.project.owner)

    def test_version_outside_the_candidates_falls_back_to_the_rule(self):
        body, _ = self.ask(World(self.WORLD), 'web\ndb', picks(
            ('web', '9.9', '새 버전입니다.'), ('db', '1.0', '먼저 나온 버전입니다.')))
        web, db = body['recommendations']
        self.assertEqual((web['version'], web['source']), ('2.0', 'rule'))
        self.assertEqual((db['version'], db['source']), ('1.0', 'ai'))
        body.pop('checked_at')  # 시각의 숫자가 우연히 9.9를 포함할 수 있다
        self.assertNotIn('9.9', json.dumps(body))

    def test_ai_failure_keeps_the_rule_result(self):
        for answer, code in [
            (requests.Timeout(), 'AI_TIMEOUT'), (requests.ConnectionError(), 'AI_UNAVAILABLE'),
            ('글', 'AI_INVALID_RESPONSE'),
        ]:
            with self.subTest(code=code):
                body, _ = self.ask(World(self.WORLD), 'web', answer)
                self.assertEqual((self.versions(body), body['recommendations'][0]['source']), ({'web': '2.0'}, 'rule'))
                self.assertEqual((body['ai']['used'], body['ai']['code']), (False, code))
                self.assertEqual(body['requirements_txt'], 'web==2.0')

    def test_daily_limit_is_shared_and_keeps_the_rule_result(self):
        with override_settings(AI_EXPLANATION_USER_DAILY_LIMIT=0):
            body, sent = self.ask(World(self.WORLD), 'web', picks(('web', '1.0', '이유')))
        sent.assert_not_called()
        self.assertEqual((self.versions(body), body['ai']['code']), ({'web': '2.0'}, 'AI_LIMIT_EXCEEDED'))

    def test_ai_choices_that_conflict_together_are_discarded(self):
        # 하나씩 바꾸면 맞지만 둘 다 낮추면 맞지 않는다.
        world = World({
            'web': {'1.0': ['core<2'], '2.0': []}, 'db': {'1.0': ['core>=2'], '2.0': []}, 'core': {'1.0': [], '2.0': []}})
        body, _ = self.ask(world, 'web\ndb', picks(('web', '1.0', '이유입니다.'), ('db', '1.0', '이유입니다.')))
        self.assertEqual(self.versions(body), {'web': '2.0', 'db': '2.0'})
        self.assertEqual({item['source'] for item in body['recommendations']}, {'rule'})
        self.assertEqual((body['ai']['used'], body['ai']['code']), (False, 'AI_CONFLICT'))
        self.assertEqual(body['combination']['status'], 'resolved')

    def test_candidate_that_brings_a_vulnerable_dependency_is_left_out(self):
        world = World(
            {'web': {'1.0': ['core<2'], '2.0': ['core>=2']}, 'core': {'1.0': [], '2.0': []}},
            [advisory('GHSA-1', 'core', ('introduced', '0'), ('fixed', '2.0'))])
        body, _ = self.ask(world, 'web')
        self.assertEqual([c['version'] for c in body['recommendations'][0]['candidates']], ['2.0'])

    def test_version_that_brings_a_vulnerable_dependency_is_avoided(self):
        world = World(
            {'web': {'1.0': ['core<2'], '2.0': ['core>=2']}, 'core': {'1.0': ['deep'], '2.0': ['deep']}, 'deep': {'1.0': []}},
            [advisory('GHSA-1', 'core', ('introduced', '2.0'))])
        body, _ = self.ask(world, 'web')
        self.assertEqual((self.versions(body), body['combination']['remaining']), ({'web': '1.0'}, []))
        # 딸려 오는 패키지의 의존성까지 모두 확인한 목록
        self.assertEqual(body['combination']['packages'], [
            {'package': name, 'version': '1.0', 'direct': name == 'web', 'security_status': 'no_known_vulnerabilities'}
            for name in ('web', 'core', 'deep')])

    def test_dependency_problem_that_no_choice_avoids_is_reported_as_installed(self):
        # core 1.0에는 기록이 없지만 파일에 core가 없어, 실제로 설치하면 2.0을 받는다.
        world = World(
            {'web': {'1.0': ['core'], '2.0': ['core']}, 'core': {'1.0': [], '2.0': []}},
            [advisory('GHSA-1', 'core', ('introduced', '2.0'))])
        body, _ = self.ask(world, 'web')
        self.assertEqual(self.versions(body), {'web': '2.0'})
        self.assertEqual(body['combination']['remaining'], [
            {'package': 'core', 'version': '2.0', 'judgement': 'affected', 'evidence_ids': ['GHSA-1']}])

    def test_one_avoidable_dependency_is_fixed_when_another_is_not(self):
        world = World(
            {'web': {'1.0': ['core<2'], '2.0': ['core>=2']}, 'core': {'1.0': [], '2.0': []},
             'lock': {'1.0': ['old>=2']}, 'old': {'1.0': [], '2.0': []}},
            [advisory('GHSA-1', 'core', ('introduced', '2.0')), advisory('GHSA-2', 'old', ('introduced', '2.0'))])
        body, _ = self.ask(world, 'web\nlock==1.0\n')
        self.assertEqual(self.versions(body), {'web': '1.0'})
        self.assertEqual([item['package'] for item in body['combination']['remaining']], ['old'])

    def test_ai_can_be_turned_off_per_request(self):
        body, sent = self.ask(World(self.WORLD), 'web', picks(('web', '1.0', '이유')), use_ai=False)
        sent.assert_not_called()
        self.assertEqual((self.versions(body), body['ai']['code']), ({'web': '2.0'}, 'NOT_REQUESTED'))

    # 오류와 권한

    def test_errors_and_permission(self):
        def code(expected, body=None):
            response = self.client.post(self.url, body or {}, format='json')
            self.assertEqual(response.status_code, expected)
            return response

        code(400)  # 파일이 없음
        DependencyFile.objects.create(project=self.project, raw_content='a\n' * 101)
        self.assertIn('dependency_file', code(400).json()['error']['details'])
        other = make_project('other')
        file = DependencyFile.objects.create(project=other, raw_content='a')
        code(400, {'dependency_file': file.pk})
        self.client.force_authenticate(make_user('stranger'))
        code(404)
        self.client.force_authenticate(None)
        code(401)


class ExplainNewerTests(SimpleTestCase):
    """더 높은 버전을 후보에 넣지 않았을 때의 이유 문장"""

    def options(self, *rows):
        return [(parse_version(version), version, is_new) for version, is_new in rows]

    def test_replaces_a_highest_claim_and_names_the_new_release(self):
        reason, by_ai = explain_newer(
            '후보 중 가장 높은 버전입니다.', True, '1.68.0',
            self.options(('1.68.0', False), ('1.69.0', True)), '규칙의 이유입니다.')
        self.assertFalse(by_ai)
        self.assertEqual(reason, '1.69.0 버전은 배포한 지 7일이 지나지 않아 고르지 않았습니다. 규칙의 이유입니다.')

    def test_keeps_the_reason_when_nothing_higher_exists(self):
        self.assertEqual(
            explain_newer('후보 중 가장 높은 버전입니다.', True, '1.69.0', self.options(('1.68.0', False)), '규칙'),
            ('후보 중 가장 높은 버전입니다.', True))
