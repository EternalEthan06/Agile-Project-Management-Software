"""US-25: Calculate member time summaries from recorded work intervals."""

from datetime import datetime, time, timedelta, timezone as datetime_timezone
from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from .models import TaskWorkSession


def time_summary_members():
    """Keep inactive/former members and promoted admins' recorded history accessible."""
    return (
        get_user_model().objects.filter(
            Q(is_staff=False, is_superuser=False) | Q(work_sessions__isnull=False)
        )
        .distinct()
        .order_by("first_name", "last_name", "username", "pk")
    )


def member_payload(member):
    return {
        "id": member.pk,
        "username": member.username,
        "name": member.get_full_name() or member.username,
        "is_active": member.is_active,
    }


def _hours(duration, divisor=1):
    # Round once after summing intervals, rather than rounding each short entry.
    microseconds = (
        (duration.days * 86400 + duration.seconds) * 1000000
        + duration.microseconds
    )
    hours = Decimal(microseconds) / Decimal(3600000000) / divisor
    return float(hours.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def build_member_time_summary(*, member, start_date, end_date):
    """Include both dates; clip and split intervals at local midnight boundaries.

    Preserved entries still count when a task/sprint is soft-deleted, moved,
    completed or reassigned. Legacy task totals cannot identify a member/day.
    """
    local_timezone = timezone.get_current_timezone()
    day_count = (end_date - start_date).days + 1
    dates = [start_date + timedelta(days=index) for index in range(day_count)]
    # Subtract in UTC so a local day can correctly last 23 or 25 hours in DST zones.
    boundaries = [
        timezone.make_aware(
            datetime.combine(start_date + timedelta(days=index), time.min),
            local_timezone,
        ).astimezone(datetime_timezone.utc)
        for index in range(day_count + 1)
    ]
    daily_durations = [timedelta() for _ in dates]
    entries = (
        TaskWorkSession.objects.filter(
            user=member,
            started_at__lt=boundaries[-1],
            ended_at__gt=boundaries[0],
        )
        .order_by()
        .values_list("started_at", "ended_at")
    )
    # One filtered query, rather than querying separately for every date.
    for started_at, ended_at in entries.iterator():
        cursor = max(started_at.astimezone(datetime_timezone.utc), boundaries[0])
        end = min(ended_at.astimezone(datetime_timezone.utc), boundaries[-1])
        index = (timezone.localdate(cursor, local_timezone) - start_date).days
        while cursor < end:
            segment_end = min(end, boundaries[index + 1])
            daily_durations[index] += segment_end - cursor
            cursor = segment_end
            index += 1

    total_duration = sum(daily_durations, timedelta())
    labels = [day.isoformat() for day in dates]
    values = [_hours(duration) for duration in daily_durations]
    return {
        "member": member_payload(member),
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "timezone": timezone.get_current_timezone_name(),
        "days_in_range": day_count,
        "average_basis": "calendar_days",
        "has_entries": total_duration > timedelta(),
        "total_hours": _hours(total_duration),
        "average_daily_hours": _hours(total_duration, day_count),
        "daily_time": [
            {"date": label, "hours": value}
            for label, value in zip(labels, values)
        ],
        "chart": {"type": "bar", "unit": "hours", "labels": labels, "values": values},
    }
