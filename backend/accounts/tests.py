import time
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import MD5PasswordHasher
from django.core.cache import cache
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
        for password in ['xq72abc', '1234567890', 'onlyletters', '!!!!????', '가나다라마바사1', 'password123', 'newbie@example.com']:
            with self.subTest(password=password):
                self.assert_rejected('password', password=password, password_confirm=password)
        self.assert_rejected('password', password='a1' * 65, password_confirm='a1' * 65)

    def test_password_errors_name_every_broken_rule(self):
        response = self.client.post(REGISTER, self.register_data(password='xqz', password_confirm='xqz'))
        self.assertEqual(response.data['error']['details']['password'], [
            '비밀번호는 8자 이상이어야 합니다.', '영문, 숫자, 특수문자 중 2가지 이상을 섞어 주세요.',
        ])

    def test_similar_and_common_passwords_are_explained(self):
        for password, word in [('newbie12', '비슷한'), ('password1', '추측하기 쉬운')]:
            with self.subTest(password=password):
                response = self.client.post(REGISTER, self.register_data(password=password, password_confirm=password))
                messages = response.data['error']['details']['password']
                self.assertEqual(len(messages), 1)
                self.assertIn(word, messages[0])

    def test_accepts_any_two_kinds_at_minimum_length(self):
        for index, password in enumerate(['xq72mk94', 'xq!?mk!?', '72!?94!?', '가나 x7다라마']):
            with self.subTest(password=password):
                response = self.client.post(REGISTER, self.register_data(
                    username=f'member{index}', email=f'm{index}@example.com',
                    password=password, password_confirm=password,
                ))
                self.assertEqual(response.status_code, 201, response.data)

    def test_username_length_and_characters(self):
        for username in ['a', 'a' * 31, 'has space', 'semi;colon']:
            with self.subTest(username=username):
                self.assert_rejected('username', username=username)
        for index, username in enumerate(['연주', 'a' * 30, 'a.b_c-d']):
            with self.subTest(username=username):
                response = self.client.post(
                    REGISTER, self.register_data(username=username, email=f'u{index}@example.com'),
                )
                self.assertEqual(response.status_code, 201, response.data)

    def test_rejects_malformed_or_too_long_email(self):
        for email in ['no-at-sign', 'a@b', f'{"a" * 60}@{"b" * 60}.{"c" * 60}.{"d" * 60}.{"e" * 60}.com']:
            with self.subTest(email=email):
                self.assert_rejected('email', email=email)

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
        cache.clear()
        self.addCleanup(cache.clear)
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

    def test_accounts_older_than_the_signup_rules_can_still_log_in(self):
        for username, password in [('b', 'onlyletters'), ('c' * 150, '1'), ('d', 'x1y2')]:
            with self.subTest(username=username):
                User.objects.create_user(username=username, email=f'{username[:9]}@old.com', password=password)
                response = self.client.post(LOGIN, {'username': username, 'password': password})
                self.assertEqual(response.status_code, 200, response.data)

    def test_repeated_failures_are_blocked_for_that_username_only(self):
        wrong = {'username': 'tester', 'password': 'wrong'}
        right = {'username': 'tester', 'password': PASSWORD}
        for _ in range(10):
            self.assert_error(self.client.post(LOGIN, wrong), 401, 'INVALID_CREDENTIALS')
        self.assert_error(self.client.post(LOGIN, right), 429, 'RATE_LIMITED')
        self.create_user('other')
        self.assertEqual(self.client.post(LOGIN, {'username': 'other', 'password': PASSWORD}).status_code, 200)
        self.assertEqual(self.client.post(LOGIN, right, REMOTE_ADDR='10.0.0.9').status_code, 200)
        with mock.patch('accounts.login_limit.time.time', return_value=time.time() + 301):
            self.assertEqual(self.client.post(LOGIN, right).status_code, 200)

    def test_successful_login_resets_the_failure_count(self):
        wrong = {'username': 'tester', 'password': 'wrong'}
        for _ in range(9):
            self.client.post(LOGIN, wrong)
        self.assertEqual(self.client.post(LOGIN, {'username': 'tester', 'password': PASSWORD}).status_code, 200)
        self.assert_error(self.client.post(LOGIN, wrong), 401, 'INVALID_CREDENTIALS')
        self.assert_error(self.client.post(LOGIN, wrong), 401, 'INVALID_CREDENTIALS')

    def test_too_long_username_returns_400(self):
        response = self.client.post(LOGIN, {'username': 'a' * 151, 'password': PASSWORD})
        self.assert_error(response, 400, 'VALIDATION_ERROR')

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


