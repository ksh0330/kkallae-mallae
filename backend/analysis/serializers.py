from collections import Counter

from rest_framework import serializers

from projects.models import DependencyFile
from vulnerabilities.grouping import group_ids

from .comparison import compare
from .models import AnalysisItem, AnalysisRun, Finding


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


class AnalysisItemSerializer(serializers.ModelSerializer):
    findings = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisItem
        fields = [
            'id', 'line_number', 'raw_line', 'package_name', 'normalized_name', 'specifier',
            'environment_marker', 'pinned_version', 'input_status', 'query_status', 'security_status',
            'error_code', 'checked_at', 'findings',
        ]

    def get_findings(self, item):
        findings = sorted(item.findings.all(), key=lambda finding: finding.vulnerability_id)
        # 같은 취약점이 GHSA와 PYSEC에 따로 등록되므로 별칭으로 묶어 표시한다.
        groups = group_ids(
            [finding.vulnerability_id for finding in findings],
            [(f.vulnerability_id, alias) for f in findings for alias in f.evidence.get('aliases', [])],
        )
        return FindingSerializer(findings, many=True, context={'groups': groups}).data


class AnalysisListSerializer(serializers.ModelSerializer):
    summary = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisRun
        fields = [
            'id', 'status', 'error_code', 'dependency_file', 'previous_run', 'environment', 'summary',
            'created_at', 'completed_at',
        ]

    def get_summary(self, run):
        counts = Counter(item.security_status for item in run.items.all())
        return {
            'items': sum(counts.values()),
            **{status: counts[status] for status in (
                'affected', 'unknown', 'not_evaluated', 'no_known_vulnerabilities')},
        }


class AnalysisDetailSerializer(AnalysisListSerializer):
    project = serializers.SerializerMethodField()
    items = AnalysisItemSerializer(many=True)
    comparison = serializers.SerializerMethodField()

    class Meta(AnalysisListSerializer.Meta):
        fields = [*AnalysisListSerializer.Meta.fields, 'project', 'judgement_version', 'plans', 'unpinned', 'items', 'comparison']

    def get_comparison(self, run):
        return compare(run)

    def get_project(self, run):
        return {'id': run.project_id, 'name': run.project.name}
