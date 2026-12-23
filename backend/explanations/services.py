import hashlib
import json
import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import F, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import status

from config.exceptions import AppAPIException

from . import gms, own_key, providers
from .models import AIExplanation, OwnKeyUsage
from .prompt import OLD_PROMPT_VERSION, PREVIOUS_PROMPT_VERSION, PROMPT_VERSION, InvalidExplanation, build_messages, parse_answer, parse_text

logger = logging.getLogger(__name__)
Status = AIExplanation.Status
# 본인 키는 하루 한도가 없지만, 서버를 거쳐 가므로 짧은 시간에 몰아 부르지 못하게 한다.
OWN_KEY_WINDOW, OWN_KEY_LIMIT = timedelta(minutes=1), 10
OWN_KEY_DAYS = 7  # 화면에 보여 주는 본인 키 기록


def is_available():
    return settings.AI_EXPLANATION_ENABLED and (gms.is_configured() or own_key.current() is not None)


def ensure_enabled():
    """관리자가 AI 기능을 껐으면 본인 키로도 외부에 요청하지 않는다."""
    if not settings.AI_EXPLANATION_ENABLED:
        raise _unavailable('AI_DISABLED', '지금은 AI 기능이 꺼져 있습니다.')


def _unavailable(code, message):
    return AppAPIException(message, code=code, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)


