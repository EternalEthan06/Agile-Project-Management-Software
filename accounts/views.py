from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import EmailLoginForm


def login_view(request):
    if request.user.is_authenticated:
        return redirect("backlog:product_backlog")

    if request.method == "POST":
        form = EmailLoginForm(
            request=request,
            data=request.POST,
        )

        if form.is_valid():
            login(request, form.user)
            return redirect("backlog:product_backlog")
    else:
        form = EmailLoginForm(request=request)

    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("accounts:login")


def reset_password_ui(request):
    """
    US-11 frontend interface.

    The backend developer will connect the secure password-reset
    functionality later.
    """
    return render(request, "accounts/reset_password.html")


@login_required
def user_accounts_ui(request):
    """
    US-27 frontend interface.

    Existing Django users are supplied to the account-list template.
    """
    User = get_user_model()

    users = User.objects.all().order_by(
        "first_name",
        "last_name",
        "username",
    )

    return render(
        request,
        "accounts/user_accounts.html",
        {"account_users": users},
    )


@login_required
def register_account_ui(request):
    """
    US-33 frontend interface.

    Account creation will be connected by the backend developer.
    """
    return render(request, "accounts/register_account.html")