"""OSV 실시간 조회와 로컬 판정의 결합(ERD 6절 분석 절차 3~5). DB에 저장하지 않는다.

버전 지정 조회만 쓰면 판정할 수 없는 취약점이 빠지므로 패키지 단위 조회를 함께 보낸다.
조회에 실패하면 status가 success가 되지 않는다. 호출하는 쪽은 success가 아닌 빈 결과를
'취약점 없음'으로 표시하면 안 된다. 패키지 단위 조회에 실패하면 저장된 자료로 판정하고 그 자료를 확인한
시각을 stored_checked_at에 담는다. 이때도 status는 success가 되지 않는다.
"""

from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import quote

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from packaging.utils import canonicalize_name

from packages.external import FAILED, TIMEOUT, ExternalAPIError, fetch_all, request_json
from packages.models import Package

from .judgement import AFFECTED, NOT_AFFECTED, UNKNOWN, Judgement, fixed_versions, judge
from .models import PackageVulnerability, Vulnerability

BATCH = 500  # querybatch 한도는 1,000건
MAX_PAGES = 50

SUCCESS = 'success'
PARTIAL = 'partial'

DETAIL_UNAVAILABLE = 'detail_unavailable'
VERSION_QUERY = 'osv_version_query'


@dataclass(frozen=True)
class Finding:
    osv_id: str
    judgement: str  # affected / unknown
    record_type: str
    modified_at: datetime
    summary: str = ''
    severity: str = ''  # 빈 값은 미확인
    aliases: list = field(default_factory=list)
    affected: list = field(default_factory=list)
    fixed_versions: list = field(default_factory=list)
    matched_by: list = field(default_factory=list)
    unevaluated: list = field(default_factory=list)
    api_local_mismatch: bool = False
    raw: dict | None = None  # 새로 받은 OSV 원문. DB 값을 썼거나 받지 못했으면 None


@dataclass(frozen=True)
class OsvResult:
    status: str  # success / partial / failed
    error_code: str
    findings: list
    checked_at: datetime
    stored_checked_at: datetime | None = None  # 저장된 자료를 대신 썼으면 그 자료를 확인한 시각


@dataclass(frozen=True)
class _Record:
    summary: str
    severity: str
    aliases: list
    withdrawn: bool
    affected: list
    raw: dict | None


def _read_page(payload, expected):
    """[({osv_id: modified}, next_page_token)]. 구조가 다르면 실패로 처리한다."""
    try:
        results = payload['results']
        if len(results) != expected:
            raise ValueError
        pages = []
        for result in results:
            result = result or {}
            ids = {vuln['id']: parse_datetime(vuln['modified']) for vuln in result.get('vulns') or []}
            if None in ids.values():
                raise ValueError
            pages.append((ids, result.get('next_page_token')))
        return pages
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ExternalAPIError(FAILED, 'unexpected response') from exc


def _query(targets, deadline):
    """({대상: {osv_id: modified}}, {대상: 실패 이유}). 대상은 (이름, 버전 또는 None).

    뒤쪽 페이지에서 실패하면 앞에서 찾은 ID는 남기고 실패도 함께 기록한다.
    """
    found, errors = {target: {} for target in targets}, {}
    url = f'{settings.OSV_API_BASE_URL}/v1/querybatch'
    for start in range(0, len(targets), BATCH):
        pending = [(target, None) for target in targets[start:start + BATCH]]
        for _ in range(MAX_PAGES):
            queries = [{
                'package': {'ecosystem': 'PyPI', 'name': name},
                **({'version': version} if version is not None else {}),
                **({'page_token': token} if token else {}),
            } for (name, version), token in pending]
            try:
                pages = _read_page(
                    request_json('POST', url, body={'queries': queries}, deadline=deadline), len(pending))
            except ExternalAPIError as exc:
                errors.update({target: exc.reason for target, _ in pending})
                pending = []
                break
            following = []
            for (target, _), (ids, token) in zip(pending, pages):
                found[target].update(ids)
                if token:
                    following.append((target, token))
            pending = following
            if not pending:
                break
        errors.update({target: FAILED for target, _ in pending})
    return found, errors


def _record_from(link):
    vulnerability = link.vulnerability
    return _Record(
        summary=vulnerability.summary, severity=vulnerability.severity,
        aliases=sorted(item.alias for item in vulnerability.aliases.all()),
        withdrawn=vulnerability.withdrawn_at is not None, affected=link.affected, raw=None,
    )


