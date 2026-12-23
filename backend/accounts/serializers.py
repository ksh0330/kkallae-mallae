from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import RegexValidator
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from accounts.validators import PASSWORD_RULES, USERNAME_RULES
from config.banned_words import check_banned_words

User = get_user_model()

# Django 기본 문구가 어색하거나 무엇을 고칠지 알기 어려운 것만 바꾼다.
_PASSWORD_MESSAGES = {
    'password_too_similar': '사용자명이나 이메일과 비슷한 비밀번호는 쓸 수 없습니다.',
    'password_too_common': '많이 쓰여 추측하기 쉬운 비밀번호입니다. 다른 비밀번호를 정해 주세요.',
}


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']
        read_only_fields = fields


def _find_password_problems(password, user):
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        return [_PASSWORD_MESSAGES.get(error.code, error.messages[0]) for error in exc.error_list]
    return []


class RegisterSerializer(serializers.ModelSerializer):
    # 비밀번호의 앞뒤 공백은 사용자가 입력한 그대로 둔다.
    password = serializers.CharField(
        write_only=True, max_length=PASSWORD_RULES['max_length'], trim_whitespace=False,
        error_messages={'max_length': '비밀번호는 {max_length}자 이하여야 합니다.'},
    )
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm']
        extra_kwargs = {
            'username': {
                **USERNAME_RULES,
                'error_messages': {
                    'min_length': '사용자명은 {min_length}자 이상이어야 합니다.',
                    'max_length': '사용자명은 {max_length}자 이하여야 합니다.',
                },
                'validators': [
                    RegexValidator(r'\A[\w.@+-]+\Z', '한글, 영문, 숫자와 . _ - @ + 기호만 쓸 수 있습니다.'),
                    UniqueValidator(User.objects.all(), message='이미 사용 중인 사용자명입니다.'),
                    check_banned_words,
                ],
            },
            # 자동으로 붙는 중복 검사 대신 validate_email의 문구를 쓴다.
            'email': {'validators': []},
        }

    def validate_email(self, value):
        # 소문자로 저장해 DB의 UNIQUE 제약도 대소문자 구분 없이 동작하게 한다.
        value = value.lower()
        if User.objects.filter(email__iexact=value).exclude(pk=self.instance and self.instance.pk).exists():
            raise serializers.ValidationError('이미 사용 중인 이메일입니다.', code='unique')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({'password_confirm': ['비밀번호가 일치하지 않습니다.']})
        problems = _find_password_problems(
            attrs['password'], User(username=attrs['username'], email=attrs['email']))
        if problems:
            raise serializers.ValidationError({'password': problems})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class AccountUpdateSerializer(RegisterSerializer):
    """내 사용자명과 이메일 수정. 가입할 때와 같은 규칙을 쓰고 비밀번호는 받지 않는다."""

    password = password_confirm = None

    class Meta(RegisterSerializer.Meta):
        fields = ['username', 'email']

    def validate(self, attrs):
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)
    new_password = serializers.CharField(
        write_only=True, max_length=PASSWORD_RULES['max_length'], trim_whitespace=False,
        error_messages={'max_length': '비밀번호는 {max_length}자 이하여야 합니다.'},
    )
    new_password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = self.context['request'].user
        if not user.check_password(attrs['current_password']):
            raise serializers.ValidationError(
                {'current_password': ['현재 비밀번호가 올바르지 않습니다.']}, code='wrong_password')
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': ['비밀번호가 일치하지 않습니다.']})
        if attrs['new_password'] == attrs['current_password']:
            raise serializers.ValidationError({'new_password': ['지금과 다른 비밀번호를 정해 주세요.']})
        problems = _find_password_problems(attrs['new_password'], user)
        if problems:
            raise serializers.ValidationError({'new_password': problems})
        return attrs


class LoginSerializer(serializers.Serializer):
    # 가입 규칙이 아니라 DB에 저장할 수 있는 길이만 확인해 기존 사용자를 막지 않는다.
    email = serializers.EmailField(max_length=254, required=False)
    # 로그인 화면이 이메일로 바뀔 때까지 사용자명도 받는다. 둘 다 오면 이메일을 쓴다.
    username = serializers.CharField(max_length=150, required=False)
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    def validate(self, attrs):
        if 'email' not in attrs and 'username' not in attrs:
            raise serializers.ValidationError({'email': ['이메일을 입력해 주세요.']}, code='required')
        return attrs
