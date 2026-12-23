from unittest import mock

from django.core.cache import cache
from django.db import IntegrityError
from rest_framework.authtoken.models import Token

from accounts.login_limit import MAX_FAILURES
from accounts.tests import LOGIN, ME, PASSWORD, AccountAPITestCase, User

CHANGE = '/api/accounts/me/password/'
NEW = 'other-secret-77'


class AccountUpdateTestCase(AccountAPITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = self.create_user()
        self.use_token(Token.objects.create(user=self.user).key)

    def assert_field_error(self, response, field):
        self.assert_error(response, 400, 'VALIDATION_ERROR')
        self.assertEqual(list(response.data['error']['details']), [field])


class ProfileUpdateTest(AccountUpdateTestCase):
    def test_changes_username_and_email(self):
        response = self.client.patch(ME, {'username': '연두', 'email': 'New@Example.com'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'id': self.user.pk, 'username': '연두', 'email': 'new@example.com'})
        self.assertEqual(self.client.get(ME).json(), response.json())
        login = self.client.post(LOGIN, {'email': 'new@example.com', 'password': PASSWORD})
        self.assertEqual(login.status_code, 200)

    def test_changes_one_field_and_accepts_current_values(self):
        self.assertEqual(self.client.patch(ME, {'username': 'renamed'}, format='json').data['email'], self.user.email)
        response = self.client.patch(ME, {'username': 'renamed', 'email': 'TESTER@example.com'}, format='json')
        self.assertEqual((response.status_code, response.data['email']), (200, 'tester@example.com'))

    def test_rejects_used_or_malformed_values(self):
        self.create_user('other')
        for field, value in [('username', 'other'), ('username', 'a'), ('username', 'a b'), ('username', ''),
                             ('email', 'OTHER@example.com'), ('email', 'x'), ('email', '')]:
            with self.subTest(field=field, value=value):
                self.assert_field_error(self.client.patch(ME, {field: value}, format='json'), field)
        self.user.refresh_from_db()
        self.assertEqual((self.user.username, self.user.email), ('tester', 'tester@example.com'))

    def test_other_fields_are_ignored(self):
        self.client.patch(ME, {'is_staff': True, 'id': 999, 'password': NEW}, format='json')
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_concurrent_duplicate_returns_400(self):
        with mock.patch.object(User, 'save', side_effect=IntegrityError):
            response = self.client.patch(ME, {'username': 'renamed'}, format='json')
        self.assert_error(response, 400, 'VALIDATION_ERROR')

    def test_requires_login(self):
        self.client.credentials()
        self.assert_error(self.client.patch(ME, {'username': 'x1'}), 401, 'AUTHENTICATION_REQUIRED')
        self.assert_error(self.client.post(CHANGE, {}), 401, 'AUTHENTICATION_REQUIRED')


class PasswordChangeTest(AccountUpdateTestCase):
    def change(self, current=PASSWORD, new=NEW, confirm=None):
        return self.client.post(CHANGE, {
            'current_password': current, 'new_password': new,
            'new_password_confirm': new if confirm is None else confirm}, format='json')

    def test_changes_password_and_replaces_the_token(self):
        old = Token.objects.get(user=self.user).key
        response = self.change()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {'token', 'user'})
        self.assertNotEqual(response.data['token'], old)
        self.assert_error(self.client.get(ME), 401, 'AUTHENTICATION_FAILED')
        self.use_token(response.data['token'])
        self.assertEqual(self.client.get(ME).status_code, 200)
        self.client.credentials()
        self.assertEqual(self.client.post(LOGIN, {'email': self.user.email, 'password': NEW}).status_code, 200)
        self.assertEqual(self.client.post(LOGIN, {'email': self.user.email, 'password': PASSWORD}).status_code, 401)

    def test_rejects_wrong_current_and_unusable_new_passwords(self):
        for kwargs, field in [
            ({'current': 'wrong-1'}, 'current_password'), ({'confirm': 'x'}, 'new_password_confirm'),
            ({'new': PASSWORD}, 'new_password'), ({'new': 'xq72abc'}, 'new_password'), ({'new': 'abcdefgh'}, 'new_password'),
            ({'new': 'tester12'}, 'new_password'),
        ]:
            with self.subTest(kwargs=kwargs):
                self.assert_field_error(self.change(**kwargs), field)
        self.assert_error(self.client.post(CHANGE, {}, format='json'), 400, 'VALIDATION_ERROR')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))
        self.assertEqual(self.client.get(ME).status_code, 200)

    def test_repeated_wrong_current_password_is_limited(self):
        for _ in range(MAX_FAILURES):
            self.assertEqual(self.change(current='wrong-1').status_code, 400)
        self.assert_error(self.change(), 429, 'RATE_LIMITED')
