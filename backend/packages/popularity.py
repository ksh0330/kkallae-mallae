"""인기 패키지와 한 글자만 다른 이름 찾기. 악성 여부를 판정하지 않고 확인을 권할 때만 쓴다."""

import gzip
import json
from functools import lru_cache

from django.conf import settings
from packaging.utils import canonicalize_name

from .models import Package

# 상위 15,000개 목록. 재배포 조건이 불명확해 저장소에 넣지 않으며 data/scripts/collect_targets.py가 받는다.
TOP_LIST = settings.REPO_ROOT / 'data' / 'raw' / 'top-pypi-packages.json.gz'
MIN_LENGTH = 4  # 더 짧은 이름은 우연히 비슷한 경우가 많다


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


def _one_edit_apart(left, right):
    if left == right or abs(len(left) - len(right)) > 1:
        return False
    if len(left) > len(right):
        left, right = right, left
    start = next((i for i, (a, b) in enumerate(zip(left, right)) if a != b), len(left))
    same_length = len(left) == len(right)
    return left[start + same_length:] == right[start + 1:]


def similar_popular_name(name):
    """name과 한 글자만 다른 인기 패키지 이름. 없거나 name 자체가 인기 패키지이면 빈 문자열."""
    name = canonicalize_name(name)
    popular = list(Package.objects.exclude(download_rank=None).order_by('download_rank').values_list(
        'normalized_name', flat=True))
    if len(name) < MIN_LENGTH or name in popular or name in _top_names():
        return ''
    return next((other for other in popular if _one_edit_apart(name, other)), '')
