from django.core.exceptions import ValidationError

from community.models import Post
from community.tests import LIST, CommunityTestCase
from config.banned_words import check_banned_words


class BannedWordsTest(CommunityTestCase):
    def test_normal_words_pass(self):
        for text in ['시발점', '출시발표', '질병신고', '다시 발생', '개발 새 버전', '병 신청', 'shell script']:
            check_banned_words(text)
        for text in ['씨발', '이런 병신', 'FUCK', '개새끼']:
            with self.assertRaises(ValidationError, msg=text):
                check_banned_words(text)

    def test_posts_comments_and_names_are_checked(self):
        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.post(LIST, {'title': '씨발', 'body': 'b'}).status_code, 400)
        self.assertEqual(self.client.post(f'{LIST}{self.post.pk}/comments/', {'body': '지랄'}).status_code, 400)
        self.assertEqual(Post.objects.count(), 1)
        self.client.force_authenticate(None)
        response = self.client.post('/api/accounts/register/', {
            'username': '개새끼', 'email': 'a@example.org',
            'password': 'pw-1234-abcd', 'password_confirm': 'pw-1234-abcd'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('username', str(response.data))
