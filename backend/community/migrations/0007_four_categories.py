from django.db import migrations, models

# 없앤 말머리의 글은 지우지 않고 가까운 말머리로 옮긴다.
MOVED = {'installed': 'info', 'workaround': 'info', 'failed': 'question'}


def move_posts(apps, schema_editor):
    posts = apps.get_model('community', 'Post').objects
    for old, new in MOVED.items():
        posts.filter(outcome=old).update(outcome=new)


class Migration(migrations.Migration):

    dependencies = [('community', '0006_board_categories_platforms')]

    operations = [
        migrations.RunPython(move_posts, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='post',
            name='outcome',
            field=models.CharField(
                blank=True, max_length=10,
                choices=[('question', '질문'), ('info', '정보'), ('conflict', '버전 충돌'), ('security', '취약점')],
            ),
        ),
    ]
