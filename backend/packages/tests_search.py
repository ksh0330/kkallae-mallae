from django.utils import timezone
from packaging.utils import canonicalize_name
from rest_framework.test import APITestCase

from .models import Package
from .purposes import PLAIN_NAMES


class PackageSearchTests(APITestCase):
    def add(self, name, summary='', keywords='', rank=None):
        Package.objects.create(
            name=name, normalized_name=name.lower(), summary=summary, keywords=keywords, download_rank=rank,
            source_url='https://example.com', collected_at=timezone.now())

    def names(self, q):
        response = self.client.get('/api/packages/', {'q': q})
        self.assertEqual(response.status_code, 200)
        return [item['normalized_name'] for item in response.json()['results']]

    def test_every_word_must_match_but_fields_may_differ(self):
        self.add('httpx', summary='The next generation HTTP client')
        self.add('aiohttp', summary='Async http framework', keywords='client')
        self.add('flask', summary='web client')
        self.assertEqual(self.names('client http'), ['aiohttp', 'httpx'])
        self.assertEqual(self.names('http nothing'), [])

    def test_words_forming_the_name_come_first(self):
        self.add('google-api', summary='auth', rank=1)
        self.add('google-auth', rank=9)
        self.assertEqual(self.names('google auth'), ['google-auth', 'google-api'])

    def test_relevance_is_name_then_keywords_then_summary(self):
        self.add('one', summary='about jwt', rank=1)
        self.add('two', keywords='jwt', rank=2)
        self.add('pyjwt', rank=3)
        self.assertEqual(self.names('jwt'), ['pyjwt', 'two', 'one'])

    def test_korean_purpose_finds_english_descriptions(self):
        self.add('ecdsa', summary='ECDSA cryptographic signature library')
        self.add('pillow', summary='Python Imaging Library')
        self.assertEqual(self.names('암호화'), ['ecdsa'])
        self.assertEqual(self.names('파이썬 암호화 라이브러리'), ['ecdsa'])
        self.assertEqual(self.names('이미지처리'), ['pillow'])
        self.assertEqual(self.names('없는용도'), [])
        self.add('structlog', summary='logging')
        self.assertEqual(self.names('로그'), ['structlog'])
        self.assertEqual(self.names('블로그'), [])

    def test_korean_one_line_description_is_searched(self):
        self.add('pyjwt', summary='JSON Web Token implementation in Python')
        self.add('tqdm', summary='Fast, Extensible Progress Meter')
        self.assertEqual(self.names('로그인 토큰'), ['pyjwt'])
        self.assertEqual(self.names('막대로'), ['tqdm'])
        self.assertEqual(self.names('로그'), [])  # '로그인'은 다른 말이다
        self.assertEqual(self.names('인 토큰'), [])  # 낱말 중간부터는 찾지 않는다

    def test_korean_descriptions_use_normalized_names(self):
        for name, summary in PLAIN_NAMES.items():
            self.assertEqual(name, canonicalize_name(name))
            self.assertTrue(summary.strip())

    def test_punctuation_alone_does_not_match_every_hyphenated_name(self):
        self.add('typing-extensions')
        self.assertEqual(self.names('.'), [])
        self.assertEqual(len(self.names('  ')), 1)
        self.assertEqual(self.names(' '.join(str(i) for i in range(5000))), [])
