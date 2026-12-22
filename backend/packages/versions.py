"""PEP 440 버전 해석. 버전 비교는 DB 정렬이 아니라 항상 이 모듈을 거친다."""

from functools import lru_cache

from packaging.utils import canonicalize_version
from packaging.version import InvalidVersion, Version


@lru_cache(maxsize=200_000)
def parse_version(raw):
    """해석할 수 없으면 None. 임의로 고치거나 추정하지 않는다."""
    try:
        return Version(raw)
    except (InvalidVersion, TypeError):
        return None


def normalize_version(raw):
    """동등 버전 조회용 값('1.19.0' -> '1.19'). 해석할 수 없으면 빈 문자열.

    빈 문자열끼리는 같은 버전이 아니므로 비교에 사용하지 않는다.
    """
    return canonicalize_version(raw) if parse_version(raw) is not None else ''
