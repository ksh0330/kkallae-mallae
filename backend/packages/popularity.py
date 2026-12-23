"""인기 패키지와 한 글자만 다르거나 이웃한 두 글자가 변경된 이름 찾기. 악성 여부를 판정하지 않고 확인을 권할 때만 쓴다."""

import gzip
import json
from difflib import get_close_matches
from functools import lru_cache

from django.conf import settings
from django.db.models import F
from packaging.utils import canonicalize_name

from config.search import split_words

from .models import Package

# 상위 15,000개 목록. 재배포 조건이 불명확해 저장소에 넣지 않으며 data/scripts/collect_targets.py가 받는다.
TOP_LIST = settings.REPO_ROOT / 'data' / 'raw' / 'top-pypi-packages.json.gz'
MIN_LENGTH = 4  # 더 짧은 이름은 우연히 비슷한 경우가 많다
SIMILAR_RATIO = 0.85


@lru_cache(maxsize=2)
def _read_names(path, modified):
    rows = json.loads(gzip.decompress(path.read_bytes()))['body']['rows']
    return frozenset(canonicalize_name(row['project']) for row in rows)


def _top_names():
    """목록 파일이 없으면 빈 집합. 이때는 카탈로그에 있는 이름만 인기 패키지로 본다."""
    try:
        return _read_names(TOP_LIST, TOP_LIST.stat().st_mtime)
    except (OSError, ValueError, KeyError, TypeError):
        return frozenset()


def _one_typo_apart(left, right):
    """한 글자를 바꾸거나 넣거나 뺀 것, 또는 이웃한 두 글자의 순서를 바꾼 것이면 True."""
    if left == right or abs(len(left) - len(right)) > 1:
        return False
    if len(left) > len(right):
        left, right = right, left
    start = next((i for i, (a, b) in enumerate(zip(left, right)) if a != b), len(left))
    same_length = len(left) == len(right)
    if same_length and left[start:start + 2] == right[start:start + 2][::-1]:
        return left[start + 2:] == right[start + 2:]
    return left[start + same_length:] == right[start + 1:]


def similar_popular_name(name):
    """name과 오타 하나만큼 다른 인기 패키지 이름. 없거나 name 자체가 인기 패키지이면 빈 문자열."""
    name = canonicalize_name(name)
    popular = list(Package.objects.exclude(download_rank=None).order_by('download_rank').values_list(
        'normalized_name', flat=True))
    if len(name) < MIN_LENGTH or name in popular or name in _top_names():
        return ''
    return next((other for other in popular if _one_typo_apart(name, other)), '')


def suggest_package(text):
    """검색어와 철자가 가장 비슷한 카탈로그의 패키지 이름. 오타 하나 차이를 먼저, 그다음은 전체가 비슷한 것을 고른다."""
    typed = canonicalize_name('-'.join(split_words(text)))
    if len(typed) < MIN_LENGTH:
        return None
    names = dict(Package.objects.order_by(F('download_rank').asc(nulls_last=True), 'normalized_name').values_list(
        'normalized_name', 'name'))
    close = next((name for name in names if _one_typo_apart(typed, name)), None)
    close = close or next(iter(get_close_matches(typed, names, n=1, cutoff=SIMILAR_RATIO)), None)
    return names.get(close)
