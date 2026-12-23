from django.conf import settings
from django.http import Http404
from django.utils.decorators import method_decorator
from django.views.decorators.debug import sensitive_post_parameters
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from accounts.permissions import get_project_or_404
from config.exceptions import AppAPIException
from analysis.models import AnalysisRun
from projects.models import PackageRequest

from . import gms, own_key, providers
from .evidence import analysis_evidence, package_request_evidence
from .ideas import INTERESTS, recent_projects, suggest_packages, suggest_personal, suggest_projects
from .prompt import PROMPT_VERSION
from .services import ensure_enabled, explain, find_explanation, is_available, own_key_failure, usage
from .vulnerability_notes import vulnerability_notes

TARGETS = {
    'analysis': (AnalysisRun, analysis_evidence),
    'package_request': (PackageRequest, package_request_evidence),
}


class ExplanationRequestSerializer(serializers.Serializer):
    """근거는 받지 않는다. 대상의 id로 서버가 저장된 판정을 읽는다."""

    target = serializers.ChoiceField(choices=list(TARGETS))
    id = serializers.IntegerField(min_value=1, max_value=2**63 - 1)


class ExplanationView(APIView):
    def _target(self, request, data):
        serializer = ExplanationRequestSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        target, pk = serializer.validated_data['target'], serializer.validated_data['id']
        model, build_evidence = TARGETS[target]
        instance = model.objects.filter(pk=pk).first()
        if instance is None:
            raise Http404
        get_project_or_404(request.user, instance.project_id)
        return {'target': target, 'id': pk}, instance, build_evidence

    def _answer(self, asked, explanation):
        return {
            **asked, **explanation.content, 'created_at': explanation.created_at,
            'is_old_format': explanation.prompt_version != PROMPT_VERSION,
        }

    def get(self, request):
        """저장된 설명만 찾는다. AI를 부르지 않고, 없으면 explanation이 null이다."""
        asked, instance, build_evidence = self._target(request, request.query_params)
        saved = find_explanation(build_evidence(instance), build_evidence(instance, old=True))
        return Response({'explanation': self._answer(asked, saved) if saved else None})

    def post(self, request):
        asked, instance, build_evidence = self._target(request, request.data)
        notes = vulnerability_notes(asked['target'], instance)
        return Response(self._answer(asked, explain(request.user, build_evidence(instance), notes)))


class ExplanationStatusView(APIView):
    """화면에서 버튼을 보일지 정한다. 꺼진 이유나 모델 정보는 알리지 않는다.

    own_key_enabled는 본인 키가 있으면 쓸 수 있는지이다. 키는 이 요청에 오지 않으므로 화면이 키가 있는지 보고 정한다.
    """

    def get(self, request):
        return Response({'enabled': is_available(), 'own_key_enabled': settings.AI_EXPLANATION_ENABLED})


class UsageView(APIView):
    """내 계정의 AI 사용량. 모델 정보는 알리지 않는다."""

    def get(self, request):
        return Response(usage(request.user))


class KeyCheckThrottle(UserRateThrottle):
    scope = 'ai_key_check'
    rate = '10/min'


@method_decorator(sensitive_post_parameters(), name='dispatch')
class KeyCheckView(APIView):
    """헤더로 온 본인 키가 고른 모델에 닿는지 확인한다. 아무것도 저장하지 않는다."""

    throttle_classes = [KeyCheckThrottle]

    def post(self, request):
        ensure_enabled()
        own = own_key.current()
        if own is None:
            raise serializers.ValidationError({'key': ['확인할 키가 없습니다.']})
        try:
            providers.check(own)
        except gms.GMSError as exc:
            raise own_key_failure(own, exc.code) or AppAPIException(
                '키를 확인하지 못했습니다. 잠시 후 다시 시도하세요.', code='AI_UNAVAILABLE', status_code=503) from None
        return Response({'ok': True})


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


class PersonalIdeaRequestSerializer(serializers.Serializer):
    interests = serializers.ListField(
        child=serializers.ChoiceField(choices=INTERESTS), required=False, max_length=len(INTERESTS))


class PersonalIdeaView(APIView):
    """내 프로젝트나 고른 관심 분야에 맞는 새 프로젝트를 추천한다. 관심 분야는 계정에 저장하지 않는다."""

    def get(self, request):
        """무엇을 근거로 추천할지 알린다. AI를 부르지 않는다."""
        return Response({
            'projects': [project.name for project in recent_projects(request.user)], 'interests': INTERESTS})

    def post(self, request):
        serializer = PersonalIdeaRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ideas = suggest_personal(request.user, serializer.validated_data.get('interests'))
        if ideas is None:
            raise serializers.ValidationError({'interests': ['관심 분야를 하나 이상 골라 주세요.']})
        return Response({'ideas': ideas})


class PackageIdeaView(APIView):
    """추가할 기능을 적으면 패키지를 제안한다. 쓰려면 추가 요청을 올려 판정을 받아야 한다."""

    def post(self, request):
        serializer = PackageIdeaRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project_id = serializer.validated_data.get('project')
        project = get_project_or_404(request.user, project_id) if project_id else None
        return Response({'packages': suggest_packages(request.user, serializer.validated_data['text'], project)})