def _stored_records(wanted, modified):
    """수정 시각이 API와 같은 DB 레코드. wanted: {(이름, osv_id)}"""
    links = PackageVulnerability.objects.filter(
        package__normalized_name__in={name for name, _ in wanted},
        vulnerability_id__in={osv_id for _, osv_id in wanted},
    ).select_related('package', 'vulnerability').prefetch_related('vulnerability__aliases')
    records = {}
    for link in links:
        vulnerability, key = link.vulnerability, (link.package.normalized_name, link.vulnerability_id)
        # 적재한 데이터는 초 단위로 저장되어 있어 소수점 아래는 비교하지 않는다.
        same = vulnerability.modified_at.replace(microsecond=0) == modified[key[1]].replace(microsecond=0)
        if key in wanted and same:
            records[key] = _record_from(link)
    return records


def _fetch_detail(osv_id, deadline):
    url = f'{settings.OSV_API_BASE_URL}/v1/vulns/{quote(osv_id, safe="")}'
    payload = request_json('GET', url, deadline=deadline)
    if payload.get('id') != osv_id or not isinstance(payload.get('affected') or [], list):
        raise ExternalAPIError(FAILED, 'unexpected response')
    return payload


def record_for(name, raw):
    return _Record(
        summary=raw.get('summary') or '',
        severity=(raw.get('database_specific') or {}).get('severity') or '',
        aliases=sorted(raw.get('aliases') or []),
        withdrawn=bool(raw.get('withdrawn')),
        affected=[
            item for item in raw.get('affected') or []
            if (item.get('package') or {}).get('ecosystem') == 'PyPI'
            and canonicalize_name(item['package'].get('name') or '') == name
        ],
        raw=raw,
    )


def _finding(osv_id, version, modified_at, record, by_api, api_answered):
    """영향이 없으면 None. by_api: OSV가 버전 지정 조회로 이 레코드를 돌려줬는지."""
    kinds = Vulnerability.RecordType
    common = {
        'osv_id': osv_id, 'modified_at': modified_at,
        'record_type': str(kinds.MALICIOUS_PACKAGE if osv_id.startswith('MAL-') else kinds.VULNERABILITY),
    }
    if record is None:
        local = Judgement(UNKNOWN, [], [DETAIL_UNAVAILABLE])
    elif record.withdrawn:
        return None
    else:
        local = judge(record.affected, version)
        common.update(
            summary=record.summary, severity=record.severity, aliases=record.aliases,
            affected=record.affected, fixed_versions=fixed_versions(record.affected), raw=record.raw,
        )
    if local.status == NOT_AFFECTED and not by_api:
        return None
    return Finding(
        judgement=AFFECTED if by_api else local.status,
        matched_by=local.matched_by + ([VERSION_QUERY] if by_api else []),
        unevaluated=local.unevaluated,
        api_local_mismatch=(
            record is not None and api_answered and by_api != (local.status == AFFECTED)
            and not (local.status == UNKNOWN and not by_api)
        ),
        **common,
    )


@dataclass(frozen=True)
class Advisories:
    """한 패키지에 등록된 모든 권고. 조회하지 않은 다른 버전도 같은 근거로 판정한다."""

    complete: bool  # False이면 빠진 권고가 있을 수 있다
    records: dict  # {osv_id: _Record 또는 받지 못한 상세는 None}
    stored_checked_at: datetime | None = None  # 저장된 자료를 대신 썼으면 그 자료를 확인한 시각

    def judge(self, version):
        """(영향이 있는 osv_id 목록, 판정할 수 없는 osv_id 목록)"""
        affected, unknown = [], []
        for osv_id, record in self.records.items():
            if record is not None and record.withdrawn:
                continue
            status = UNKNOWN if record is None else judge(record.affected, version).status
            if status == AFFECTED:
                affected.append(osv_id)
            elif status == UNKNOWN:
                unknown.append(osv_id)
        return affected, unknown


