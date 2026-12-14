from django.urls import path

from . import views

app_name = "home"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("home/", views.dashboard, name="dashboard"),
    path("games/", views.games, name="games"),
    path("statistics/", views.statistics, name="statistics"),
    path("aboutus/", views.about_us, name="about_us"),
    path("signup/", views.signup, name="signup"),
    path("signin/", views.signin, name="signin"),
    path("signout/", views.signout, name="signout"),
    path("verify-email/<str:token>/", views.verify_email, name="verify_email"),
]
