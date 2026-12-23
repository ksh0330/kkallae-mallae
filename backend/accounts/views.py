from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts import login_limit
from accounts.serializers import LoginSerializer, RegisterSerializer, UserSerializer
from config.exceptions import AppAPIException


def _auth_payload(user):
    token, _ = Token.objects.get_or_create(user=user)
    return {'token': token.key, 'user': UserSerializer(user).data}


def _username_for_email(email):
    # 가입할 때는 소문자로 저장하지만 createsuperuser와 관리자 화면은 입력한 대문자를 남긴다.
    # 대소문자만 다른 계정이 둘 이상이면 입력과 똑같이 저장된 계정을 고른다.
    users = get_user_model().objects.filter(email__iexact=email)
    user = min(users, key=lambda user: user.email != email, default=None)
    # 없는 이메일이면 빈 사용자명으로 인증해, 가입된 이메일과 응답 시간이 다르지 않게 한다.
    return user.username if user else ''


class RegisterView(APIView):
    # 만료된 토큰 헤더가 남아 있어도 가입할 수 있게 인증을 시도하지 않는다.
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                payload = _auth_payload(serializer.save())
        except IntegrityError as exc:
            # 검증과 저장 사이에 같은 이름이나 이메일이 먼저 등록된 경우
            raise AppAPIException(
                '이미 사용 중인 사용자명 또는 이메일입니다.',
                code='VALIDATION_ERROR',
                status_code=status.HTTP_400_BAD_REQUEST,
            ) from exc
        return Response(payload, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        login_id = data.get('email') or data['username']
        login_limit.check(request, login_id)
        username = _username_for_email(login_id) if 'email' in data else login_id
        # 비활성 계정도 None이 된다. 계정 존재 여부를 알 수 없도록 같은 오류를 준다.
        user = authenticate(request, username=username, password=data['password'])
        if user is None:
            login_limit.record_failure(request, login_id)
            raise AppAPIException(
                f'{"이메일" if "email" in data else "사용자명"} 또는 비밀번호가 올바르지 않습니다.',
                code='INVALID_CREDENTIALS',
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        login_limit.reset(request, login_id)
        return Response(_auth_payload(user))


class LogoutView(APIView):
    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)
