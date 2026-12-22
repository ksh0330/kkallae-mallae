from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    # 비밀번호의 앞뒤 공백은 사용자가 입력한 그대로 둔다.
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password_confirm']
        # 자동으로 붙는 중복 검사 대신 validate_email의 문구를 쓴다.
        extra_kwargs = {'email': {'validators': []}}

    def validate_email(self, value):
        # 소문자로 저장해 DB의 UNIQUE 제약도 대소문자 구분 없이 동작하게 한다.
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('이미 사용 중인 이메일입니다.', code='unique')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError({'password_confirm': ['비밀번호가 일치하지 않습니다.']})
        user = User(username=attrs['username'], email=attrs['email'])
        try:
            validate_password(attrs['password'], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': exc.messages}) from exc
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)
