import re
from collections import Counter

from packaging.utils import canonicalize_name
from rest_framework import serializers

from packages.versions import parse_version
from projects.files import FileSet, current_file_set
from projects.models import DependencyFile
from vulnerabilities.grouping import group_ids

from .comparison import compare
from .environment import is_environment_changed
from .models import AnalysisItem, AnalysisRun, Finding
from .plan_file import plan_files, run_files
from .requirements_parser import MAX_VERSION
from .resolver import KEEP_MAJOR, RESOLVE_ALL
from .recommendation import recommend_plan
from .transitive import finding_groups, transitive_rows

_NAME = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?')


class AnalysisCreateSerializer(serializers.Serializer):
    """dependency_file을 생략하거나 지금 첫 파일을 고르면 지금 쓰는 파일을 모두, 지난 파일을 고르면 그 파일만 분석한다."""

    dependency_file = serializers.PrimaryKeyRelatedField(queryset=DependencyFile.objects.none(), required=False)

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['dependency_file'].queryset = project.dependency_files.all()
        self.project = project

    def validate(self, attrs):
        file, current = attrs.get('dependency_file'), current_file_set(self.project)
        if file is None and current is None:
            raise serializers.ValidationError({'dependency_file': ['분석할 의존성 파일을 먼저 업로드하세요.']})
        is_current = file is None or (current is not None and file == current.primary)
        return {'dependency_file': current if is_current else FileSet([file])}


class ApplySerializer(serializers.Serializer):
    """두 가지 안 중 하나(strategy)나 고른 버전(versions)을 적용한다."""

    strategy = serializers.ChoiceField(choices=[KEEP_MAJOR, RESOLVE_ALL], required=False)
    versions = serializers.DictField(child=serializers.CharField(max_length=MAX_VERSION), required=False, allow_empty=False)

    def validate_versions(self, values):
        versions = {}
        for name, version in values.items():
            if not _NAME.fullmatch(name) or parse_version(version) is None:
                raise serializers.ValidationError('{"패키지 이름": "버전"}으로 입력하세요. 예: {"flask": "3.1.2"}')
            versions[canonicalize_name(name)] = version
        return versions

    def validate(self, attrs):
        if len(attrs) != 1:
            raise serializers.ValidationError({'strategy': ['strategy와 versions 중 하나만 보내세요.']})
        return attrs


class FindingSerializer(serializers.ModelSerializer):
    """과거 분석이 바뀌지 않도록 카탈로그가 아니라 분석 당시 evidence로 구성한다."""

    osv_id = serializers.CharField(source='vulnerability_id')
    group_id = serializers.SerializerMethodField()
    summary = serializers.CharField(source='evidence.summary', default='')
    aliases = serializers.ListField(source='evidence.aliases', default=list)
    fixed_versions = serializers.ListField(source='evidence.fixed_versions', default=list)
    unevaluated_reasons = serializers.ListField(source='evidence.unevaluated_reasons', default=list)
    references = serializers.ListField(source='evidence.references', default=list)

    class Meta:
        model = Finding
        fields = [
            'id', 'osv_id', 'group_id', 'judgement', 'severity', 'summary', 'aliases', 'fixed_versions',
            'unevaluated_reasons', 'references', 'response_status',
        ]

    def get_group_id(self, finding):
        return self.context['groups'].get(finding.vulnerability_id, finding.vulnerability_id)


def _finding_groups(findings):
    """{osv_id: 그룹 ID}. 같은 취약점이 GHSA와 PYSEC에 따로 등록되므로 별칭으로 묶는다."""
    return group_ids(
        [finding.vulnerability_id for finding in findings],
        [(f.vulnerability_id, alias) for f in findings for alias in f.evidence.get('aliases', [])])


def run_groups(run):
    """{패키지: {osv_id: 그룹 ID}}. 파일에 적은 패키지와 지금 함께 설치되는 패키지에서 찾은 취약점만 안다."""
    return {
        **{entry['package']: finding_groups(entry) for entry in transitive_rows(run)},
        **{item.normalized_name: _finding_groups(item.findings.all()) for item in run.items.all()},
    }


def transitive_counts(run, names):
    """파일에 없지만 함께 설치되는 패키지의 결과별 개수. names는 파일에 적은 패키지이다."""
    found = {}
    for entry in transitive_rows(run):
        if entry['package'] not in names:
            found.setdefault(entry['package'], set()).add(entry['security_status'])
    return {'affected': sum('affected' in statuses for statuses in found.values())}


def item_source(run, line_number):
    """그 줄을 적은 파일 {dependency_file, name, line_number}. line_number는 그 파일에서의 줄 번호이다."""
    file = next((file for file in reversed(run.files) if file['first_line'] <= line_number), None)
    if file is None:  # 파일 목록을 기록하기 전의 분석
        name = run.dependency_file.display_name if run.dependency_file else ''
        return {'dependency_file': run.dependency_file_id, 'name': name, 'line_number': line_number}
    return {
        'dependency_file': file['dependency_file'], 'name': file['name'],
        'line_number': line_number - file['first_line'] + 1}


