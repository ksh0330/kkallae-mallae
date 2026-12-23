"""용도가 비슷한 패키지 찾기. 카탈로그의 설명, 키워드, Topic 분류를 TF-IDF로 비교한다.

점수는 설명이 얼마나 비슷한지만 나타낸다. 기능이 같거나 바로 바꿔 쓸 수 있다는 뜻이 아니다.
"""

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache

from django.db.models import Count, Max
from packaging.utils import canonicalize_name

from packages.models import Package, PackageDependency
from vulnerabilities.catalog import NONE_KNOWN, catalog_links, version_status

MIN_SCORE = 0.23
MIN_SHARED = 2  # 단어 하나나 분류만 겹치면 용도가 다른 경우가 많다
SUGGESTIONS = 3
KEYWORD_LENGTH = 300  # 키워드를 수백 개 넣은 패키지가 있다

STOPWORDS = frozenset(
    'an and any are as at be by can for from in into is it its of on or that the this to use used using with you your '
    'all more new python python3 py api fast simple easy high level performance pure modern lightweight powerful '
    'library package module implementation framework tool toolkit project client support based provide'.split())
# 거의 모든 패키지에 붙어 용도를 알려주지 않는 분류
GENERIC_TOPICS = frozenset({
    'Software Development', 'Software Development :: Libraries',
    'Software Development :: Libraries :: Python Modules', 'Utilities', 'Internet',
})


@dataclass(frozen=True)
class Match:
    name: str
    score: float
    shared: tuple  # 점수에 많이 기여한 순서


def _terms(name, described):
    """(단어, 단어와 분류)"""
    text = ' '.join((name, described.summary or '', (described.keywords or '')[:KEYWORD_LENGTH])).lower()
    terms = set()
    for word in re.findall(r'[a-z0-9]+', text):
        if len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
            word = word[:-1]
        if len(word) > 1 and word not in STOPWORDS:
            terms.add(word)
    topics = {item.removeprefix('Topic :: ') for item in described.classifiers or [] if item.startswith('Topic :: ')}
    return terms, terms | (topics - GENERIC_TOPICS)


def _repository(url):
    return (url or '').lower().rstrip('/').removesuffix('.git')


@lru_cache(maxsize=2)
def _index(_state):
    packages = list(Package.objects.only(
        'normalized_name', 'summary', 'keywords', 'classifiers', 'repository_url', 'download_rank'))
    terms = {package.normalized_name: _terms(package.normalized_name, package) for package in packages}
    requires = defaultdict(set)
    for owner, name in PackageDependency.objects.values_list('package_version__package__normalized_name', 'name'):
        requires[owner].add(name)
    counts = Counter(term for _, values in terms.values() for term in values)
    repositories = {package.normalized_name: _repository(package.repository_url) for package in packages}
    ranks = {package.normalized_name: package.download_rank or math.inf for package in packages}
    return terms, counts, repositories, requires, ranks


def _catalog():
    # 수집이나 수정이 있으면 새로 계산한다.
    state = Package.objects.aggregate(Count('pk'), Max('pk'), Max('collected_at'))
    return _index(tuple(state.values()))


def _is_extension(name, names):
    parts = name.split('-')
    return any('-'.join(parts[:size]) in names for size in range(1, len(parts)))


def find_similar(name, described=None):
    """점수가 높은 순서의 Match 목록.

    카탈로그에 없는 패키지는 described(summary, keywords, classifiers를 가진 객체)로 비교한다.
    """
    name = canonicalize_name(name)
    all_terms, counts, repositories, requires, ranks = _catalog()
    if described is None and name not in all_terms:
        return []
    words, own = all_terms.get(name) or _terms(name, described)

    def weight(term):
        return math.log((1 + len(all_terms)) / (1 + counts[term]))

    def norm(terms):
        return math.sqrt(sum(weight(term) ** 2 for term in terms))

    matches, length = [], norm(own)
    for other, (other_words, terms) in all_terms.items():
        shared = own & terms
        if other == name or len(shared) < MIN_SHARED or not words & other_words:
            continue
        same_repository = repositories.get(name) and repositories[name] == repositories[other]
        if same_repository or other in requires[name] or name in requires[other] or _is_extension(other, all_terms):
            continue
        size = length * norm(terms)
        score = round(sum(weight(term) ** 2 for term in shared) / size, 2) if size else 0
        if score >= MIN_SCORE:
            matches.append(Match(other, score, tuple(sorted(shared, key=lambda term: (-weight(term), term)))))
    return sorted(matches, key=lambda match: (-match.score, ranks[match.name], match.name))


def suggest(name, described=None):
    """추가 요청 판정에 넣는 후보. 최신 버전에 알려진 취약점이 없다고 확인된 것만 낸다."""
    matches = find_similar(name, described)
    packages = {p.normalized_name: p for p in Package.objects.filter(
        normalized_name__in=[match.name for match in matches])}
    links = catalog_links(packages.values())
    found = []
    for match in matches:
        package = packages[match.name]
        if version_status(package, package.latest_version, links[package.pk])[0] == NONE_KNOWN:
            found.append({'package': match.name, 'score': match.score})
    return found[:SUGGESTIONS]
