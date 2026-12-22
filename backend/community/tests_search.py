from datetime import timedelta

from django.utils import timezone

from community.models import Post
from community.tests import LIST, CommunityTestCase
from packages.models import Package
from vulnerabilities.models import VulnerabilityAlias


class PostSearchTest(CommunityTestCase):
    def setUp(self):
        super().setUp()
        self.post.delete()

    def add(self, title, body='내용', **values):
        return Post.objects.create(author=self.author, title=title, body=body, **values)

    def titles(self, **query):
        response = self.client.get(LIST, query)
        self.assertEqual(response.status_code, 200, response.data)
        return [post['title'] for post in response.data['results']]

    def test_every_word_must_match_but_fields_may_differ(self):
        self.add('윈도우에서 오류', body='Requests 설치가 안 됩니다')
        self.add('requests 질문')
        self.assertEqual(self.titles(q='REQUESTS 오류'), ['윈도우에서 오류'])
        self.assertEqual(self.titles(q='requests 없는말'), [])

    def test_title_matches_come_before_body_matches(self):
        self.add('jwt 설정')
        newer = self.add('질문', body='jwt가 뭔가요')
        Post.objects.filter(pk=newer.pk).update(created_at=timezone.now() + timedelta(days=1))
        self.assertEqual(self.titles(q='jwt'), ['jwt 설정', '질문'])
        self.assertEqual(self.titles(), ['질문', 'jwt 설정'])

    def test_same_relevance_is_newest_first(self):
        self.add('jwt 하나')
        self.add('jwt 둘')
        self.assertEqual(self.titles(q='jwt'), ['jwt 둘', 'jwt 하나'])

    def test_finds_package_and_vulnerability_ids(self):
        VulnerabilityAlias.objects.create(vulnerability=self.vulnerability, alias='CVE-2026-0001')
        self.add('패키지 글', package=self.package)
        self.add('취약점 글', vulnerability=self.vulnerability)
        self.assertEqual(self.titles(q='pyyaml'), ['패키지 글'])
        self.assertEqual(self.titles(q='ghsa-aaaa-bbbb-cccc'), ['취약점 글'])
        self.assertEqual(self.titles(q='cve-2026-0001'), ['취약점 글'])

    def test_finds_outcome_and_platform_shown_in_the_list(self):
        self.add('성공 글', outcome='installed', platform='windows')
        self.add('실패 글', outcome='failed', platform='windows')
        self.assertEqual(self.titles(q='설치 실패 windows'), ['실패 글'])

    def test_combines_with_package_filter_and_pages(self):
        Post.objects.bulk_create(
            [Post(author=self.author, title=f'메모 {i}', body='b', package=self.package) for i in range(21)])
        self.add('메모')
        response = self.client.get(LIST, {'q': '메모', 'package': 'PyYAML', 'page': 2})
        self.assertEqual((response.data['count'], len(response.data['results'])), (21, 1))
        self.assertIn('q=', response.data['previous'])

    def test_unusual_input_is_plain_text(self):
        self.add('100% 성공')
        self.add('다른 글')
        self.assertEqual(self.titles(q='100%'), ['100% 성공'])
        self.assertEqual(self.titles(q='_'), [])
        package = Package.objects.create(name='a-b', normalized_name='a-b', collected_at=timezone.now())
        self.add('묶음', package=package)
        self.assertEqual(self.titles(q='.'), [])
        Post.objects.filter(title='묶음').delete()
        self.assertEqual(len(self.titles(q='   ')), 2)
        self.assertEqual(self.titles(q='글 ' * 5000), ['다른 글'])
        self.assertEqual(self.titles(q=' '.join(str(i) for i in range(5000))), [])

    def test_decomposed_hangul_matches(self):
        self.add('설치 오류')
        self.add('다른 글')
        self.assertEqual(self.titles(q='\u1109\u1165\u11af\u110e\u1175'), ['설치 오류'])

    def test_query_count_does_not_grow(self):
        for index in range(3):
            self.add(f'jwt {index}', package=self.package, vulnerability=self.vulnerability)
        with self.assertNumQueries(2):
            self.titles(q='jwt 내용')
