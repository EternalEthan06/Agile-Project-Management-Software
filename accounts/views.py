from django.contrib.auth import login
from django.shortcuts import redirect, render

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