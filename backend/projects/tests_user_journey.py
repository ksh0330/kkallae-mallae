"""처음 온 두 사람이 화면과 같은 순서로 API를 쓴다: 가입 → 프로젝트 → 파일 분석 → 추가 요청 → 팀원 승인 → 내보내기.

토큰도 가입 응답에서 받은 것을 쓴다. PyPI와 OSV의 응답만 대신하고 판정과 조합 계산은 실제 코드이다.
"""

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient, APITestCase

from analysis.tests.helpers import World, advisory, needs_uv

PASSWORD = 'journey-2026'


@needs_uv
class UserJourneyTest(APITestCase):
    def call(self, client, method, url, data=None, *, status=200, format='json'):
        response = getattr(client, method)(f'/api/{url}', data, format=format)
        self.assertEqual(response.status_code, status, response.content.decode())
        return response.json() if response.content else None

    def sign_up(self, username):
        client = APIClient()
        body = self.call(client, 'post', 'accounts/register/', {
            'username': username, 'email': f'{username}@example.com',
            'password': PASSWORD, 'password_confirm': PASSWORD,
        }, status=201)
        client.credentials(HTTP_AUTHORIZATION=f'Token {body["token"]}')
        return client

    def upload(self, client, base, text):
        file = SimpleUploadedFile('requirements.txt', text.encode(), content_type='text/plain')
        return self.call(client, 'post', f'{base}dependency-files/', {'file': file}, status=201, format='multipart')

    def request(self, client, base, text):
        return self.call(
            client, 'post', f'{base}package-requests/', {'raw_text': text, 'purpose': '로그인'}, status=201)

    def test_from_sign_up_to_team_approval(self):
        leader, mate, outsider = (self.sign_up(name) for name in ['leader', 'mate', 'outsider'])

        project = self.call(leader, 'post', 'projects/', {
            'name': '여행 일정', 'python_version': '3.11.9', 'platforms': ['windows', 'macos']}, status=201)
        base = f'projects/{project["id"]}/'
        self.call(mate, 'get', base, status=404)
        self.call(leader, 'post', f'{base}members/', {'username': 'mate'}, status=201)
        self.assertEqual([item['id'] for item in self.call(mate, 'get', 'projects/')], [project['id']])

        world = World(
            {'web': {'1.0': [], '1.1': []}, 'login': {'1.0': ['web>=1'], '2.0': ['web>=1']}},
            [advisory('GHSA-1', 'web', ('introduced', '0'), ('fixed', '1.1'))])
        with world.running():
            self.upload(leader, base, 'web==1.0\n')
            first = self.call(leader, 'post', f'{base}analyses/', {}, status=201)
            self.assertEqual((first['status'], first['summary']['affected']), ('completed', 1))
            self.assertEqual(self.call(mate, 'get', f'analyses/{first["id"]}/')['id'], first['id'])
            self.upload(leader, base, f'web=={first["plans"][0]["changes"][0]["to"]}\n')

            # 없는 패키지는 막히고, 버전 없이 요청한 패키지는 판정에서 확인한 버전으로 기록된다.
            made_up = self.request(mate, base, 'no-such-package')
            wanted = self.request(mate, base, 'pip install login')
            self.assertEqual((made_up['verdict'], wanted['verdict']), ('block', 'pass'))

            def decide(client, item, decision, status=200):
                return self.call(client, 'patch', f'{base}package-requests/{item["id"]}/', {
                    'status': decision, 'decision_note': '팀에서 확인'}, status=status)

            decide(outsider, wanted, 'approved', 404)
            decide(mate, wanted, 'approved', 403)
            decide(leader, made_up, 'approved', 409)
            decide(leader, made_up, 'rejected')
            approved = decide(leader, wanted, 'approved')
            self.assertEqual((approved['status'], approved['decided_by']['username']), ('approved', 'leader'))
            decide(leader, wanted, 'approved', 409)

            second = self.call(mate, 'post', f'{base}analyses/', {}, status=201)

        self.assertEqual(
            {item['normalized_name']: item['pinned_version'] for item in second['items']},
            {'web': '1.1', 'login': '2.0'})
        self.assertEqual((second['status'], second['summary']['affected']), ('completed', 0))
        content = self.call(mate, 'get', f'{base}baseline/?type=constraints')['content']
        self.assertEqual(
            [line for line in content.splitlines() if line and not line.startswith('#')], ['web==1.1', 'login==2.0'])
        self.assertEqual(
            {item['requirement']: item['status'] for item in self.call(mate, 'get', f'{base}package-requests/')},
            {'login': 'approved', 'no-such-package': 'rejected'})

        # 다른 팀의 분석은 볼 수 없고, 로그아웃한 토큰은 더 쓸 수 없다.
        self.call(outsider, 'get', f'analyses/{second["id"]}/', status=404)
        self.call(leader, 'post', 'accounts/logout/', status=204)
        self.call(leader, 'get', base, status=401)
        login = self.call(APIClient(), 'post', 'accounts/login/', {'email': 'leader@example.com', 'password': PASSWORD})
        leader.credentials(HTTP_AUTHORIZATION=f'Token {login["token"]}')
        self.assertEqual(self.call(leader, 'get', base)['name'], '여행 일정')
