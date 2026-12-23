"""닉네임과 글에 쓸 수 없는 심한 욕설. 정상 단어가 막히지 않게 짧게 두고, 겹치는 말은 앞뒤를 확인한다."""
import re

from django.core.exceptions import ValidationError

BANNED = re.compile(
    r'씨발|씨팔|ㅆㅂ|시발(?:놈|년|새끼)|개새끼|(?<![질발])병신(?![고청규])|지랄|좆|니애미|느금마|fuck',
    re.IGNORECASE,
)
MESSAGE = '욕설이 들어 있어 쓸 수 없습니다.'


def check_banned_words(value):
    if BANNED.search(value):
        raise ValidationError(MESSAGE)
