"""OSV 실시간 조회와 로컬 판정의 결합(ERD 6절 분석 절차 3~5). DB에 저장하지 않는다.

버전 지정 조회만 쓰면 판정할 수 없는 취약점이 빠지므로 패키지 단위 조회를 함께 보낸다.
조회에 실패하면 status가 success가 되지 않는다. 호출하는 쪽은 success가 아닌 빈 결과를
'취약점 없음'으로 표시하면 안 된다.
"""

from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import quote

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from packaging.utils import canonicalize_name

from packages.external import FAILED, TIMEOUT, ExternalAPIError, fetch_all, request_json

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
            records[key] = _Record(
                summary=vulnerability.summary, severity=vulnerability.severity,
                aliases=sorted(item.alias for item in vulnerability.aliases.all()),
                withdrawn=vulnerability.withdrawn_at is not None, affected=link.affected, raw=None,
            )
    return records


def _fetch_detail(osv_id, deadline):
    url = f'{settings.OSV_API_BASE_URL}/v1/vulns/{quote(osv_id, safe="")}'
    payload = request_json('GET', url, deadline=deadline)
    if payload.get('id') != osv_id or not isinstance(payload.get('affected') or [], list):
        raise ExternalAPIError(FAILED, 'unexpected response')
    return payload


def _record_for(name, raw):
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


def lookup(pins, deadline=None):
    """{(정규화 이름, 버전): OsvResult}. 버전은 정확히 고정된 유효한 값이어야 한다."""
    pins = list(dict.fromkeys(pins))
    if not pins:
        return {}
    targets = list(dict.fromkeys([(name, None) for name, _ in pins] + pins))
    found, errors = _query(targets, deadline)

    modified, wanted = {}, set()
    for (name, _), ids in found.items():
        modified.update(ids)
        wanted.update((name, osv_id) for osv_id in ids)
    records = _stored_records(wanted, modified)
    details = fetch_all(
        lambda osv_id: _fetch_detail(osv_id, deadline),
        sorted(osv_id for name, osv_id in wanted if (name, osv_id) not in records),
    )
    for name, osv_id in wanted - records.keys():
        detail = details[osv_id]
        if not isinstance(detail, ExternalAPIError):
            try:
                records[(name, osv_id)] = _record_for(name, detail)
            except (KeyError, TypeError, AttributeError):
                details[osv_id] = ExternalAPIError(FAILED, 'unexpected response')

    checked_at, results = timezone.now(), {}
    for name, version in pins:
        by_package, by_version = found[(name, None)], found[(name, version)]
        ids = sorted({**by_package, **by_version})
        query_errors = [errors[t] for t in ((name, None), (name, version)) if t in errors]
        reasons = query_errors + [
            details[osv_id].reason for osv_id in ids if (name, osv_id) not in records
        ]
        findings = [_finding(
            osv_id, version, modified[osv_id], records.get((name, osv_id)),
            by_api=osv_id in by_version, api_answered=(name, version) not in errors,
        ) for osv_id in ids]
        if not reasons:
            status = SUCCESS
        else:
            status = FAILED if len(query_errors) == 2 and not ids else PARTIAL
        results[(name, version)] = OsvResult(
            status=status,
            error_code='' if not reasons else 'osv_timeout' if TIMEOUT in reasons else 'osv_failed',
            findings=[finding for finding in findings if finding], checked_at=checked_at,
        )
    return results
