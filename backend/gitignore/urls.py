from django.urls import path

from .views import GitignoreDownloadView, GitignoreView, ProjectSuggestionView, TemplateListView

urlpatterns = [
    path('', GitignoreView.as_view(), name='gitignore'),
    path('download/', GitignoreDownloadView.as_view(), name='gitignore-download'),
    path('templates/', TemplateListView.as_view(), name='gitignore-templates'),
    path('projects/<int:project_id>/', ProjectSuggestionView.as_view(), name='gitignore-project'),
]
