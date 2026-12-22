"""PyPI JSON API 실시간 조회. DB에 저장하지 않는다."""

from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from packaging.utils import canonicalize_name

from .external import FAILED, ExternalAPIError, request_json
from .models import PackageVersion
from .versions import parse_version


@dataclass(frozen=True)
class Release:
    version: str
    released_at: datetime | None
    requires_python: str
    yanked_status: str
    yanked_reason: str
    has_wheel: bool


@dataclass(frozen=True)
class PypiProject:
    name: str
    normalized_name: str
    latest_version: str
    releases: dict
    source_url: str
    checked_at: datetime
    summary: str = ''
    keywords: str = ''
    classifiers: tuple = ()

    def find(self, version):
        """원문이 같은 릴리스, 없으면 PEP 440 동등 버전. 동등 버전이 여럿이면 배포 파일이 있는 쪽."""
        if version in self.releases:
            return self.releases[version]
        parsed = parse_version(version)
        if parsed is None:
            return None
        same = [r for raw, r in self.releases.items() if parse_version(raw) == parsed]
        empty = PackageVersion.YankedStatus.NO_FILES
        return min(same, key=lambda r: r.yanked_status == empty, default=None)


def _release(version, files):
    yanked = [f for f in files if f.get('yanked')]
    uploads = [parse_datetime(f['upload_time_iso_8601']) for f in files if f.get('upload_time_iso_8601')]
    pythons = {f['requires_python'] for f in files if f.get('requires_python')}
    status = PackageVersion.YankedStatus
    return Release(
        version=version,
        released_at=min(filter(None, uploads), default=None),
        # 파일마다 조건이 다르면 하나로 단정하지 않고 비워 둔다.
        requires_python=pythons.pop() if len(pythons) == 1 else '',
        yanked_status=str(
            status.NO_FILES if not files else status.ALL if len(yanked) == len(files)
            else status.PARTIAL if yanked else status.NONE
        ),
        yanked_reason=' / '.join(sorted({f['yanked_reason'] for f in yanked if f.get('yanked_reason')})),
        has_wheel=any(f.get('packagetype') == 'bdist_wheel' for f in files),
    )


def _text(value):
    return value if isinstance(value, str) else ''


def fetch_project(name, deadline=None):
    """PypiProject. PyPI에 없으면 None, 조회하지 못하면 ExternalAPIError."""
    name = canonicalize_name(name)
    url = f'{settings.PYPI_BASE_URL}/pypi/{quote(name, safe="")}/json'
    payload = request_json('GET', url, not_found_ok=True, deadline=deadline)
    if payload is None:
        return None
    try:
        return PypiProject(
            name=payload['info']['name'], normalized_name=name,
            latest_version=payload['info']['version'],
            releases={version: _release(version, files) for version, files in payload['releases'].items()},
            source_url=url, checked_at=timezone.now(),
            summary=_text(payload['info'].get('summary')), keywords=_text(payload['info'].get('keywords')),
            classifiers=tuple(item for item in payload['info'].get('classifiers') or [] if isinstance(item, str)),
        )
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ExternalAPIError(FAILED, 'unexpected response') from exc