def _evidence_key(version, evidence, model):
    value = json.dumps([version, model, evidence], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _model(own=None):
    return f'{own.provider}/{own.model}' if own else settings.GMS_MODEL.strip()


def _find_saved(key):
    return AIExplanation.objects.filter(evidence_key=key, status=Status.SUCCEEDED).first()


def _day_start(moment):
    """횟수를 세기 시작하는 0시. TIME_ZONE(Asia/Seoul) 기준이다."""
    return timezone.localtime(moment).replace(hour=0, minute=0, second=0, microsecond=0)


def _reserve(user, key, version, fallback, own=None):
    """호출 전에 행을 먼저 만들어 자리를 잡는다. 제한을 넘으면 행을 남기지 않는다."""
    now = timezone.now()
    # 서버가 중간에 종료되어 끝나지 않은 행이 같은 근거의 요청을 계속 막지 않게 한다.
    AIExplanation.objects.filter(
        evidence_key=key, status=Status.PENDING,
        created_at__lt=now - timedelta(seconds=settings.AI_EXPLANATION_TIMEOUT_SECONDS * 2 + 60),
    ).update(status=Status.FAILED, error_code='interrupted')
    try:
        with transaction.atomic():
            row = AIExplanation.objects.create(
                user=user, evidence_key=key, prompt_version=version, own_key=own is not None)
            # 동시에 온 요청이 서로를 세지 못하고 제한을 넘지 않게 한 번에 하나씩 센다.
            # SQLite는 위의 INSERT가 이미 쓰기를 잠그고, 다른 DB는 이 행을 잠가 순서를 정한다.
            list(ContentType.objects.select_for_update().filter(app_label='explanations'))
            if own:
                burst = AIExplanation.objects.filter(user=user, own_key=True, created_at__gt=now - OWN_KEY_WINDOW)
                if burst.count() > OWN_KEY_LIMIT:
                    raise _unavailable('AI_TOO_FAST', '짧은 시간에 AI를 너무 많이 불렀습니다. 1분 뒤에 다시 시도하세요.')
                return row
            # 0시를 넘기는 순간에도 이 행이 속한 날의 횟수를 센다.
            today = AIExplanation.objects.filter(created_at__gte=_day_start(row.created_at), own_key=False)
            if today.filter(user=user).count() > settings.AI_EXPLANATION_USER_DAILY_LIMIT:
                raise _unavailable('AI_LIMIT_EXCEEDED', f'오늘 쓸 수 있는 AI 횟수를 모두 썼습니다. 매일 0시에 초기화됩니다. {fallback}')
            if today.count() > settings.AI_EXPLANATION_DAILY_LIMIT:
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


def _record_own_call(user, own, tokens):
    """본인 키로 회사에 보낸 한 번을 오늘 기록에 더한다. 기록하지 못해도 받은 답은 버리지 않는다."""
    today = timezone.localdate()
    try:
        with transaction.atomic():
            row, _ = OwnKeyUsage.objects.get_or_create(user=user, date=today, provider=own.provider, model=own.model)
            added = {'tokens': Coalesce(F('tokens'), 0) + tokens} if tokens is not None else {}
            OwnKeyUsage.objects.filter(pk=row.pk).update(requests=F('requests') + 1, **added)
    except DatabaseError as exc:
        logger.error('본인 키 사용 기록을 저장하지 못했습니다: %s', type(exc).__name__)


def own_key_usage(user):
    """오늘의 합과 최근 7일의 기록. 토큰 수를 알려 준 응답이 없으면 tokens는 null이다."""
    today = timezone.localdate()
    rows = OwnKeyUsage.objects.filter(user=user)
    total = rows.filter(date=today).aggregate(requests=Sum('requests'), tokens=Sum('tokens'))
    return {
        'requests_today': total['requests'] or 0,
        'tokens_today': total['tokens'] if total['requests'] else 0,
        'days': list(rows.filter(date__gt=today - timedelta(days=OWN_KEY_DAYS), date__lte=today).values(
            'date', 'provider', 'model', 'requests', 'tokens')),
    }


def usage(user):
    """오늘 0시부터 이 계정이 AI를 쓴 횟수. 실패해도 세고, 서버가 다시 묻거나 저장된 답을 볼 때는 더 세지 않는다."""
    since, limit = _day_start(timezone.now()), settings.AI_EXPLANATION_USER_DAILY_LIMIT
    resets_at = since + timedelta(days=1)
    today = AIExplanation.objects.filter(created_at__gte=since, own_key=False)
    used = today.filter(user=user).count()
    return {
        'enabled': is_available(), 'own_key_enabled': settings.AI_EXPLANATION_ENABLED,
        'limit': limit, 'used': used, 'remaining': max(0, limit - used), 'resets_at': resets_at,
        # 쓴 횟수가 돌아오는 시각. 쓴 것이 없으면 null
        'next_at': resets_at if used and limit > 0 else None,
        'is_service_full': today.count() >= settings.AI_EXPLANATION_DAILY_LIMIT,
        'own_key': own_key_usage(user),
    }


def _call(user, own, messages):
    if not own:
        return gms.complete(messages)
    tokens = []
    try:
        return providers.complete(own, messages, tokens.append)
    finally:
        _record_own_call(user, own, tokens[0] if tokens else None)


def _ask(user, messages, parse, own, rescue=None):
    """검사를 통과한 답. 통과하지 못하면 한 번만 다시 묻는다. 첫 호출이 실패하면 다시 묻지 않는다.

    다시 물어도 안 되면 rescue로 받은 답을 다르게 읽어 보고, 그것도 안 되면 실패로 끝낸다.
    """
    answers = []

    def attempt():
        answers.append(_call(user, own, messages))
        return parse(answers[-1])

    try:
        return attempt()
    except InvalidExplanation:
        pass
    try:
        return attempt()
    except (InvalidExplanation, gms.GMSError):
        for answer in reversed(answers) if rescue else []:
            try:
                return rescue(answer)
            except InvalidExplanation:
                continue
        raise


def own_key_failure(own, code):
    """본인 키의 호출 실패를 사용자가 고칠 수 있는 말로 바꾼다. 알 수 없으면 None."""
    name = providers.PROVIDERS[own.provider].name
    known = {
        'auth': ('AI_KEY_INVALID', f'{name} 키가 올바르지 않거나 쓸 권한이 없습니다. 내 정보에서 키를 확인해 주세요.'),
        'quota': ('AI_KEY_LIMIT', f'{name} 키의 사용 한도나 잔액이 부족합니다. 잠시 후 다시 시도하거나 {name}의 결제 설정을 확인해 주세요.'),
        'model': ('AI_KEY_MODEL', f'이 키로는 고른 모델을 쓸 수 없습니다. 내 정보에서 다른 모델을 골라 주세요.'),
        'timeout': ('AI_TIMEOUT', f'{name}의 응답이 늦습니다. 잠시 후 다시 시도하거나 더 빠른 모델을 골라 주세요.'),
        'connection': ('AI_UNAVAILABLE', f'{name}에 연결하지 못했습니다. 잠시 후 다시 시도하세요.'),
    }
    return _unavailable(*known[code]) if code in known else None


def generate(user, evidence, *, version, messages, parse, subject, fallback, rescue=None):
    """AI의 답을 parse로 검사해 저장한 AIExplanation을 반환한다. 만들 수 없으면 503 예외를 낸다.

    subject는 오류 문구에 쓸 이름, fallback은 AI 없이 할 수 있는 일이다. 모든 AI 기능이 같은 횟수를 나눠 쓴다.
    """
    ensure_enabled()
    own = own_key.current()
    if not own and not gms.is_configured():
        raise _unavailable('AI_NOT_CONFIGURED', f'{subject}을 사용할 수 없습니다.')

    key = _evidence_key(version, evidence, _model(own))
    saved = _find_saved(key)
    if saved:
        return saved

    row = _reserve(user, key, version, fallback, own)
    if row is None:  # 같은 근거를 다른 요청이 처리하고 있거나 방금 끝냈다.
        saved = _find_saved(key)
        if saved:
            return saved
        raise _unavailable('AI_IN_PROGRESS', f'{subject}을 만드는 중입니다. 잠시 후 다시 눌러 주세요.')
    try:
        content = _ask(user, messages, parse, own, rescue)
    except gms.GMSError as exc:
        _finish(row, Status.FAILED, error_code=exc.code)
        if own and (failure := own_key_failure(own, exc.code)):
            raise failure from None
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


def explain(user, evidence, notes=None):
    return generate(
        user, evidence, version=PROMPT_VERSION, messages=build_messages(evidence, notes),
        parse=lambda answer: parse_answer(answer, evidence, notes),
        rescue=lambda answer: parse_text(answer, evidence), subject='AI 설명', fallback='판정 결과는 그대로 볼 수 있습니다.',
    )


def find_explanation(evidence, old_evidence):
    """같은 근거로 이미 만든 설명. AI를 부르지 않고 횟수도 세지 않는다. 없으면 None.

    새 형식을 먼저, 그다음 GMS로 만든 것을 먼저 고른다. 근거가 같으면 누가 어느 키로 만들었는지와 관계없이 쓸 수 있다.
    """
    models = [_model(), *(f'{name}/{model}' for name, provider in providers.PROVIDERS.items() for model in provider.models)]
    keys = [
        _evidence_key(version, data, model)
        for version, data in (
            (PROMPT_VERSION, evidence), (PREVIOUS_PROMPT_VERSION, evidence), (OLD_PROMPT_VERSION, old_evidence))
        for model in models]
    saved = AIExplanation.objects.filter(evidence_key__in=keys, status=Status.SUCCEEDED)
    return min(saved, key=lambda row: keys.index(row.evidence_key), default=None)
