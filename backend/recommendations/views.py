# 하연주 담당 — 패키지 및 수정 후보 추천, AI Evidence 연동
from django.http import Http404
from django.shortcuts import get_object_or_404
from packaging.utils import canonicalize_name
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404
from analysis.requirements_parser import RequirementsFileError
from analysis.serializers import AnalysisCreateSerializer
from config.exceptions import AppAPIException
from packages.models import Package

from .pins import recommend_pins
from .replacements import can_recommend, recommend_replacement
from .services import alternatives


class AlternativesQuerySerializer(serializers.Serializer):
    project = serializers.IntegerField(required=False, min_value=1)


class AlternativesView(APIView):
    """용도가 비슷한 패키지 후보. project를 주면 그 프로젝트에서 함께 설치되는지도 계산한다."""

    def get(self, request, name):
        query = AlternativesQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        project_id = query.validated_data.get('project')
        project = get_project_or_404(request.user, project_id) if project_id else None
        package = Package.objects.filter(normalized_name=canonicalize_name(name)).first()
        if package is None:
            raise Http404
        return Response({
            'package': package.normalized_name, 'project': project_id,
            'alternatives': alternatives(package, project),
        })


class PinRequestSerializer(AnalysisCreateSerializer):
    """dependency_file을 생략하면 최신 파일을 쓴다. use_ai가 false이면 AI를 부르지 않는다."""

    use_ai = serializers.BooleanField(default=True)

    def validate(self, attrs):
        return {**super().validate(attrs), 'use_ai': attrs['use_ai']}


class PinRecommendationView(APIView):
    """버전을 지정하지 않은 패키지의 고정 버전 추천. 파일을 바꾸거나 새로 저장하지 않는다."""

    def post(self, request, project_id):
        project = get_project_or_404(request.user, project_id)
        serializer = PinRequestSerializer(data=request.data, project=project)
        serializer.is_valid(raise_exception=True)
        try:
            return Response(recommend_pins(request.user, project, **serializer.validated_data))
        except RequirementsFileError as exc:
            raise serializers.ValidationError({'dependency_file': [str(exc)]}) from None


class ReplacementView(APIView):
    """문제가 있는 추가 요청 대신 쓸 버전이나 패키지 하나. 요청을 바꾸거나 새로 저장하지 않는다."""

    def post(self, request, project_id, request_id):
        project = get_project_or_404(request.user, project_id)
        package_request = get_object_or_404(project.package_requests, pk=request_id)
        if not can_recommend(package_request):
            raise AppAPIException('통과한 요청이라 다른 버전을 찾지 않습니다.', code='NOT_NEEDED', status_code=409)
        return Response(recommend_replacement(request.user, package_request))
