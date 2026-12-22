import hashlib
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.test import TestCase

from accounts.permissions import get_project_or_404
from projects.models import DependencyFile, Project, ProjectMember
from projects.services import create_project

User = get_user_model()


def make_user(username):
    return User.objects.create_user(username=username, email=f'{username}@example.com')


def make_project(owner, **kwargs):
    values = {'name': 'demo', 'python_version': '3.11.9', 'platforms': ['windows', 'macos'], **kwargs}
    return create_project(owner, **values)


class CreateProjectTest(TestCase):
    def setUp(self):
        self.owner = make_user('owner')

    def test_registers_owner_as_member(self):
        project = make_project(self.owner)
        project.refresh_from_db()
        self.assertEqual(project.owner, self.owner)
        self.assertEqual(project.description, '')
        self.assertEqual(project.platforms, ['windows', 'macos'])
        member = project.members.get()
        self.assertEqual((member.user, member.role), (self.owner, ProjectMember.Role.OWNER))

    def test_rolls_back_project_when_member_creation_fails(self):
        with mock.patch.object(ProjectMember.objects, 'create', side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                make_project(self.owner)
        self.assertFalse(Project.objects.exists())

    def test_rejects_invalid_python_version(self):
        for value in ['', '3.11', '3.11.9.1', '3.11.x', 'v3.11.9', '3.11.09', '3.11.9\n', '3.11.9 --x']:
            with self.subTest(value=value), self.assertRaises(ValidationError) as caught:
                make_project(self.owner, python_version=value)
            self.assertIn('python_version', caught.exception.message_dict)
        self.assertFalse(Project.objects.exists())

    def test_rejects_invalid_platforms(self):
        for value in [[], None, 'windows', {'windows': 1}, ['android'], ['Windows'], [1], [['linux']],
                      ['linux', 'linux']]:
            with self.subTest(value=value), self.assertRaises(ValidationError) as caught:
                make_project(self.owner, platforms=value)
            self.assertIn('platforms', caught.exception.message_dict)
        self.assertFalse(Project.objects.exists())

    def test_projects_are_ordered_newest_first(self):
        first = make_project(self.owner)
        second = make_project(self.owner)
        self.assertEqual(list(Project.objects.all()), [second, first])


class ProjectMemberTest(TestCase):
    def test_rejects_duplicate_member(self):
        project = make_project(make_user('owner'))
        user = make_user('member')
        member = ProjectMember.objects.create(project=project, user=user)
        self.assertEqual(member.role, ProjectMember.Role.MEMBER)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProjectMember.objects.create(project=project, user=user)
        self.assertEqual(project.members.count(), 2)


class DependencyFileTest(TestCase):
    def setUp(self):
        self.project = make_project(make_user('owner'))

    def test_same_content_can_be_added_again_with_same_hash(self):
        content = '# 의존성\nDjango==5.2\n'
        first = DependencyFile.objects.create(project=self.project, raw_content=content)
        second = DependencyFile.objects.create(
            project=self.project, raw_content=content, source=DependencyFile.Source.REQUEST,
        )
        expected = hashlib.sha256(content.encode('utf-8')).hexdigest()
        self.assertEqual([first.content_sha256, second.content_sha256], [expected, expected])
        self.assertEqual(first.source, DependencyFile.Source.UPLOAD)
        self.assertEqual(list(self.project.dependency_files.all()), [second, first])

    def test_hash_from_caller_is_ignored(self):
        file = DependencyFile.objects.create(
            project=self.project, raw_content='Django', content_sha256='0' * 64,
        )
        self.assertEqual(file.content_sha256, hashlib.sha256(b'Django').hexdigest())

    def test_existing_file_cannot_be_modified(self):
        file = DependencyFile.objects.create(project=self.project, raw_content='Django')
        file.raw_content = 'Flask'
        with self.assertRaises(ValueError):
            file.save()
        file.refresh_from_db()
        self.assertEqual(file.raw_content, 'Django')


class ProjectAccessTest(TestCase):
    def setUp(self):
        self.owner = make_user('owner')
        self.member = make_user('member')
        self.project = make_project(self.owner)
        ProjectMember.objects.create(project=self.project, user=self.member)

    def test_owner_and_member_can_access(self):
        for user in [self.owner, self.member]:
            with self.subTest(user=user.username):
                self.assertEqual(get_project_or_404(user, self.project.pk), self.project)

    def test_outsider_gets_404(self):
        outsider = make_user('outsider')
        make_project(outsider)
        for user in [outsider, AnonymousUser()]:
            with self.subTest(user=str(user)), self.assertRaises(Http404):
                get_project_or_404(user, self.project.pk)

    def test_missing_project_gets_404(self):
        with self.assertRaises(Http404):
            get_project_or_404(self.owner, self.project.pk + 1000)
