from datetime import datetime, timezone

from django.db import migrations

# (작성자 이메일, 예전 제목, 예전 내용, 새 제목, 새 내용)
POSTS = [
    (
        'fixture-example-1@example.com',
        '[예시] urllib3 1.20은 requests와 함께 설치할 수 있나요?',
        '예시 데이터입니다. 실제 사용자의 설치 후기가 아닙니다.\n\nDjango==5.2와 requests==2.31.0이 있는 프로젝트에 urllib3==1.20을 추가 요청하면 "확인 필요" 판정이 나옵니다. 2026-12-22에 Python 3.11.9 기준으로 확인했을 때 Windows, macOS, Linux 모두 함께 설치되는 버전 조합이 없었습니다.\n\n직접 설치해 본 결과가 아니라 조합 계산 결과입니다.',
        '[예시] requests가 있는 프로젝트에 urllib3 1.20을 고정하면 왜 같이 설치가 안 되나요?',
        '예전 코드에 맞추려고 requirements.txt에 urllib3==1.20을 추가하려고 합니다. 이미 requests==2.31.0을 쓰고 있어요.\n\n추가 요청을 올려 보니 Python 3.11.9 기준으로 Windows, macOS, Linux 모두 같이 설치되는 버전이 없다고 나옵니다. 둘 다 PyPI에 있는 버전인데 왜 안 되는 건가요? requests와 urllib3 중에 무엇을 바꿔야 할까요?\n\n(예시 글입니다. 실제 사용자의 후기가 아닙니다.)',
    ),
    (
        'fixture-example-2@example.com',
        '[예시] python-jose 3.3.0의 판정 이유를 어디서 보나요?',
        '예시 데이터입니다. 실제 사용자의 설치 후기가 아닙니다.\n\n2026-12-22에 python-jose==3.3.0을 추가 요청했을 때 "확인 필요" 판정과 함께 python-jose의 취약점 근거 ID 7개가 표시됐습니다(GHSA와 PYSEC에 같은 취약점이 겹쳐 있을 수 있음). GHSA-6c5p-j8vq-pqhj와 GHSA-cjwg-qfpm-7377도 그중에 있습니다.\n\n요청 목록에서 패키지 이름을 누르면 이유와 근거 링크를 볼 수 있습니다. 취약점 자료는 바뀔 수 있으니 판정 시각도 함께 확인하세요.',
        '[예시] python-jose 3.3.0에서 취약점이 나오는데, 버전만 올리면 되나요?',
        'FastAPI 로그인에 python-jose==3.3.0으로 JWT를 만들고 있습니다. 추가 요청을 올렸더니 "확인 필요"가 나왔고, 이유에 GHSA-6c5p-j8vq-pqhj와 GHSA-cjwg-qfpm-7377이 있습니다.\n\n3.4.0 이상으로 올리면 해결되나요, 아니면 PyJWT로 바꾸는 게 나을까요? 토큰은 HS256으로 서명하고 확인하는 것만 씁니다.\n\n(예시 글입니다. 실제 사용자의 후기가 아닙니다.)',
    ),
    (
        'fixture-example-1@example.com',
        '[예시] 추가 요청에는 무엇을 입력하나요?',
        '예시 데이터입니다.\n\npip install 명령 한 줄이나 requests>=2.32 같은 요구사항 한 개를 입력합니다. 여러 패키지, -r 같은 옵션, URL은 받지 않습니다.',
        '[예시] requirements.txt에 버전을 꼭 ==로 적어야 하나요?',
        '팀 프로젝트에서 requirements.txt에 requests처럼 이름만 적어 두었습니다. 제 컴퓨터에서는 잘 되는데, 일주일 뒤에 설치한 팀원은 다른 버전이 깔렸습니다.\n\n모두 ==로 고정하는 게 맞나요? 그러면 업데이트는 어떻게 하나요?\n\n(예시 글입니다. 실제 사용자의 후기가 아닙니다.)',
    ),
]
# (작성자 이메일, 글의 새 제목, 예전 댓글, 새 댓글). 예전 댓글이 없으면 새로 더한다.
COMMENTS = [
    (
        'fixture-example-2@example.com',
        '[예시] requests가 있는 프로젝트에 urllib3 1.20을 고정하면 왜 같이 설치가 안 되나요?',
        '[예시 댓글] 판정 상세의 "팀 환경"에서 운영체제별 결과를 볼 수 있습니다.',
        'requests 2.31.0은 urllib3 1.21.1 이상 3 미만을 요구합니다. 1.20은 이 범위 밖이라 pip도 두 패키지를 함께 설치하지 못합니다.\n\nrequests를 내리기보다 urllib3 고정을 푸는 쪽을 먼저 보세요. 1.20에는 알려진 취약점도 여러 개 있습니다. 2026-12-23에 버전 없이 urllib3만 요청했을 때는 2.8.1로 함께 설치되는 조합이 나왔습니다. 1.x에서 2.x로 올리면 코드를 고쳐야 할 수 있으니 테스트도 돌려 보세요. (예시 댓글)',
    ),
    (
        'fixture-example-1@example.com',
        '[예시] python-jose 3.3.0에서 취약점이 나오는데, 버전만 올리면 되나요?',
        '[예시 댓글] "통과"도 알려진 문제를 찾지 못했다는 뜻이며 안전을 보장하지는 않습니다.',
        '적어 주신 두 개는 3.4.0에서 고쳐졌습니다. 다만 2026-12-23에 확인했을 때 3.5.0에도 GHSA-3qf3-8w2g-rqmx가 남아 있고, 함께 설치되는 ecdsa에도 고친 버전이 없는 GHSA-wj6h-64fc-37mp가 있습니다.\n\nHS256 서명과 확인만 쓴다면 PyJWT로 바꾸는 것도 방법입니다. 같은 날 PyJWT 2.15.1에서는 알려진 취약점을 찾지 못했습니다(안전하다는 보장은 아닙니다). 바꿀 때는 jwt.decode(token, key, algorithms=["HS256"])처럼 algorithms를 꼭 적어야 합니다. 암호화된 토큰(JWE)을 쓴다면 PyJWT는 지원하지 않으니 다른 패키지를 찾아야 합니다. (예시 댓글)',
    ),
    (
        'fixture-example-2@example.com',
        '[예시] requirements.txt에 버전을 꼭 ==로 적어야 하나요?',
        '',
        '이름만 적으면 pip가 설치하는 시점에 조건에 맞는 최신 버전을 고르므로 사람마다 달라질 수 있습니다. 팀이 같은 버전을 쓰려면 requests==2.33.0처럼 ==로 적는 편이 좋습니다.\n\n대신 고정한 버전은 저절로 올라가지 않습니다. 나중에 취약점이 알려져도 그대로이니 가끔 다시 분석하고, 버전을 바꾼 뒤에는 테스트를 돌려 보세요. (예시 댓글)',
    ),
]
NEW_COMMENT_AT = datetime(2026, 12, 22, 6, 32, tzinfo=timezone.utc)


def forward(apps, schema_editor):
    """적재한 뒤 고치지 않은 예시 글과 댓글만 새 내용으로 바꾼다. 다른 글, 댓글, 좋아요, 조회수는 그대로이다."""
    Post, Comment = apps.get_model('community', 'Post'), apps.get_model('community', 'Comment')
    User = apps.get_model('accounts', 'User')
    changed = {}
    for email, old_title, old_body, title, body in POSTS:
        post = Post.objects.filter(author__email=email, title=old_title, body=old_body).order_by('pk').first()
        if post:
            Post.objects.filter(pk=post.pk).update(title=title, body=body)
            changed[title] = post.pk
    for email, title, old_body, body in COMMENTS:
        if title not in changed:
            continue
        if old_body:
            Comment.objects.filter(post_id=changed[title], author__email=email, body=old_body).update(body=body)
            continue
        author = User.objects.filter(email=email).first()
        if author:
            comment = Comment.objects.create(post_id=changed[title], author=author, body=body)
            Comment.objects.filter(pk=comment.pk).update(created_at=NEW_COMMENT_AT)


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_alter_user_email'),
        ('community', '0003_rename_example_authors'),
    ]

    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
