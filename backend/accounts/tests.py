from unittest import mock

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

User = get_user_model()

REGISTER = '/api/accounts/register/'
LOGIN = '/api/accounts/login/'
LOGOUT = '/api/accounts/logout/'
ME = '/api/accounts/me/'
PASSWORD = 'strong-password-123!'


# 해시 강도는 검증 대상이 아니므로 빠른 해시로 테스트한다.
@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class AccountAPITestCase(APITestCase):
    def register_data(self, **kwargs):
        return {
            'username': 'newbie', 'email': 'newbie@example.com',
            'password': PASSWORD, 'password_confirm': PASSWORD, **kwargs,
        }

    def create_user(self, username='tester', **kwargs):
        return User.objects.create_user(
            username=username, email=f'{username}@example.com', password=PASSWORD, **kwargs,
        )

    def use_token(self, key):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {key}')

    def assert_error(self, response, status_code, code):
        self.assertEqual(response.status_code, status_code, response.data)
        self.assertEqual(set(response.data['error']), {'code', 'message', 'details'})
        self.assertEqual(response.data['error']['code'], code)


class RegisterTest(AccountAPITestCase):
    def assert_rejected(self, field, **kwargs):
        before = User.objects.count()
        response = self.client.post(REGISTER, self.register_data(**kwargs))
        self.assert_error(response, 400, 'VALIDATION_ERROR')
        self.assertIn(field, response.data['error']['details'])
        self.assertEqual(User.objects.count(), before)

    def test_register_returns_usable_token_without_password(self):
        response = self.client.post(REGISTER, self.register_data(email='Newbie@Example.com'))
        self.assertEqual(response.status_code, 201)
        user = User.objects.get()
        self.assertEqual(response.json(), {
            'token': Token.objects.get(user=user).key,
            'user': {'id': user.pk, 'username': 'newbie', 'email': 'newbie@example.com'},
        })
        self.assertTrue(user.check_password(PASSWORD))
        self.use_token(response.data['token'])
        self.assertEqual(self.client.get(ME).status_code, 200)

    def test_privileged_fields_are_ignored(self):
        self.client.post(REGISTER, self.register_data(is_staff=True, is_superuser=True))
        user = User.objects.get()
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_rejects_duplicate_username_and_email(self):
        self.create_user()
        self.assert_rejected('username', username='tester')
        self.assert_rejected('email', email='TESTER@example.com')
        response = self.client.post(REGISTER, self.register_data(email='tester@example.com'))
        self.assertEqual(response.data['error']['details']['email'], ['이미 사용 중인 이메일입니다.'])

    def test_rejects_weak_password(self):
        for password in ['short1!', '1234567890', 'password123', 'newbie@example.com']:
            with self.subTest(password=password):
                self.assert_rejected('password', password=password, password_confirm=password)

    def test_rejects_password_confirm_mismatch(self):
        self.assert_rejected('password_confirm', password_confirm=PASSWORD + ' ')

    def test_rejects_missing_fields(self):
        response = self.client.post(REGISTER, {})
        self.assert_error(response, 400, 'VALIDATION_ERROR')
        self.assertEqual(
            set(response.data['error']['details']),
            {'username', 'email', 'password', 'password_confirm'},
        )

    def test_concurrent_duplicate_returns_400(self):
        with mock.patch.object(User.objects, 'create_user', side_effect=IntegrityError):
            response = self.client.post(REGISTER, self.register_data())
        self.assert_error(response, 400, 'VALIDATION_ERROR')


class LoginTest(AccountAPITestCase):
    def setUp(self):
        self.user = self.create_user()

    def test_login_returns_token_and_user_without_password(self):
        response = self.client.post(LOGIN, {'username': 'tester', 'password': PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'token': Token.objects.get(user=self.user).key,
            'user': {'id': self.user.pk, 'username': 'tester', 'email': 'tester@example.com'},
        })

    def test_all_login_failures_look_the_same(self):
        self.create_user('inactive', is_active=False)
        bodies = []
        for username, password in [('tester', 'wrong'), ('nobody', PASSWORD), ('inactive', PASSWORD)]:
            with self.subTest(username=username):
                response = self.client.post(LOGIN, {'username': username, 'password': password})
                self.assert_error(response, 401, 'INVALID_CREDENTIALS')
                bodies.append(response.json())
        self.assertEqual(bodies, [bodies[0]] * 3)
        self.assertFalse(Token.objects.exists())

    def test_missing_fields_return_400(self):
        self.assert_error(self.client.post(LOGIN, {}), 400, 'VALIDATION_ERROR')

    def test_json_login_and_malformed_json_bodies(self):
        body = {'username': 'tester', 'password': PASSWORD}
        self.assertEqual(self.client.post(LOGIN, body, format='json').status_code, 200)
        for raw, code in [
            ('{', 'PARSE_ERROR'), ('[]', 'VALIDATION_ERROR'), ('null', 'VALIDATION_ERROR'),
            ('{"username": ["tester"], "password": {}}', 'VALIDATION_ERROR'),
            ('{"username": "tester", "password": "\\ud800"}', 'VALIDATION_ERROR'),
        ]:
            with self.subTest(raw=raw):
                response = self.client.post(LOGIN, raw, content_type='application/json')
                self.assert_error(response, 400, code)

    def test_stale_token_header_does_not_block_login_or_register(self):
        self.use_token('stale-token')
        response = self.client.post(LOGIN, {'username': 'tester', 'password': PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.post(REGISTER, self.register_data()).status_code, 201)


class LogoutAndMeTest(AccountAPITestCase):
    def test_requires_authentication(self):
        self.assert_error(self.client.get(ME), 401, 'AUTHENTICATION_REQUIRED')
        self.assert_error(self.client.post(LOGOUT), 401, 'AUTHENTICATION_REQUIRED')

    def test_token_of_deactivated_user_is_rejected(self):
        user = self.create_user()
        self.use_token(Token.objects.create(user=user).key)
        user.is_active = False
        user.save()
        self.assert_error(self.client.get(ME), 401, 'AUTHENTICATION_FAILED')

    def test_me_returns_only_own_info(self):
        self.create_user('other')
        user = self.create_user()
        self.use_token(Token.objects.create(user=user).key)
        response = self.client.get(ME)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {'id': user.pk, 'username': 'tester', 'email': 'tester@example.com'},
        )

    def test_logged_out_token_is_rejected_and_other_users_stay_logged_in(self):
        other_token = Token.objects.create(user=self.create_user('other'))
        old_key = Token.objects.create(user=self.create_user()).key
        self.use_token(old_key)
        self.assertEqual(self.client.post(LOGOUT).status_code, 204)
        self.assert_error(self.client.get(ME), 401, 'AUTHENTICATION_FAILED')
        self.assertTrue(Token.objects.filter(pk=other_token.pk).exists())

        response = self.client.post(LOGIN, {'username': 'tester', 'password': PASSWORD})
        self.assertNotEqual(response.data['token'], old_key)
