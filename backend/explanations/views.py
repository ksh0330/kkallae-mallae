from django.http import Http404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404
from analysis.models import AnalysisRun
from projects.models import PackageRequest

from .evidence import analysis_evidence, package_request_evidence
from .ideas import suggest_packages, suggest_projects
from .services import explain, is_available, usage

TARGETS = {
    'analysis': (AnalysisRun, analysis_evidence),
    'package_request': (PackageRequest, package_request_evidence),
}


class ExplanationRequestSerializer(serializers.Serializer):
    """근거는 받지 않는다. 대상의 id로 서버가 저장된 판정을 읽는다."""

    target = serializers.ChoiceField(choices=list(TARGETS))
    id = serializers.IntegerField(min_value=1, max_value=2**63 - 1)


class ExplanationView(APIView):
    def post(self, request):
        serializer = ExplanationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target, pk = serializer.validated_data['target'], serializer.validated_data['id']
        model, build_evidence = TARGETS[target]
        instance = model.objects.filter(pk=pk).first()
        if instance is None:
            raise Http404
        get_project_or_404(request.user, instance.project_id)
        explanation = explain(request.user, build_evidence(instance))
        return Response({
            'target': target, 'id': pk, **explanation.content, 'created_at': explanation.created_at,
        })


class ExplanationStatusView(APIView):
    """화면에서 버튼을 보일지 정한다. 꺼진 이유나 모델 정보는 알리지 않는다."""

    def get(self, request):
        return Response({'enabled': is_available()})


class UsageView(APIView):
    """내 계정의 AI 사용량. 모델 정보는 알리지 않는다."""

    def get(self, request):
        return Response(usage(request.user))


class IdeaRequestSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=500, min_length=2)


class PackageIdeaRequestSerializer(IdeaRequestSerializer):
    project = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False, allow_null=True)


class ProjectIdeaView(APIView):
    """만들 서비스를 적으면 이름, 설명, 기능, 패키지를 제안한다. 아무것도 저장하거나 추가하지 않는다."""

    def post(self, request):
        serializer = IdeaRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({'ideas': suggest_projects(request.user, serializer.validated_data['text'])})


class PackageIdeaView(APIView):
    """추가할 기능을 적으면 패키지를 제안한다. 쓰려면 추가 요청을 올려 판정을 받아야 한다."""

    def post(self, request):
        serializer = PackageIdeaRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project_id = serializer.validated_data.get('project')
        project = get_project_or_404(request.user, project_id) if project_id else None
        return Response({'packages': suggest_packages(request.user, serializer.validated_data['text'], project)})
