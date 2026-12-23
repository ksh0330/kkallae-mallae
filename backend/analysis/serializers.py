from collections import Counter

from rest_framework import serializers

from projects.models import DependencyFile
from vulnerabilities.grouping import group_ids

from .comparison import compare
from .environment import is_environment_changed
from .models import AnalysisItem, AnalysisRun, Finding
from .plan_file import plan_files
from .recommendation import recommend_plan


class AnalysisCreateSerializer(serializers.Serializer):
    """dependency_file을 생략하면 프로젝트의 최신 파일을 분석한다."""

    dependency_file = serializers.PrimaryKeyRelatedField(queryset=DependencyFile.objects.none(), required=False)

    def __init__(self, *args, project, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['dependency_file'].queryset = project.dependency_files.all()
        self.project = project

    def validate(self, attrs):
        file = attrs.get('dependency_file') or self.project.dependency_files.first()
        if file is None:
            raise serializers.ValidationError({'dependency_file': ['분석할 의존성 파일을 먼저 업로드하세요.']})
        return {'dependency_file': file}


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
    """{패키지: {osv_id: 그룹 ID}}. 파일에 적은 패키지에서 찾은 취약점만 안다."""
    return {item.normalized_name: _finding_groups(item.findings.all()) for item in run.items.all()}


class AnalysisItemSerializer(serializers.ModelSerializer):
    findings = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisItem
        fields = [
            'id', 'line_number', 'raw_line', 'package_name', 'normalized_name', 'specifier',
            'environment_marker', 'pinned_version', 'input_status', 'query_status', 'security_status',
            'error_code', 'checked_at', 'stored_checked_at', 'findings',
        ]

    def get_findings(self, item):
        findings = sorted(item.findings.all(), key=lambda finding: finding.vulnerability_id)
        return FindingSerializer(findings, many=True, context={'groups': _finding_groups(findings)}).data


def unpinned_counts(run):
    """버전을 고정하지 않은 줄의 결과별 개수. 환경마다 버전이 달라 결과가 여럿이면 가장 주의할 것 하나로 센다.

    이 줄들은 summary의 not_evaluated에도 들어 있다.
    """
    lines = {}
    for entry in run.unpinned:
        lines.setdefault(entry['line_number'], set()).add(entry['security_status'])
    order = ('affected', 'unknown', 'no_known_vulnerabilities')
    counts = Counter(next(status for status in order if status in found) for found in lines.values())
    return {status: counts[status] for status in order}


class AnalysisListSerializer(serializers.ModelSerializer):
    summary = serializers.SerializerMethodField()
    is_environment_changed = serializers.SerializerMethodField(
        help_text='이 분석 뒤에 프로젝트의 Python 버전이나 운영체제가 바뀌었는지')

    class Meta:
        model = AnalysisRun
        fields = [
            'id', 'status', 'error_code', 'dependency_file', 'previous_run', 'environment', 'summary',
            'created_at', 'completed_at', 'is_environment_changed',
        ]

    def get_is_environment_changed(self, run):
        return is_environment_changed(run)

    def get_summary(self, run):
        counts = Counter(item.security_status for item in run.items.all())
        return {
            'items': sum(counts.values()),
            **{status: counts[status] for status in (
                'affected', 'unknown', 'not_evaluated', 'no_known_vulnerabilities')},
            'unpinned': unpinned_counts(run),
        }


class AnalysisDetailSerializer(AnalysisListSerializer):
    project = serializers.SerializerMethodField()
    items = AnalysisItemSerializer(many=True)
    comparison = serializers.SerializerMethodField()
    recommendation = serializers.SerializerMethodField()
    plan_files = serializers.SerializerMethodField()
    source_file = serializers.SerializerMethodField()

    class Meta(AnalysisListSerializer.Meta):
        fields = [
            *AnalysisListSerializer.Meta.fields, 'project', 'judgement_version', 'plans', 'unpinned', 'items', 'comparison',
            'recommendation', 'plan_files', 'source_file']

    def get_comparison(self, run):
        return compare(run)

    def get_recommendation(self, run):
        return recommend_plan(run.plans, run_groups(run))

    def get_plan_files(self, run):
        return plan_files(run.snapshot_content, run.plans)

    def get_source_file(self, run):
        file = run.dependency_file
        return {'format': file.format, 'unread': file.unread} if file else None

    def get_project(self, run):
        return {'id': run.project_id, 'name': run.project.name}
