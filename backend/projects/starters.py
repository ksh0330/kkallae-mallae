"""이름을 모를 때 고르는 용도별 패키지. 글은 starters.json에 있고 AI를 쓰지 않는다."""

import json
from functools import lru_cache
from pathlib import Path

from packages.catalog import attach_known, find_known


@lru_cache(maxsize=1)
def _load():
    data = json.loads((Path(__file__).parent / 'starters.json').read_text(encoding='utf-8'))
    for group in data['purposes']:
        group['packages'] = [{'name': name, 'reason': reason} for name, reason in group['packages']]
    return data


def package_names():
    """용도별 목록에 있는 모든 이름."""
    return sorted({item['name'] for group in _load()['purposes'] for item in group['packages']})


def starters():
    """카탈로그에 없는 패키지는 뺀 용도별 목록."""
    known = find_known(package_names())
    return {'purposes': [
        {**group, 'packages': attach_known(group['packages'], known)} for group in _load()['purposes']
    ]}
