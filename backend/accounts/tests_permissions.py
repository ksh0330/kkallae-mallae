from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.test import SimpleTestCase

from accounts.permissions import IsOwner, IsOwnerOrReadOnly, IsProjectOwner

OWNER = SimpleNamespace(id=1, is_authenticated=True)
OTHER = SimpleNamespace(id=2, is_authenticated=True)


def allowed(permission, user, obj, method='GET'):
    return permission().has_object_permission(SimpleNamespace(user=user, method=method), None, obj)


class ObjectPermissionTest(SimpleTestCase):
    def test_owner_is_found_by_owner_author_or_user(self):
        for field in ['owner_id', 'author_id', 'user_id']:
            with self.subTest(field=field):
                obj = SimpleNamespace(**{field: OWNER.id})
                self.assertTrue(allowed(IsOwner, OWNER, obj))
                self.assertFalse(allowed(IsOwner, OTHER, obj))

    def test_object_without_owner_belongs_to_nobody(self):
        for permission in [IsOwner, IsProjectOwner]:
            with self.subTest(permission=permission.__name__):
                self.assertFalse(allowed(permission, OWNER, SimpleNamespace()))

    def test_anonymous_user_never_matches_an_ownerless_object(self):
        # AnonymousUser.id와 비어 있는 소유자는 둘 다 None이다.
        for permission in [IsOwner, IsProjectOwner, IsOwnerOrReadOnly]:
            for user in [None, AnonymousUser()]:
                with self.subTest(permission=permission.__name__, user=str(user)):
                    self.assertFalse(allowed(permission, user, SimpleNamespace(owner_id=None), 'DELETE'))

    def test_read_only_for_everyone_but_the_author(self):
        post = SimpleNamespace(author_id=OWNER.id)
        for user in [OTHER, AnonymousUser()]:
            self.assertTrue(allowed(IsOwnerOrReadOnly, user, post, 'GET'))
            for method in ['POST', 'PUT', 'PATCH', 'DELETE']:
                with self.subTest(user=str(user), method=method):
                    self.assertFalse(allowed(IsOwnerOrReadOnly, user, post, method))
        self.assertTrue(allowed(IsOwnerOrReadOnly, OWNER, post, 'DELETE'))
