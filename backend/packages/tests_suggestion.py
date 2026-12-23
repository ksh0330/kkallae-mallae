from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Package


class PackageSuggestionTests(APITestCase):
    def setUp(self):
        for rank, name in enumerate(['requests', 'scikit-learn', 'Django', 'six', 'beautifulsoup4'], 1):
            self.add(name, download_rank=rank)

    def add(self, name, **values):
        Package.objects.create(
            name=name, normalized_name=name.lower(), source_url='https://example.com',
            collected_at=timezone.now(), **values)

    def suggestion(self, q=None):
        response = self.client.get('/api/packages/', {} if q is None else {'q': q})
        self.assertEqual(response.status_code, 200)
        return response.json()['suggestion']

    def test_typo_suggests_the_real_package(self):
        for typo, name in [
            ('reqeusts', 'requests'), ('Reqests ', 'requests'), ('djnago', 'Django'), ('scikitlearn', 'scikit-learn'),
            ('scikit lern', 'scikit-learn'), ('beatifulsoup', 'beautifulsoup4'),
        ]:
            with self.subTest(typo=typo):
                self.assertEqual(self.suggestion(typo), name)

    def test_no_suggestion_when_something_was_found_or_nothing_is_close(self):
        for q in [None, '', 'requests', 'request', 'siz', 'asdfgh', '없는용도', '...', 'x' * 5000]:
            with self.subTest(q=q):
                self.assertIsNone(self.suggestion(q))

    def test_more_popular_package_wins(self):
        self.add('requestz', download_rank=9)
        self.assertEqual(self.suggestion('requestx'), 'requests')

    def test_successful_search_does_not_look_for_similar_names(self):
        with self.assertNumQueries(3):  # 개수, 목록, 취약점
            self.suggestion('requests')