class EmailLoginTest(AccountAPITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = self.create_user()

    def login(self, email, password=PASSWORD, **extra):
        return self.client.post(LOGIN, {'email': email, 'password': password}, **extra)

    def test_login_with_email_returns_token_and_user(self):
        response = self.login('tester@example.com')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.json(), {
            'token': Token.objects.get(user=self.user).key,
            'user': {'id': self.user.pk, 'username': 'tester', 'email': 'tester@example.com'},
        })

    def test_registered_email_logs_in_whatever_its_case_or_outer_spaces(self):
        self.client.post(REGISTER, self.register_data(email='Newbie@Example.com'))
        for email in ['newbie@example.com', 'NEWBIE@example.COM', ' Newbie@Example.com ']:
            with self.subTest(email=email):
                response = self.login(email)
                self.assertEqual(response.status_code, 200, response.data)
                self.assertEqual(response.data['user']['username'], 'newbie')

    def test_account_saved_with_uppercase_email_can_log_in(self):
        # createsuperuser와 관리자 화면은 @ 앞부분을 소문자로 바꾸지 않는다.
        User.objects.create_user(username='admin', email='Admin@example.com', password=PASSWORD)
        self.assertEqual(self.login('admin@example.com').data['user']['username'], 'admin')

    def test_exact_spelling_wins_when_emails_differ_only_by_case(self):
        User.objects.create_user(username='upper', email='TESTER@example.com', password=PASSWORD)
        self.assertEqual(self.login('tester@example.com').data['user']['username'], 'tester')
        self.assertEqual(self.login('TESTER@example.com').data['user']['username'], 'upper')

    def test_failures_do_not_reveal_whether_the_email_is_registered(self):
        self.create_user('inactive', is_active=False)
        bodies = []
        for email, password in [
            ('tester@example.com', 'wrong'), ('nobody@example.com', PASSWORD), ('inactive@example.com', PASSWORD),
        ]:
            with self.subTest(email=email):
                # 없는 계정도 비밀번호를 한 번 계산해야 응답 시간으로 구별할 수 없다.
                with mock.patch(
                    'django.contrib.auth.hashers.MD5PasswordHasher.encode', autospec=True,
                    side_effect=MD5PasswordHasher.encode,
                ) as encode:
                    response = self.login(email, password)
                self.assert_error(response, 401, 'INVALID_CREDENTIALS')
                self.assertEqual(encode.call_count, 1)
                bodies.append(response.json())
        self.assertEqual(bodies, [bodies[0]] * 3)
        self.assertEqual(bodies[0]['error']['message'], '이메일 또는 비밀번호가 올바르지 않습니다.')
        self.assertFalse(Token.objects.exists())

    def test_username_that_looks_like_an_email_is_not_matched_as_email(self):
        User.objects.create_user(username='nobody@example.com', email='owner@example.com', password=PASSWORD)
        self.assert_error(self.login('nobody@example.com'), 401, 'INVALID_CREDENTIALS')

    def test_repeated_failures_are_blocked_regardless_of_case(self):
        for index in range(10):
            email = 'tester@example.com' if index % 2 else 'Tester@Example.com'
            self.assert_error(self.login(email, 'wrong'), 401, 'INVALID_CREDENTIALS')
        self.assert_error(self.login('tester@example.com'), 429, 'RATE_LIMITED')
        self.assertEqual(self.login('tester@example.com', REMOTE_ADDR='10.0.0.9').status_code, 200)

    def test_malformed_or_blank_email_returns_400(self):
        for email in ['', 'tester', 'a' * 250 + '@example.com']:
            with self.subTest(email=email):
                response = self.login(email)
                self.assert_error(response, 400, 'VALIDATION_ERROR')
                self.assertEqual(set(response.data['error']['details']), {'email'})

    def test_missing_email_and_username_is_reported_on_email(self):
        response = self.client.post(LOGIN, {'password': PASSWORD})
        self.assert_error(response, 400, 'VALIDATION_ERROR')
        self.assertEqual(set(response.data['error']['details']), {'email'})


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