class Source:
    """분석 한 번 동안 쓰는 OSV 조회. 이미 받은 답과 실패는 다시 요청하지 않는다."""

    def __init__(self, deadline=None):
        self.deadline = deadline
        self._found, self._errors = {}, {}  # 대상(이름, 버전 또는 None) 기준
        self._modified, self._details = {}, {}  # osv_id 기준
        self._records = {}  # (이름, osv_id) 기준. 받지 못했으면 None
        self._stored = {}  # {이름: 저장된 자료를 확인한 시각}. 조회하지 못해 대신 쓴 패키지만

    def _load(self, targets):
        targets = [target for target in dict.fromkeys(targets) if target not in self._found]
        if not targets:
            return
        found, errors = _query(targets, self.deadline)
        self._found.update(found)
        self._errors.update(errors)
        self._use_stored([name for name, version in errors if version is None])
        wanted = set()
        for (name, _), ids in found.items():
            self._modified.update(ids)
            wanted.update((name, osv_id) for osv_id in ids)
        wanted -= self._records.keys()
        if not wanted:
            return
        self._records.update(_stored_records(wanted, self._modified))
        missing = wanted - self._records.keys()
        self._details.update(fetch_all(
            lambda osv_id: _fetch_detail(osv_id, self.deadline),
            sorted({osv_id for _, osv_id in missing} - self._details.keys()),
        ))
        for name, osv_id in missing:
            detail, record = self._details[osv_id], None
            if not isinstance(detail, ExternalAPIError):
                try:
                    record = record_for(name, detail)
                except (KeyError, TypeError, AttributeError):
                    self._details[osv_id] = ExternalAPIError(FAILED, 'unexpected response')
            self._records[(name, osv_id)] = record

    def _use_stored(self, names):
        """조회하지 못한 패키지는 저장된 자료로 채운다. 실패 기록은 그대로 두어 '취약점 없음'이 되지 않게 한다."""
        if not names:
            return
        self._stored.update(Package.objects.filter(
            normalized_name__in=names, osv_checked_at__isnull=False,
            osv_status__in=[Package.OsvStatus.FOUND, Package.OsvStatus.NONE_KNOWN],
        ).values_list('normalized_name', 'osv_checked_at'))
        for link in PackageVulnerability.objects.filter(
            package__normalized_name__in=[name for name in names if name in self._stored],
            vulnerability__withdrawn_at=None,
        ).select_related('package', 'vulnerability').prefetch_related('vulnerability__aliases'):
            name, osv_id = link.package.normalized_name, link.vulnerability_id
            if osv_id not in self._found[(name, None)]:  # 앞쪽 페이지에서 받은 것은 새 자료를 쓴다
                self._found[(name, None)][osv_id] = link.vulnerability.modified_at
                self._records[(name, osv_id)] = _record_from(link)

    def advisories(self, names):
        """{이름: Advisories}"""
        self._load([(name, None) for name in names])
        result = {}
        for name in names:
            records = {osv_id: self._records[(name, osv_id)] for osv_id in sorted(self._found[(name, None)])}
            complete = (name, None) not in self._errors and None not in records.values()
            result[name] = Advisories(complete, records, self._stored.get(name))
        return result

    def load_details(self, osv_ids):
        """목록 조회에 나오지 않은 레코드의 원문도 받는다(철회됐는지 확인할 때)."""
        self._details.update(fetch_all(
            lambda osv_id: _fetch_detail(osv_id, self.deadline), sorted(set(osv_ids) - self._details.keys())))

    def checked_packages(self):
        """{이름: Advisories}. 이번에 등록된 권고를 빠짐없이 확인한 패키지만."""
        names = [name for name, version in self._found if version is None]
        return {name: found for name, found in self.advisories(names).items() if found.complete}

    def raw_records(self):
        """{osv_id: 이번에 새로 받은 OSV 원문}"""
        return {
            osv_id: raw for osv_id, raw in self._details.items() if not isinstance(raw, ExternalAPIError)}

    def lookup(self, pins):
        """{(정규화 이름, 버전): OsvResult}. 버전은 정확히 고정된 유효한 값이어야 한다."""
        pins = list(dict.fromkeys(pins))
        self._load([(name, None) for name, _ in pins] + pins)
        checked_at = timezone.now()
        return {pin: self._result(*pin, checked_at) for pin in pins}

    def _result(self, name, version, checked_at):
        by_package, by_version = self._found[(name, None)], self._found[(name, version)]
        ids = sorted({**by_package, **by_version})
        query_errors = [self._errors[t] for t in ((name, None), (name, version)) if t in self._errors]
        reasons = query_errors + [
            self._details[osv_id].reason for osv_id in ids if self._records[(name, osv_id)] is None
        ]
        findings = [_finding(
            osv_id, version, self._modified[osv_id], self._records[(name, osv_id)],
            by_api=osv_id in by_version, api_answered=(name, version) not in self._errors,
        ) for osv_id in ids]
        if not reasons:
            status = SUCCESS
        else:
            status = FAILED if len(query_errors) == 2 and not ids else PARTIAL
        return OsvResult(
            status=status,
            error_code='' if not reasons else 'osv_timeout' if TIMEOUT in reasons else 'osv_failed',
            findings=[finding for finding in findings if finding], checked_at=checked_at,
            stored_checked_at=self._stored.get(name),
        )


def lookup(pins, deadline=None):
    return Source(deadline).lookup(pins)
