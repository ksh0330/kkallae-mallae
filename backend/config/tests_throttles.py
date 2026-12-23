from django.contrib.auth import get_user_model
from django.core.cache import caches
from django.test import override_settings
from rest_framework.test import APITestCase


@override_settings(REQUEST_LIMITS_ENABLED=True)
class RequestLimitTests(APITestCase):
    def setUp(self):
        caches['limits'].clear()
        self.addCleanup(caches['limits'].clear)

    def _register(self, ip):
        return self.client.post('/api/accounts/register/', {}, format='json', REMOTE_ADDR=ip)

    def test_register_is_limited_per_address(self):
        for _ in range(10):
            self.assertEqual(self._register('10.0.0.1').status_code, 400)

        blocked = self._register('10.0.0.1')

        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.data['error']['code'], 'RATE_LIMITED')
        self.assertIn('Retry-After', blocked.headers)
        self.assertEqual(self._register('10.0.0.2').status_code, 400)

    @override_settings(CLIENT_ADDRESS_HEADER='HTTP_CF_CONNECTING_IP')
    def test_changing_proxy_addresses_do_not_reset_the_count(self):
        def register(edge):
            return self.client.post(
                '/api/accounts/register/', {}, format='json',
                HTTP_CF_CONNECTING_IP='10.0.0.4', HTTP_X_FORWARDED_FOR=f'10.0.0.4, 172.16.0.{edge}')

        for edge in range(10):
            self.assertEqual(register(edge).status_code, 400)

        self.assertEqual(register(10).status_code, 429)

    def test_posts_are_limited_per_user_and_reading_is_not_counted_as_writing(self):
        self.client.force_authenticate(get_user_model().objects.create_user(username='limit', password='x'))
        for _ in range(10):
            self.assertEqual(self.client.post('/api/community/posts/', {}, format='json').status_code, 400)

        self.assertEqual(self.client.post('/api/community/posts/', {}, format='json').status_code, 429)
        self.assertEqual(self.client.get('/api/community/posts/').status_code, 200)

    def test_health_check_is_never_limited(self):
        for _ in range(200):
            self.assertEqual(self.client.get('/api/health/').status_code, 200)

    @override_settings(REQUEST_LIMITS_ENABLED=False)
    def test_local_development_is_not_limited(self):
        for _ in range(12):
            self.assertEqual(self._register('10.0.0.3').status_code, 400)
