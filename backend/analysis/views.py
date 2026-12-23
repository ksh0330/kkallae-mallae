from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404
from projects.serializers import DependencyFileSerializer

from .models import AnalysisRun
from .plan_file import apply_to_files, plan_versions
from .serializers import AnalysisCreateSerializer, AnalysisDetailSerializer, AnalysisListSerializer, ApplySerializer
from .services import run_analysis

DETAIL = AnalysisRun.objects.select_related('project').prefetch_related('items__findings')


class ProjectAnalysisListView(APIView):
    """프로젝트의 분석 이력(최신순)과 새 분석 실행. 분석은 동기로 실행한다."""

    def get(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        runs = project.analysis_runs.prefetch_related('items')
        return Response(AnalysisListSerializer(runs, many=True).data)

    def post(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        serializer = AnalysisCreateSerializer(data=request.data, project=project)
        serializer.is_valid(raise_exception=True)
        run = run_analysis(project, serializer.validated_data['dependency_file'])
        return Response(AnalysisDetailSerializer(DETAIL.get(pk=run.pk)).data, status=status.HTTP_201_CREATED)


class AnalysisDetailView(APIView):
    def get(self, request, analysis_id):
        run = get_object_or_404(DETAIL.all(), pk=analysis_id)
        get_project_or_404(request.user, run.project_id)
        return Response(AnalysisDetailSerializer(run).data)


class AnalysisApplyView(APIView):
    """고른 버전을 분석한 파일 모두에 적용해 새 파일로 저장한다. 업로드처럼 팀원 모두 할 수 있고, 분석은 따로 실행한다."""

    def post(self, request, analysis_id):
        run = get_object_or_404(AnalysisRun, pk=analysis_id)
        get_project_or_404(request.user, run.project_id)
        serializer = ApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        files = apply_to_files(run, values.get('versions') or plan_versions(run, values['strategy']))
        return Response(
            {'files': DependencyFileSerializer(files.files, many=True, context={'files': files}).data}, status=status.HTTP_201_CREATED)
