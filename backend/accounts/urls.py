from django.contrib.auth import views as auth_views
from django.urls import path

from .views import profile, profile_photo, register

urlpatterns = [
    path("register/", register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", profile, name="profile"),
    path("profile/photo/", profile_photo, name="profile_photo"),
]

