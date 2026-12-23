import hashlib
import json
from datetime import timedelta

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status

from config.exceptions import AppAPIException

from . import gms
from .models import AIExplanation
from .prompt import PROMPT_VERSION, InvalidExplanation, build_messages, parse_answer

Status = AIExplanation.Status
LIMIT_WINDOW = timedelta(hours=24)


def is_available():
    return settings.AI_EXPLANATION_ENABLED and gms.is_configured()


def _unavailable(code, message):
    return AppAPIException(message, code=code, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)


def _evidence_key(version, evidence):
    value = json.dumps([version, settings.GMS_MODEL.strip(), evidence], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _find_saved(key):
    return AIExplanation.objects.filter(evidence_key=key, status=Status.SUCCEEDED).first()


def _reserve(user, key, version, fallback):
    """호출 전에 행을 먼저 만들어 자리를 잡는다. 제한을 넘으면 행을 남기지 않는다."""
    now = timezone.now()
    # 서버가 중간에 종료되어 끝나지 않은 행이 같은 근거의 요청을 계속 막지 않게 한다.
    AIExplanation.objects.filter(
        evidence_key=key, status=Status.PENDING,
        created_at__lt=now - timedelta(seconds=settings.AI_EXPLANATION_TIMEOUT_SECONDS * 2 + 60),
    ).update(status=Status.FAILED, error_code='interrupted')
    try:
        with transaction.atomic():
            row = AIExplanation.objects.create(user=user, evidence_key=key, prompt_version=version)
            # 동시에 온 요청이 서로를 세지 못하고 제한을 넘지 않게 한 번에 하나씩 센다.
            # SQLite는 위의 INSERT가 이미 쓰기를 잠그고, 다른 DB는 이 행을 잠가 순서를 정한다.
            list(ContentType.objects.select_for_update().filter(app_label='explanations'))
            recent = AIExplanation.objects.filter(created_at__gt=now - LIMIT_WINDOW)
            if recent.filter(user=user).count() > settings.AI_EXPLANATION_USER_DAILY_LIMIT:
                raise _unavailable('AI_LIMIT_EXCEEDED', f'최근 24시간 동안 쓸 수 있는 AI 횟수를 모두 썼습니다. {fallback}')
            if recent.count() > settings.AI_EXPLANATION_DAILY_LIMIT:
                raise _unavailable('AI_LIMIT_EXCEEDED', f'지금은 AI 사용이 많아 더 요청할 수 없습니다. {fallback}')
    except IntegrityError:
        return None
    return row


def _finish(row, new_status, *, error_code='', content=None):
    row.status, row.error_code, row.content = new_status, error_code, content or {}
    # 너무 늦어 중단으로 처리된 행은 되살리지 않는다. 그사이 같은 근거의 새 요청이 있을 수 있다.
    AIExplanation.objects.filter(pk=row.pk, status=Status.PENDING).update(
        status=row.status, error_code=row.error_code, content=row.content,
    )


def usage(user):
    """최근 24시간 동안 이 계정이 AI를 쓴 횟수. 실패해도 세고, 서버가 다시 묻거나 저장된 답을 볼 때는 더 세지 않는다."""
    since, limit = timezone.now() - LIMIT_WINDOW, settings.AI_EXPLANATION_USER_DAILY_LIMIT
    recent = AIExplanation.objects.filter(created_at__gt=since)
    times = list(recent.filter(user=user).order_by('created_at').values_list('created_at', flat=True))
    next_at = None
    if times and limit > 0:
        # 한도를 다 썼으면 다시 쓸 수 있게 되는 시각, 아니면 횟수가 하나 돌아오는 시각
        next_at = times[max(0, len(times) - limit)] + LIMIT_WINDOW
    return {
        'enabled': is_available(), 'limit': limit, 'used': len(times), 'remaining': max(0, limit - len(times)),
        'next_at': next_at, 'is_service_full': recent.count() >= settings.AI_EXPLANATION_DAILY_LIMIT,
    }


def _ask(messages, parse):
    """검사를 통과한 답. 통과하지 못하면 한 번만 다시 묻는다. 호출이 실패하면 다시 묻지 않는다."""
    try:
        return parse(gms.complete(messages))
    except InvalidExplanation:
        return parse(gms.complete(messages))


def generate(user, evidence, *, version, messages, parse, subject, fallback):
    """AI의 답을 parse로 검사해 저장한 AIExplanation을 반환한다. 만들 수 없으면 503 예외를 낸다.

    subject는 오류 문구에 쓸 이름, fallback은 AI 없이 할 수 있는 일이다. 모든 AI 기능이 같은 횟수를 나눠 쓴다.
    """
    if not settings.AI_EXPLANATION_ENABLED:
        raise _unavailable('AI_DISABLED', '현재 사용하지 않는 기능입니다.')
    if not gms.is_configured():
        raise _unavailable('AI_NOT_CONFIGURED', f'{subject}을 사용할 수 없습니다.')

    key = _evidence_key(version, evidence)
    saved = _find_saved(key)
    if saved:
        return saved

    row = _reserve(user, key, version, fallback)
    if row is None:  # 같은 근거를 다른 요청이 처리하고 있거나 방금 끝냈다.
        saved = _find_saved(key)
        if saved:
            return saved
        raise _unavailable('AI_IN_PROGRESS', f'{subject}을 만드는 중입니다. 잠시 후 다시 눌러 주세요.')
    try:
        content = _ask(messages, parse)
    except gms.GMSError as exc:
        _finish(row, Status.FAILED, error_code=exc.code)
        if exc.code == 'timeout':
            raise _unavailable(
                'AI_TIMEOUT', f'AI 응답이 늦어 {subject}을 만들지 못했습니다. 잠시 후 다시 시도하세요.') from None
        raise _unavailable('AI_UNAVAILABLE', f'{subject}을 만들지 못했습니다. 잠시 후 다시 시도하세요.') from None
    except InvalidExplanation as exc:
        _finish(row, Status.FAILED, error_code=str(exc))
        raise _unavailable('AI_INVALID_RESPONSE', exc.message) from None
    except Exception:
        _finish(row, Status.FAILED, error_code='internal')
        raise
    _finish(row, Status.SUCCEEDED, content=content)
    return row


def explain(user, evidence):
    return generate(
        user, evidence, version=PROMPT_VERSION, messages=build_messages(evidence),
        parse=lambda answer: parse_answer(answer, evidence),
        subject='AI 설명', fallback='판정 결과는 그대로 볼 수 있습니다.',
    )
