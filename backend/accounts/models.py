from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """커스텀 사용자 모델 (이메일 필수 및 중복 불가)."""

    email = models.EmailField('email address', unique=True)
