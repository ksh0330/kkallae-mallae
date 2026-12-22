# 하연주 담당 — 패키지 및 수정 후보 추천, AI Evidence 연동
from django.http import Http404
from packaging.utils import canonicalize_name
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404
from packages.models import Package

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
