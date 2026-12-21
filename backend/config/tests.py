from rest_framework import status
from rest_framework.test import APITestCase


class HealthCheckAPITest(APITestCase):
    def test_health_endpoint_returns_ok(self):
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
