from django.db import migrations

NAMES = [(f'fixture-example-{number}', f'예시사용자{number}') for number in (1, 2)]


def _rename(apps, pairs):
    User = apps.get_model('accounts', 'User')
    for before, after, email in pairs:
        # 이미 그 이름을 쓰는 사람이 있으면 바꾸지 않는다.
        if not User.objects.filter(username=after).exists():
            User.objects.filter(username=before, email=email).update(username=after)


def forward(apps, schema_editor):
    """이미 적재한 예시 글의 작성자 이름만 바꾼다. 이메일이 예시 계정과 다르면 다른 사람의 계정이다."""
    _rename(apps, [(old, new, f'{old}@example.com') for old, new in NAMES])


def backward(apps, schema_editor):
    _rename(apps, [(new, old, f'{old}@example.com') for old, new in NAMES])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_alter_user_email'),
        ('community', '0002_postview'),
    ]

    operations = [migrations.RunPython(forward, backward)]
