import json
from unittest import mock

from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from analysis.tests.helpers import World, advisory, make_project, needs_uv
from explanations.models import AIExplanation
from explanations.prompt import InvalidExplanation
from explanations.tests import KEY, ON, POST, reply
from packages.models import Package
from projects.models import DependencyFile, PackageRequest
from projects.package_requests import create_request
from projects.tests import make_user

from .replacement_advice import parse_choices


def choices(*items):
    return {'choices': [{'package': name, 'version': version, 'reason': reason} for name, version, reason in items]}


class ParseChoicesTests(SimpleTestCase):
    evidence = {
        'python_version': '3.11.9', 'requested': {'package': 'web', 'version': '1.0'}, 'current_packages': ['db'],
        'candidates': [
            {'type': 'version', 'package': 'web', 'version': '1.4'},
            {'type': 'package', 'package': 'other', 'version': '3.0'},
        ],
    }

    def parse(self, *items):
        return [(item['package'], item['version'], item['reason']) for item in parse_choices(
            json.dumps(choices(*items)), self.evidence)['choices']]

    def test_keeps_the_order_and_drops_invented_versions(self):
        self.assertEqual(
            self.parse(('other', '3.0', '용도가 비슷합니다.'), ('web', '9.9', '새 버전입니다.'), ('web', '1.4', '1.0과 앞 숫자가 같습니다.')),
            [('other', '3.0', '용도가 비슷합니다.'), ('web', '1.4', '1.0과 앞 숫자가 같습니다.')])

    def test_a_package_outside_the_candidates_loses_its_version(self):
        self.assertEqual(self.parse(('New_Pkg', '7.7', '용도가 비슷합니다.')), [('new-pkg', '', '용도가 비슷합니다.')])

    def test_ungrounded_reasons_are_blank(self):
        for reason in ('안전합니다.', '9.9보다 낫습니다.', 'CVE-2024-1111을 고쳤습니다.', '장기 지원 버전입니다.', '', '가' * 201):
            with self.subTest(reason=reason):
                self.assertEqual(self.parse(('web', '1.4', reason)), [('web', '1.4', '')])

    def test_rejects_answers_without_a_usable_choice(self):
        for answer in ('글', '{}', '{"choices": []}', json.dumps(choices(('web', '9.9', '이유'))),
                       json.dumps(choices(('db', '', '이미 쓰는 것'))), json.dumps(choices(('a b', '', '이름이 아님')))):
            with self.subTest(answer=answer), self.assertRaises(InvalidExplanation):
                parse_choices(answer, self.evidence)
        self.assertEqual(parse_choices('{"choices": []}', {**self.evidence, 'candidates': []}), {'choices': []})


