from django.urls import path

from . import views


app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # US-11
    path(
        "password/reset/",
        views.reset_password_ui,
        name="reset_password",
    ),

    # US-27
    path(
        "accounts/",
        views.user_accounts_ui,
        name="user_accounts",
    ),

    # US-33
    path(
        "accounts/new/",
        views.register_account_ui,
        name="register_account",
    ),
]