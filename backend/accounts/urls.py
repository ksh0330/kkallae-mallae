from django.urls import path

from accounts.views import LoginView, LogoutView, MeView, PasswordChangeView, RegisterView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='account-register'),
    path('login/', LoginView.as_view(), name='account-login'),
    path('logout/', LogoutView.as_view(), name='account-logout'),
    path('me/', MeView.as_view(), name='account-me'),
    path('me/password/', PasswordChangeView.as_view(), name='account-password'),
]
