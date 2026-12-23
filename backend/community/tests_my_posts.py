from community.models import Post
from community.tests import LIST, CommunityTestCase


class MyPostsTest(CommunityTestCase):
    def setUp(self):
        super().setUp()
        Post.objects.create(author=self.other, title='남의 글', body='jwt')
        self.mine = Post.objects.create(author=self.author, title='내 질문', body='jwt')

    def titles(self, **query):
        response = self.client.get(LIST, query)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['count'], len(response.data['results']))
        return [post['title'] for post in response.data['results']]

    def test_only_my_posts_and_works_with_search_and_package(self):
        self.login(self.author)
        self.assertEqual(self.titles(author='me'), ['내 질문', '설치 기록'])
        self.assertEqual(self.titles(author='me', q='jwt'), ['내 질문'])
        self.assertEqual(self.titles(author='me', package='pyyaml', sort='views'), ['설치 기록'])
        self.assertEqual(len(self.titles(author='')), 3)

    def test_is_empty_without_posts(self):
        Post.objects.filter(author=self.other).delete()
        self.login(self.other)
        self.assertEqual(self.titles(author='me'), [])

    def test_requires_login_and_accepts_only_me(self):
        self.assert_error(self.client.get(LIST, {'author': 'me'}), 401, 'AUTHENTICATION_REQUIRED')
        self.assertEqual(self.client.get(LIST).status_code, 200)
        self.login(self.author)
        self.assert_error(self.client.get(LIST, {'author': 'other'}), 400, 'VALIDATION_ERROR', 'author')
