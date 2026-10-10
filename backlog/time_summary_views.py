"""Read-only administrator endpoints for US-25."""

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .forms import TeamMemberTimeSummaryForm
from .time_summary import build_member_time_summary, member_payload, time_summary_members


def _admin_error(user):
    if not (user.is_staff or user.is_superuser):
        return JsonResponse(
            {
                "ok": False,
                "errors": {
                    "permission": ["Only administrators can view member time summaries."],
                },
            },
            status=403,
        )
    return None


@login_required
@require_GET
@never_cache
def team_member_time_summary_members(request):
    error = _admin_error(request.user)
    if error is not None:
        return error
    return JsonResponse({
        "ok": True,
        "members": [member_payload(member) for member in time_summary_members()],
    })


@login_required
@require_GET
@never_cache
def team_member_time_summary(request):
    error = _admin_error(request.user)
    if error is not None:
        return error

    form = TeamMemberTimeSummaryForm(request.GET)
    if not form.is_valid():
        return JsonResponse(
            {
                "ok": False,
                "errors": {
                    field: [error["message"] for error in errors.get_json_data()]
                    for field, errors in form.errors.items()
                },
            },
            status=400,
        )

    member = time_summary_members().filter(pk=form.cleaned_data["member_id"]).first()
    if member is None:
        return JsonResponse(
            {
                "ok": False,
                "errors": {"member_id": ["The selected team member does not exist."]},
            },
            status=404,
        )

    try:
        summary = build_member_time_summary(
            member=member,
            start_date=form.cleaned_data["start_date"],
            end_date=form.cleaned_data["end_date"],
        )
    except (OverflowError, ValueError):
        # Extreme calendar dates may fall outside datetime's range after conversion.
        return JsonResponse(
            {
                "ok": False,
                "errors": {"start_date": ["Choose dates supported by the project timezone."]},
            },
            status=400,
        )
    return JsonResponse({"ok": True, **summary})
