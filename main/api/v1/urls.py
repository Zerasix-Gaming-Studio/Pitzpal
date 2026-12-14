from django.urls import path

from home import views

app_name = "v1"

urlpatterns = [
    path("csrf", views.api_csrf, name="csrf"),
    path("signup", views.api_signup, name="signup"),
    path("signin", views.api_signin, name="signin"),
]
