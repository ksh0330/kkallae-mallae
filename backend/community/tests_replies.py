from community.models import Comment, Post
from community.tests import LIST, CommunityTestCase
from projects.tests import make_user


class ReplyTest(CommunityTestCase):
    def setUp(self):
        super().setUp()
        self.comments = f'{self.url}comments/'
        self.root = Comment.objects.create(post=self.post, author=self.author, body='댓글')

    def write(self, body='답글', **data):
        return self.client.post(self.comments, {'body': body, **data}, format='json')

    def reply(self, user=None):
        return Comment.objects.create(post=self.post, author=user or self.other, body='답글', parent=self.root)

    def delete(self, comment):
        response = self.client.delete(f'{self.comments}{comment.pk}/')
        self.assertEqual(response.status_code, 204, response.data)

    def detail(self):
        return self.client.get(self.url).data

    def test_reply_points_to_its_comment(self):
        self.login(self.other)
        response = self.write(parent=self.root.pk)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual((response.data['parent'], response.data['is_edited'], response.data['is_deleted']), (
            self.root.pk, False, False))
        for data in ({}, {'parent': None}):
            self.assertIsNone(self.write(**data).data['parent'])
        self.assertEqual([row['parent'] for row in self.detail()['comments']], [None, self.root.pk, None, None])
        self.assertEqual(self.detail()['comment_count'], 4)

    def test_reply_is_only_one_level_and_inside_the_same_post(self):
        self.login(self.other)
        elsewhere = Comment.objects.create(
            post=Post.objects.create(author=self.author, title='다른 글', body='x'), author=self.author, body='x')
        for parent in (self.reply().pk, elsewhere.pk, 9999, 'x'):
            with self.subTest(parent=parent):
                self.assert_error(self.write(parent=parent), 400, 'VALIDATION_ERROR', 'parent')
        self.assertEqual(self.post.comments.count(), 2)

    def test_deleting_a_comment_with_replies_leaves_its_place(self):
        reply = self.reply()
        self.login(self.author)
        self.delete(self.root)
        self.root.refresh_from_db()
        self.assertEqual(self.root.body, '')  # 지운 내용은 DB에도 남기지 않는다
        body = self.detail()
        row = body['comments'][0]
        self.assertEqual((row['id'], row['body'], row['is_deleted'], row['author']), (
            self.root.pk, '삭제된 댓글입니다', True, {'id': None, 'username': ''}))
        self.assertEqual((body['comments'][1]['id'], body['comments'][1]['body']), (reply.pk, '답글'))
        self.assertEqual(body['comment_count'], 1)
        self.assertEqual(self.client.get(LIST).data['results'][0]['comment_count'], 1)

        url = f'{self.comments}{self.root.pk}/'
        self.assert_error(self.client.delete(url), 404, 'NOT_FOUND')
        self.assert_error(self.client.patch(url, {'body': '되살림'}, format='json'), 404, 'NOT_FOUND')
        self.assert_error(self.write(parent=self.root.pk), 400, 'VALIDATION_ERROR', 'parent')

    def test_deleted_place_disappears_with_its_last_reply(self):
        first, last = self.reply(), self.reply()
        self.login(self.author)
        self.delete(self.root)
        self.login(self.other)
        self.delete(first)
        self.assertEqual(len(self.detail()['comments']), 2)
        self.delete(last)
        self.assertEqual(self.detail()['comments'], [])

    def test_deleting_a_reply_keeps_a_living_comment(self):
        self.login(self.other)
        self.delete(self.reply())
        self.assertEqual([row['id'] for row in self.detail()['comments']], [self.root.pk])
        self.login(self.author)
        self.delete(self.root)
        self.assertFalse(self.post.comments.exists())

    def test_replies_survive_when_the_account_is_removed(self):
        user = make_user('leaving')
        root = Comment.objects.create(post=self.post, author=user, body='x')
        reply = Comment.objects.create(post=self.post, author=self.other, body='답글', parent=root)
        user.delete()
        reply.refresh_from_db()
        self.assertIsNone(reply.parent)
        self.post.delete()
        self.assertFalse(Comment.objects.exists())


class EditCommentTest(CommunityTestCase):
    def setUp(self):
        super().setUp()
        self.comment = Comment.objects.create(post=self.post, author=self.author, body='댓글')
        self.comment_url = f'{self.url}comments/{self.comment.pk}/'

    def edit(self, **data):
        return self.client.patch(self.comment_url, data, format='json')

    def test_author_edits_and_it_is_marked(self):
        self.login(self.author)
        self.assertFalse(self.edit(body='댓글').data['is_edited'])  # 그대로 저장하면 표시하지 않는다
        response = self.edit(body='고친 댓글')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual((response.data['body'], response.data['is_edited']), ('고친 댓글', True))
        row = self.client.get(self.url).data['comments'][0]
        self.assertEqual((row['body'], row['is_edited'], row['created_at']), (
            '고친 댓글', True, response.data['created_at']))

    def test_only_the_body_changes(self):
        other = Comment.objects.create(post=self.post, author=self.other, body='x')
        self.login(self.author)
        self.assertEqual(self.edit(parent=other.pk, author=self.other.pk, is_deleted=True).status_code, 200)
        self.comment.refresh_from_db()
        self.assertEqual((self.comment.parent, self.comment.author, self.comment.edited_at), (None, self.author, None))

    def test_invalid_body_other_people_and_anonymous(self):
        self.assert_error(self.edit(body='x'), 401, 'AUTHENTICATION_REQUIRED')
        self.login(self.other)
        self.assert_error(self.edit(body='x'), 403, 'PERMISSION_DENIED')
        self.login(self.author)
        for body in ('', '  ', 'x' * 2001):
            self.assert_error(self.edit(body=body), 400, 'VALIDATION_ERROR', 'body')
        self.assertEqual(self.client.put(self.comment_url, {'body': 'x'}, format='json').status_code, 405)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.body, '댓글')
