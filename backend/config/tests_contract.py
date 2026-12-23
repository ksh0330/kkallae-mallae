"""모든 API가 함께 지켜야 하는 약속: 오류 형식, 기본 인증, 환경 변수 해석."""

import os
import re
from unittest import mock

from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.test import SimpleTestCase, TestCase
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework import exceptions
from rest_framework.permissions import AllowAny
from rest_framework.test import APIClient

from config.exceptions import custom_exception_handler
from config.settings import _get_bool, _get_list

# 로그인 없이 쓰는 것이 확정된 주소(docs/team-plan.md 5절). <>는 경로 변수. 늘릴 때는 의도한 공개인지 확인한다.
PUBLIC = {
    # 고를 수 있는 .gitignore 항목과 합친 내용. 사용자나 프로젝트의 정보는 없다.
    'api/gitignore/', 'api/gitignore/templates/', 'api/gitignore/download/',
    'api/health/', 'api/accounts/register/', 'api/accounts/login/',
    'api/packages/', 'api/packages/<>/',
}


def api_views(resolver=None, prefix=''):
    """(주소, 뷰 클래스). admin 등 DRF 뷰가 아닌 것은 제외한다."""
    for entry in (resolver or get_resolver()).url_patterns:
        route = prefix + str(entry.pattern)
        if isinstance(entry, URLResolver):
            yield from api_views(entry, route)
        elif isinstance(entry, URLPattern) and route.startswith('api/'):
            yield route, getattr(entry.callback, 'cls', None)


class ErrorFormatTest(SimpleTestCase):
    def test_every_error_uses_the_same_shape(self):
        cases = [
            (exceptions.ValidationError(['x']), 400, 'VALIDATION_ERROR'),
            (exceptions.ParseError(), 400, 'PARSE_ERROR'),
            (exceptions.NotAuthenticated(), 401, 'AUTHENTICATION_REQUIRED'),
            (exceptions.AuthenticationFailed(), 401, 'AUTHENTICATION_FAILED'),
            (exceptions.PermissionDenied(), 403, 'PERMISSION_DENIED'),
            (PermissionDenied(), 403, 'PERMISSION_DENIED'),
            (exceptions.NotFound(), 404, 'NOT_FOUND'),
            (Http404(), 404, 'NOT_FOUND'),
            (exceptions.MethodNotAllowed('PUT'), 405, 'METHOD_NOT_ALLOWED'),
            (exceptions.UnsupportedMediaType('text/xml'), 415, 'UNSUPPORTED_MEDIA_TYPE'),
            (exceptions.Throttled(), 429, 'RATE_LIMITED'),
        ]
        for exc, status, code in cases:
            with self.subTest(type=type(exc).__name__):
                # DRF가 예외 처리 중에 트랜잭션 상태를 확인하므로 DB 접근만 막아 둔다.
                with mock.patch('rest_framework.views.set_rollback'):
                    response = custom_exception_handler(exc, {})
                self.assertEqual(response.status_code, status)
                self.assertEqual(list(response.data), ['error'])
                error = response.data['error']
                self.assertEqual(set(error), {'code', 'message', 'details'})
                self.assertEqual(error['code'], code)
                self.assertTrue(error['message'])
                self.assertIsInstance(error['details'], dict)

    def test_unexpected_errors_are_not_swallowed(self):
        self.assertIsNone(custom_exception_handler(RuntimeError('bug'), {}))


class DefaultAuthenticationTest(TestCase):
    def test_only_agreed_endpoints_are_public(self):
        found = list(api_views())
        self.assertIn('api/accounts/me/', [route for route, _ in found])
        for route, view in found:
            with self.subTest(route=route):
                self.assertIsNotNone(view, 'DRF 뷰가 아니면 기본 인증이 적용되지 않는다.')
                if re.sub(r'<[^>]*>', '<>', route) not in PUBLIC:
                    self.assertTrue(view.permission_classes)
                    self.assertNotIn(AllowAny, view.permission_classes)

    def test_me_without_token_is_401(self):
        response = APIClient().get('/api/accounts/me/')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data['error']['code'], 'AUTHENTICATION_REQUIRED')


class EnvironmentValueTest(SimpleTestCase):
    def test_only_explicit_values_turn_a_flag_on(self):
        for raw, expected in [('True', True), (' on ', True), ('1', True), ('False', False), ('', False), ('0', False)]:
            with self.subTest(raw=raw), mock.patch.dict(os.environ, {'X_FLAG': raw}):
                self.assertIs(_get_bool('X_FLAG', default=True), expected)

    def test_unset_flag_uses_the_default(self):
        with mock.patch.dict(os.environ):
            os.environ.pop('X_FLAG', None)
            self.assertIs(_get_bool('X_FLAG', default=True), True)

    def test_list_ignores_blanks(self):
        with mock.patch.dict(os.environ, {'X_LIST': ' a, ,b,'}):
            self.assertEqual(_get_list('X_LIST'), ['a', 'b'])
