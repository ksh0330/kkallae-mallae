from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from rest_framework import exceptions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, APITestCase
from rest_framework.views import APIView

from accounts.permissions import IsOwner, IsProjectOwner
from config.exceptions import AppAPIException

User = get_user_model()


class _ProtectedProbeView(APIView):
    def get(self, request):
        return Response({'user': request.user.username})


class _ValidationErrorProbeView(APIView):
    permission_classes = []

    def get(self, request):
        raise exceptions.ValidationError({'name': ['이 필드는 필수 항목입니다.']})


class _ExternalErrorProbeView(APIView):
    permission_classes = []

    def get(self, request):
        raise AppAPIException(
            '외부 OSV API 응답 시간이 초과되었습니다.',
            code='EXTERNAL_API_TIMEOUT',
            details={'source': 'osv', 'status': 'unverified'},
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        )


class HealthCheckAPITest(APITestCase):
    def test_health_endpoint_returns_ok_without_auth(self):
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {'status': 'ok', 'service': 'depverdict-backend'},
        )

    def test_unknown_api_endpoint_returns_404(self):
        response = self.client.get('/api/nonexistent/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cors_header_allows_frontend_dev_origin(self):
        response = self.client.get(
            '/api/health/',
            HTTP_ORIGIN='http://localhost:5173',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.headers.get('Access-Control-Allow-Origin'),
            'http://localhost:5173',
        )


class AuthAndExceptionConfigTest(APITestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = User.objects.create_user(
            username='tester',
            email='tester@example.com',
            password='strong-password-123!',
        )
        self.other_user = User.objects.create_user(
            username='other',
            email='other@example.com',
            password='strong-password-123!',
        )
        self.token = Token.objects.create(user=self.user)

    def test_protected_view_requires_authentication_with_standard_error_format(self):
        request = self.factory.get('/api/probe/')
        response = _ProtectedProbeView.as_view()(request)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data['error']['code'], 'AUTHENTICATION_REQUIRED')
        self.assertIn('message', response.data['error'])
        self.assertEqual(response.data['error']['details'], {})

    def test_protected_view_accepts_valid_token(self):
        request = self.factory.get(
            '/api/probe/',
            HTTP_AUTHORIZATION=f'Token {self.token.key}',
        )
        response = _ProtectedProbeView.as_view()(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {'user': 'tester'})

    def test_protected_view_rejects_invalid_token_with_standard_error_format(self):
        request = self.factory.get(
            '/api/probe/',
            HTTP_AUTHORIZATION='Token invalid-token-value',
        )
        response = _ProtectedProbeView.as_view()(request)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data['error']['code'], 'AUTHENTICATION_FAILED')

    def test_validation_error_uses_standard_error_format(self):
        request = self.factory.get('/api/probe-validation/')
        response = _ValidationErrorProbeView.as_view()(request)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data['error']['code'], 'VALIDATION_ERROR')
        self.assertIn('name', response.data['error']['details'])

    def test_custom_app_api_exception_supports_external_error_codes(self):
        request = self.factory.get('/api/probe-external/')
        response = _ExternalErrorProbeView.as_view()(request)
        self.assertEqual(response.status_code, status.HTTP_504_GATEWAY_TIMEOUT)
        self.assertEqual(response.data['error']['code'], 'EXTERNAL_API_TIMEOUT')
        self.assertEqual(response.data['error']['details']['source'], 'osv')

    def test_user_email_is_unique(self):
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                username='dup_email_user',
                email='tester@example.com',
                password='strong-password-123!',
            )

    def test_is_owner_and_is_project_owner_permissions(self):
        owner_request = SimpleNamespace(user=self.user, method='GET')
        other_request = SimpleNamespace(user=self.other_user, method='GET')

        project_obj = SimpleNamespace(owner_id=self.user.id)
        analysis_obj = SimpleNamespace(project=project_obj)

        self.assertTrue(IsOwner().has_object_permission(owner_request, None, project_obj))
        self.assertFalse(IsOwner().has_object_permission(other_request, None, project_obj))

        self.assertTrue(IsProjectOwner().has_object_permission(owner_request, None, project_obj))
        self.assertTrue(IsProjectOwner().has_object_permission(owner_request, None, analysis_obj))
        self.assertFalse(IsProjectOwner().has_object_permission(other_request, None, analysis_obj))