@needs_uv
@override_settings(**ON)
class ReplacementTests(APITestCase):
    def setUp(self):
        self.project = make_project()
        self.client.force_authenticate(self.project.owner)

    def add(self, world, text, purpose='화면을 만듭니다', **values):
        with world.running():
            package_request = create_request(
                self.project, self.project.owner, raw_text=text, requirement=text, purpose=purpose)
        if values:
            PackageRequest.objects.filter(pk=package_request.pk).update(**values)
            package_request.refresh_from_db()
        return package_request

    def ask(self, world, package_request, answer=None, status=200):
        """(응답 본문, GMS mock). answer가 없으면 AI를 끈다."""
        with (
            world.running(), override_settings(AI_EXPLANATION_ENABLED=answer is not None),
            mock.patch(POST, return_value=reply(answer or {})) as sent,
        ):
            response = self.client.post(
                f'/api/projects/{self.project.pk}/package-requests/{package_request.pk}/recommendation/')
        self.assertEqual(response.status_code, status, response.content)
        self.assertNotIn(KEY, response.content.decode())
        return response.json(), sent

    def picked(self, body):
        found = body['recommendation']
        return found and (found['type'], found['requirement'], found['source'], found['verdict'])

    def vulnerable_world(self):
        return World(
            {'web': {'1.0': [], '1.1': [], '1.2': [], '2.0': []}},
            [advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1'))])

    def test_ai_choice_is_checked_again_and_returned(self):
        world = self.vulnerable_world()
        package_request = self.add(world, 'web==1.0')
        self.assertEqual(package_request.verdict, 'review')
        body, sent = self.ask(world, package_request, choices(('web', '1.2', '1.0과 앞 숫자가 같은 버전입니다.')))
        self.assertEqual(self.picked(body), ('version', 'web==1.2', 'ai', 'pass'))
        self.assertEqual(body['recommendation']['reason'], '1.0과 앞 숫자가 같은 버전입니다.')
        self.assertEqual(body['recommendation']['verdict_detail']['resolved_version'], '1.2')
        self.assertEqual((body['ai'], body['message']), ({'used': True, 'code': '', 'message': ''}, ''))
        self.assertEqual(set(body), {
            'package_request', 'recommendation', 'message', 'checked', 'ai', 'checked_at'})
        sent_data = json.loads(sent.call_args.kwargs['json']['messages'][1]['content'])
        self.assertEqual([item['version'] for item in sent_data['candidates']], ['1.2', '2.0', '1.1'])
        # 요청과 파일은 그대로이고, 추천한 조건으로 새 요청을 올릴 수 있다.
        package_request.refresh_from_db()
        self.assertEqual((package_request.requirement, PackageRequest.objects.count()), ('web==1.0', 1))
        self.assertFalse(DependencyFile.objects.exists())

    def test_invented_version_is_never_used(self):
        world = self.vulnerable_world()
        body, _ = self.ask(world, self.add(world, 'web==1.0'), choices(('web', '9.9', '새 버전입니다.')))
        self.assertEqual(self.picked(body), ('version', 'web==1.2', 'rule', 'pass'))
        self.assertEqual((body['ai']['used'], body['ai']['code']), (False, 'AI_INVALID_RESPONSE'))

    def test_a_choice_that_fails_the_check_is_skipped(self):
        # 1.2는 자체 취약점이 없지만 취약한 core를 데려온다.
        world = World(
            {'web': {'1.0': [], '1.2': ['core'], '2.0': []}, 'core': {'1.0': []}},
            [advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1')), advisory('GHSA-2', 'core', ('introduced', '0'))])
        answer = choices(('web', '1.2', '앞 숫자가 같습니다.'), ('web', '2.0', '가장 높은 버전입니다.'))
        body, _ = self.ask(world, self.add(world, 'web==1.0'), answer)
        self.assertEqual(self.picked(body), ('version', 'web==2.0', 'ai', 'pass'))
        self.assertEqual([(item['requirement'], item['verdict']) for item in body['checked']], [
            ('web==1.2', 'review'), ('web==2.0', 'pass')])

    def test_conflict_gets_a_version_that_fits_the_file(self):
        world = World({'web': {'1.0': ['core<2'], '2.0': ['core>=2'], '3.0': ['core>=3']}, 'core': {'1.0': [], '2.0': []}})
        DependencyFile.objects.create(project=self.project, raw_content='core==1.0\n')
        body, _ = self.ask(world, self.add(world, 'web==2.0'))
        self.assertEqual(self.picked(body), ('version', 'web==1.0', 'rule', 'pass'))

    def test_nothing_is_recommended_when_nothing_passes(self):
        world = World({'web': {'1.0': []}}, [advisory('GHSA-1', 'web', ('introduced', '0'))])
        body, _ = self.ask(world, self.add(world, 'web==1.0'), choices())
        self.assertEqual((body['recommendation'], body['checked']), (None, []))
        self.assertEqual(body['message'], '검사를 통과한 다른 버전이나 대체 패키지를 찾지 못했습니다.')

    def test_lookup_failure_is_not_reported_as_nothing_found(self):
        world = self.vulnerable_world()
        package_request = self.add(world, 'web==1.0')
        world.osv_down = True
        body, _ = self.ask(world, package_request, choices())
        self.assertIsNone(body['recommendation'])
        self.assertIn('확인하지 못한', body['message'])

    def test_replacement_package_named_by_ai_must_exist_in_the_catalog(self):
        world = World({'web': {'1.0': []}, 'fresh': {'1.0': [], '2.0': []}, 'ghost': {'1.0': []}},
                      [advisory('GHSA-1', 'web', ('introduced', '0'))])
        Package.objects.create(name='fresh', normalized_name='fresh', latest_version='2.0', collected_at=timezone.now())
        package_request = self.add(world, 'web==1.0')
        answer = choices(('ghost', '1.0', '용도가 비슷합니다.'), ('fresh', '0.1', '용도가 비슷합니다.'))
        body, _ = self.ask(world, package_request, answer)
        self.assertEqual(self.picked(body), ('package', 'fresh==2.0', 'ai', 'pass'))
        self.assertEqual([item['package'] for item in body['checked']], ['fresh'])

    def test_malicious_package_gets_no_other_version(self):
        world = World({'web': {'1.0': [], '2.0': []}}, [advisory('MAL-1', 'web', ('introduced', '0'), ('fixed', '2.0'))])
        package_request = self.add(world, 'web==1.0')
        self.assertEqual(package_request.verdict, 'block')
        body, _ = self.ask(world, package_request)
        self.assertIsNone(body['recommendation'])

    def test_typo_gets_the_popular_package(self):
        Package.objects.create(name='requests', normalized_name='requests', latest_version='2.0', download_rank=1, collected_at=timezone.now())
        world = World({'requests': {'2.0': []}})
        body, _ = self.ask(world, self.add(world, 'reqeusts'))
        self.assertEqual(self.picked(body), ('package', 'requests==2.0', 'rule', 'pass'))

    def test_passed_request_needs_a_rejection(self):
        world = World({'web': {'1.0': [], '2.0': []}})
        package_request = self.add(world, 'web==2.0')
        self.assertEqual(self.ask(world, package_request, status=409)[0]['error']['code'], 'NOT_NEEDED')
        PackageRequest.objects.filter(pk=package_request.pk).update(status='rejected', decision_note='2.0은 쓰지 않아요')
        body, sent = self.ask(world, package_request, choices(('web', '1.0', '2.0 대신 쓸 수 있는 버전입니다.')))
        self.assertEqual(self.picked(body), ('version', 'web==1.0', 'ai', 'pass'))
        self.assertIn('2.0은 쓰지 않아요', sent.call_args.kwargs['json']['messages'][1]['content'])

    def test_same_question_uses_the_saved_answer(self):
        world = self.vulnerable_world()
        package_request, answer = self.add(world, 'web==1.0'), choices(('web', '1.2', '앞 숫자가 같습니다.'))
        self.ask(world, package_request, answer)
        _, sent = self.ask(world, package_request, answer)
        sent.assert_not_called()
        self.assertEqual(AIExplanation.objects.count(), 1)

    def test_only_members_can_ask(self):
        world = self.vulnerable_world()
        package_request = self.add(world, 'web==1.0')
        self.client.force_authenticate(make_user('stranger'))
        self.ask(world, package_request, status=404)
        self.client.force_authenticate(None)
        self.ask(world, package_request, status=401)
