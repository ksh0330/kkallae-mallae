from django.contrib import admin

from projects.models import DependencyFile, Project, ProjectMember


class ProjectMemberInline(admin.TabularInline):
    model = ProjectMember
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'python_version', 'created_at']
    inlines = [ProjectMemberInline]

    def has_add_permission(self, request):
        # 소유자 멤버 등록이 빠지지 않도록 create_project()로만 만든다.
        return False


@admin.register(DependencyFile)
class DependencyFileAdmin(admin.ModelAdmin):
    list_display = ['project', 'source', 'content_sha256', 'created_at']

    def has_change_permission(self, request, obj=None):
        return False
