"""가입할 때 정하는 사용자명과 비밀번호의 규칙.

길이와 조합 수는 signup_rules.json에서만 바꾼다. 가입 화면(signupRules.js)도 같은 파일을 읽는다.
로그인에는 적용하지 않으므로 규칙을 바꿔도 이미 가입한 사용자는 그대로 로그인할 수 있다.
"""

import json
import re
from pathlib import Path

from django.core.exceptions import ValidationError

SIGNUP_RULES = json.loads(Path(__file__).with_name('signup_rules.json').read_text(encoding='utf-8'))
USERNAME_RULES = SIGNUP_RULES['username']
PASSWORD_RULES = SIGNUP_RULES['password']

# 그 밖의 글자(한글, 공백 등)는 쓸 수 있지만 조합 수에는 넣지 않는다.
_KINDS = [re.compile(pattern) for pattern in (r'[A-Za-z]', r'[0-9]', r'[!-/:-@\[-`{-~]')]


class PasswordRuleValidator:
    """최소 길이와 영문·숫자·특수문자 조합을 확인한다. AUTH_PASSWORD_VALIDATORS에 등록한다."""

    def validate(self, password, user=None):
        problems = []
        if len(password) < PASSWORD_RULES['min_length']:
            problems.append(ValidationError(
                f'비밀번호는 {PASSWORD_RULES["min_length"]}자 이상이어야 합니다.', code='password_too_short',
            ))
        if sum(bool(kind.search(password)) for kind in _KINDS) < PASSWORD_RULES['min_kinds']:
            problems.append(ValidationError(
                f'영문, 숫자, 특수문자 중 {PASSWORD_RULES["min_kinds"]}가지 이상을 섞어 주세요.',
                code='password_too_simple',
            ))
        if problems:
            raise ValidationError(problems)

    def get_help_text(self):
        return (
            f'{PASSWORD_RULES["min_length"]}자 이상, '
            f'영문, 숫자, 특수문자 중 {PASSWORD_RULES["min_kinds"]}가지 이상을 섞어야 합니다.'
        )
