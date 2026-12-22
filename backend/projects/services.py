from django.db import transaction

from projects.models import Project, ProjectMember


@transaction.atomic
def create_project(owner, *, name, python_version, platforms, description=''):
    """프로젝트를 만들고 소유자를 role=owner 멤버로 함께 등록한다."""
    project = Project(
        owner=owner,
        name=name,
        description=description,
        python_version=python_version,
        platforms=platforms,
    )
    project.full_clean()
    project.save()
    ProjectMember.objects.create(project=project, user=owner, role=ProjectMember.Role.OWNER)
    return project
