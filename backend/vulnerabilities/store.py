"""실시간으로 받은 OSV 레코드를 카탈로그에 추가하거나 갱신한다(ERD 7절 갱신 규칙)."""

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from packaging.utils import canonicalize_name

from packages.models import Package

from .grouping import regroup
from .judgement import fixed_versions
from .models import PackageVulnerability, Vulnerability, VulnerabilityAlias
from .osv import record_for


def _source_url(osv_id):
    return f'https://api.osv.dev/v1/vulns/{osv_id}'


def _moment(value):
    return parse_datetime(value) if value else None


def _save(finding, packages):
    raw, extra = finding.raw, finding.raw.get('database_specific') or {}
    record, _ = Vulnerability.objects.update_or_create(osv_id=finding.osv_id, defaults={
        'record_type': finding.record_type, 'summary': finding.summary, 'details': raw.get('details') or '',
        'severity': finding.severity if finding.severity in Vulnerability.Severity.values else '',
        'cvss': raw.get('severity') or [], 'cwe_ids': extra.get('cwe_ids') or [],
        'references': raw.get('references') or [], 'published_at': _moment(raw.get('published')),
        'modified_at': finding.modified_at, 'withdrawn_at': _moment(raw.get('withdrawn')),
        'source_url': _source_url(finding.osv_id), 'collected_at': timezone.now(),
    })
    aliases = set(finding.aliases)
    record.aliases.exclude(alias__in=aliases).delete()
    VulnerabilityAlias.objects.bulk_create(
        [VulnerabilityAlias(vulnerability=record, alias=alias) for alias in sorted(aliases)],
        ignore_conflicts=True,
    )
    names = {
        canonicalize_name(item['package']['name']) for item in raw.get('affected') or []
        if (item.get('package') or {}).get('ecosystem') == 'PyPI' and item['package'].get('name')
    }
    linked = {packages[name]: record_for(name, raw).affected for name in names if name in packages}
    record.package_links.exclude(package_id__in=linked).delete()
    for package_id, affected in linked.items():
        PackageVulnerability.objects.update_or_create(
            package_id=package_id, vulnerability=record,
            defaults={'affected': affected, 'fixed_versions': fixed_versions(affected)},
        )


@transaction.atomic
def store_findings(findings):
    """findings의 레코드가 모두 Vulnerability에 있게 한다. 상세를 받지 못했으면 ID만 남긴다."""
    findings = {finding.osv_id: finding for finding in findings}
    stored = dict(Vulnerability.objects.filter(pk__in=findings).values_list('osv_id', 'modified_at'))
    packages = dict(Package.objects.values_list('normalized_name', 'pk'))
    changed = False
    for osv_id, finding in findings.items():
        if finding.raw is not None:
            # 이미 저장된 값보다 오래된 응답은 무시한다.
            if osv_id not in stored or stored[osv_id] <= finding.modified_at:
                _save(finding, packages)
                changed = True
        elif osv_id not in stored:
            Vulnerability.objects.create(
                osv_id=osv_id, record_type=finding.record_type, alias_group_id=osv_id,
                modified_at=finding.modified_at, source_url=_source_url(osv_id), collected_at=timezone.now(),
            )
    if changed:
        regroup()