class AnalysisItemSerializer(serializers.ModelSerializer):
    findings = serializers.SerializerMethodField()
    source = serializers.SerializerMethodField(help_text='이 줄을 적은 파일')

    class Meta:
        model = AnalysisItem
        fields = [
            'id', 'line_number', 'raw_line', 'package_name', 'normalized_name', 'specifier',
            'environment_marker', 'pinned_version', 'input_status', 'query_status', 'security_status',
            'error_code', 'checked_at', 'stored_checked_at', 'findings', 'source',
        ]

    def get_source(self, item):
        return item_source(self.context['run'], item.line_number)

    def get_findings(self, item):
        findings = sorted(item.findings.all(), key=lambda finding: finding.vulnerability_id)
        return FindingSerializer(findings, many=True, context={'groups': _finding_groups(findings)}).data


def package_items(run):
    """패키지마다 한 줄. 같은 패키지를 여러 줄에 적었으면 가장 주의할 줄을 남긴다."""
    lines = {}
    for entry in run.unpinned:
        lines.setdefault(entry['line_number'], set()).add(entry['security_status'])
    order = ('affected', 'unknown', 'not_evaluated', 'unpinned', 'no_known_vulnerabilities')

    def rank(item):
        found = lines.get(item.line_number)
        if not found:
            return order.index(item.security_status)
        return order.index(next((status for status in order if status in found), 'unpinned'))

    chosen = {}
    for item in run.items.all():
        if item.normalized_name not in chosen or rank(item) < rank(chosen[item.normalized_name]):
            chosen[item.normalized_name] = item
    return list(chosen.values())


def unpinned_counts(run, numbers=None):
    """버전을 지정하지 않은 줄의 결과별 개수. 환경마다 버전이 달라 결과가 여럿이면 가장 주의할 것 하나로 센다.

    이 줄들은 summary의 not_evaluated에도 들어 있다.
    """
    lines = {}
    for entry in run.unpinned:
        if numbers is None or entry['line_number'] in numbers:
            lines.setdefault(entry['line_number'], set()).add(entry['security_status'])
    order = ('affected', 'unknown', 'no_known_vulnerabilities')
    counts = Counter(next(status for status in order if status in found) for found in lines.values())
    return {status: counts[status] for status in order}


class AnalysisListSerializer(serializers.ModelSerializer):
    summary = serializers.SerializerMethodField()
    is_environment_changed = serializers.SerializerMethodField(
        help_text='이 분석 뒤에 프로젝트의 Python 버전이나 운영체제가 변경되었는지')

    class Meta:
        model = AnalysisRun
        fields = [
            'id', 'status', 'error_code', 'dependency_file', 'previous_run', 'environment', 'summary',
            'created_at', 'completed_at', 'is_environment_changed',
        ]

    def get_is_environment_changed(self, run):
        return is_environment_changed(run)

    def get_summary(self, run):
        items = package_items(run)
        counts = Counter(item.security_status for item in items)
        return {
            'items': sum(counts.values()),
            **{status: counts[status] for status in (
                'affected', 'unknown', 'not_evaluated', 'no_known_vulnerabilities')},
            'unpinned': unpinned_counts(run, {item.line_number for item in items}),
            # 위의 개수는 파일에 적은 패키지만 센다.
            'transitive': transitive_counts(run, {item.normalized_name for item in items}),
        }


class AnalysisDetailSerializer(AnalysisListSerializer):
    project = serializers.SerializerMethodField()
    items = serializers.SerializerMethodField()
    files = serializers.SerializerMethodField(help_text='함께 분석한 파일')
    comparison = serializers.SerializerMethodField()
    recommendation = serializers.SerializerMethodField()
    plan_files = serializers.SerializerMethodField()
    source_file = serializers.SerializerMethodField()
    transitive = serializers.SerializerMethodField(
        help_text='파일에 없지만 함께 설치되는 패키지 중 취약점이 있거나 확인하지 못한 것')

    class Meta(AnalysisListSerializer.Meta):
        fields = [
            *AnalysisListSerializer.Meta.fields, 'project', 'judgement_version', 'plans', 'unpinned', 'items', 'comparison',
            'recommendation', 'plan_files', 'source_file', 'files', 'conflicts', 'transitive']

    def get_items(self, run):
        return AnalysisItemSerializer(run.items.all(), many=True, context={'run': run}).data

    def get_comparison(self, run):
        return compare(run)

    def get_transitive(self, run):
        results = []
        for entry in transitive_rows(run):
            if entry['security_status'] not in ('affected', 'unknown'):
                continue
            groups = finding_groups(entry)
            results.append({
                **{key: entry[key] for key in ('package', 'version', 'security_status', 'evidence_ids')},
                'findings': [
                    {**finding, 'group_id': groups.get(finding['osv_id'], finding['osv_id']), 'judgement': 'affected'}
                    for finding in entry['findings']
                ],
            })
        return results

    def get_recommendation(self, run):
        return recommend_plan(run.plans, run_groups(run))

    def get_plan_files(self, run):
        return plan_files(run_files(run), run.plans)

    def get_source_file(self, run):
        file = run.dependency_file
        # 여러 파일을 함께 분석했으면 모든 파일에서 읽지 못한 항목이다.
        return {'format': file.format, 'unread': FileSet(run_files(run)).unread} if file else None

    def get_files(self, run):
        return [
            {'dependency_file': file.pk, 'name': file.display_name, 'format': file.format}
            for file in run_files(run) if file.pk]

    def get_project(self, run):
        return {'id': run.project_id, 'name': run.project.name}
