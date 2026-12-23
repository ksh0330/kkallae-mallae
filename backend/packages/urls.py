from django.urls import path

from recommendations.views import AlternativesView

from .views import PackageDetailView, PackageListView

urlpatterns = [
    path('', PackageListView.as_view(), name='package-list'),
    path('<str:name>/', PackageDetailView.as_view(), name='package-detail'),
    path('<str:name>/alternatives/', AlternativesView.as_view(), name='package-alternatives'),
]
