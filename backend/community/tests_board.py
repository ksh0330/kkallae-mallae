from community.models import Post
from community.tests import LIST, CommunityTestCase

SEARCH = '/api/community/vulnerabilities/'


class BoardTest(CommunityTestCase):
    def test_outcome_filter(self):
        Post.objects.create(author=self.author, title='질문 글', body='b', outcome='question')
        titles = lambda value: [post['title'] for post in self.client.get(LIST, {'outcome': value}).data['results']]
        self.assertEqual(titles('question'), ['질문 글'])
        self.assertNotIn('질문 글', titles('none'))
        self.assertEqual(self.client.get(LIST, {'outcome': 'nope'}).status_code, 400)

    def test_pages_keep_category(self):
        Post.objects.bulk_create(
            [Post(author=self.author, title=f'정보 {n}', body='b', outcome='info') for n in range(21)])
        second = self.client.get(LIST, {'outcome': 'info', 'sort': 'likes', 'page': 2}).data
        self.assertEqual((second['count'], len(second['results'])), (21, 1))

    def test_several_platforms(self):
        self.client.force_authenticate(self.author)
        response = self.client.post(
            LIST, {'title': 't', 'body': 'b', 'platforms': ['linux', 'windows']}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['platforms'], ['windows', 'linux'])
        found = self.client.get(LIST, {'q': 'linux'}).data['results']
        self.assertIn('t', [post['title'] for post in found])

    def test_vulnerability_search(self):
        self.assertIn(self.client.get(SEARCH, {'package': 'requests'}).status_code, [401, 403])
        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.get(SEARCH).status_code, 400)
        self.assertEqual(self.client.get(SEARCH, {'q': 'no-such-word'}).data, [])
