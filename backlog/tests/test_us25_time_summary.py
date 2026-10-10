from datetime import date, datetime, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import AccountSecurity
from backlog.models import Sprint, Task, TaskHistory, TaskWorkSession
from backlog.time_summary import build_member_time_summary


class US25TimeSummaryTests(TestCase):
    """Exercise the real admin endpoints, historical attribution and day boundaries."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_user(username="summary_admin", is_staff=True)
        cls.superuser = User.objects.create_user(username="summary_superuser", is_superuser=True)
        cls.member = User.objects.create_user(username="summary_member", first_name="Ada", last_name="Lovelace")
        cls.other = User.objects.create_user(username="summary_other")
        cls.inactive = User.objects.create_user(username="summary_inactive", is_active=False)
        AccountSecurity.objects.all().update(must_change_password=False)
        cls.sprint = Sprint.objects.create(name="Summary Sprint", status="active")
        cls.sprint.team_members.add(cls.member, cls.other)
        cls.task = Task.objects.create(title="Summary Task", sprint=cls.sprint, assignee=cls.member)
        cls.summary_url = reverse("backlog:team_member_time_summary")
        cls.members_url = reverse("backlog:team_member_time_summary_members")

    def setUp(self):
        self.client.force_login(self.admin)

    def record(self, start, end, *, user=None, task=None):
        return TaskWorkSession.objects.create(
            user=user or self.member,
            task=task or self.task,
            started_at=timezone.make_aware(datetime.fromisoformat(start)),
            ended_at=timezone.make_aware(datetime.fromisoformat(end)),
        )

    def summary(self, **overrides):
        params = {"member_id": self.member.pk, "start_date": "2026-10-01", "end_date": "2026-10-03"}
        return self.client.get(self.summary_url, {**params, **overrides})

    def test_member_selection_includes_names_zero_time_and_inactive_members(self):
        response = self.client.get(self.members_url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["ok"])
        members = {member["id"]: member for member in data["members"]}
        self.assertEqual(members[self.member.pk]["name"], "Ada Lovelace")
        self.assertEqual(members[self.other.pk]["name"], self.other.username)
        self.assertFalse(members[self.inactive.pk]["is_active"])
        self.assertNotIn(self.admin.pk, members)
        self.assertNotIn(self.superuser.pk, members)

    def test_recorded_history_remains_selectable_after_promotion(self):
        self.record("2026-10-01T09:00", "2026-10-01T10:00")
        self.member.is_staff = True
        self.member.save(update_fields=["is_staff"])
        members = self.client.get(self.members_url).json()["members"]
        self.assertIn(self.member.pk, [member["id"] for member in members])
        self.assertEqual(self.summary().json()["total_hours"], 1)

    def test_each_selectable_member_appears_only_once(self):
        self.record("2026-10-01T09:00", "2026-10-01T10:00")
        self.record("2026-10-02T09:00", "2026-10-02T10:00")
        ids = [member["id"] for member in self.client.get(self.members_url).json()["members"]]
        self.assertEqual(ids.count(self.member.pk), 1)

    def test_daily_totals_average_zero_days_and_bar_chart(self):
        second_task = Task.objects.create(title="Second Task", assignee=self.member)
        self.record("2026-10-01T09:00", "2026-10-01T10:30")
        self.record("2026-10-01T11:00", "2026-10-01T11:30", task=second_task)
        self.record("2026-10-03T09:00", "2026-10-03T13:00")
        response = self.summary()
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["member"]["id"], self.member.pk)
        self.assertEqual(data["days_in_range"], 3)
        self.assertEqual(data["average_basis"], "calendar_days")
        self.assertEqual(data["total_hours"], 6)
        self.assertEqual(data["average_daily_hours"], 2)
        self.assertTrue(data["has_entries"])
        self.assertEqual(data["timezone"], "Asia/Kuala_Lumpur")
        self.assertEqual(data["daily_time"], [
            {"date": "2026-10-01", "hours": 2},
            {"date": "2026-10-02", "hours": 0},
            {"date": "2026-10-03", "hours": 4},
        ])
        self.assertEqual(data["chart"], {
            "type": "bar", "unit": "hours",
            "labels": ["2026-10-01", "2026-10-02", "2026-10-03"],
            "values": [2, 0, 4],
        })

    def test_only_selected_recording_owner_counts(self):
        self.record("2026-10-01T09:00", "2026-10-01T10:00")
        self.record("2026-10-01T09:00", "2026-10-01T14:00", user=self.other)
        self.task.assignee = self.other
        self.task.save(update_fields=["assignee"])
        self.sprint.team_members.remove(self.member)
        self.assertEqual(self.summary().json()["total_hours"], 1)
        self.assertEqual(self.summary(member_id=self.other.pk).json()["total_hours"], 5)

    def test_range_excludes_outside_entries_and_includes_both_dates(self):
        for day, hours in (("2026-09-30", 8), ("2026-10-01", 1), ("2026-10-03", 2), ("2026-10-04", 8)):
            self.record(f"{day}T09:00", f"{day}T{9 + hours:02d}:00")
        data = self.summary().json()
        self.assertEqual(data["total_hours"], 3)
        self.assertEqual(data["chart"]["values"], [1, 0, 2])

    def test_single_day_uses_one_day_denominator(self):
        self.record("2026-10-01T09:00", "2026-10-01T10:30")
        data = self.summary(end_date="2026-10-01").json()
        self.assertEqual(data["days_in_range"], 1)
        self.assertEqual(data["average_daily_hours"], 1.5)

    def test_no_entries_returns_dense_zero_series(self):
        data = self.summary().json()
        self.assertFalse(data["has_entries"])
        self.assertEqual(data["total_hours"], 0)
        self.assertEqual(data["average_daily_hours"], 0)
        self.assertEqual(data["chart"]["values"], [0, 0, 0])

    def test_overnight_entry_is_split_by_local_calendar_day(self):
        self.record("2026-10-01T23:00", "2026-10-02T01:00")
        self.assertEqual(self.summary().json()["chart"]["values"], [1, 1, 0])

    def test_local_morning_is_not_grouped_into_previous_utc_day(self):
        self.record("2026-10-02T00:30", "2026-10-02T02:00")
        self.assertEqual(self.summary().json()["chart"]["values"], [0, 1.5, 0])

    def test_multi_day_entry_is_clipped_to_selected_range(self):
        self.record("2026-09-30T23:00", "2026-10-04T01:00")
        data = self.summary().json()
        self.assertEqual(data["chart"]["values"], [24, 24, 24])
        self.assertEqual(data["total_hours"], 72)

    def test_entries_touching_range_boundaries_do_not_count(self):
        self.record("2026-09-30T23:00", "2026-10-01T00:00")
        self.record("2026-10-04T00:00", "2026-10-04T01:00")
        self.assertEqual(self.summary().json()["total_hours"], 0)

    def test_entry_ending_at_midnight_has_no_time_on_next_day(self):
        self.record("2026-10-01T23:00", "2026-10-02T00:00")
        self.assertEqual(self.summary().json()["chart"]["values"], [1, 0, 0])

    def test_short_entries_are_summed_before_rounding(self):
        start = timezone.make_aware(datetime(2026, 10, 1, 9))
        for index in range(5):
            TaskWorkSession.objects.create(
                user=self.member, task=self.task,
                started_at=start + timedelta(minutes=index),
                ended_at=start + timedelta(minutes=index + 1),
            )
        data = self.summary().json()
        self.assertEqual(data["total_hours"], 0.08)
        self.assertEqual(data["chart"]["values"], [0.08, 0, 0])
        self.assertEqual(data["average_daily_hours"], 0.03)

    def test_legacy_task_aggregate_is_not_fabricated_into_member_time(self):
        self.task.accumulated_hours = Decimal("900.00")
        self.task.save(update_fields=["accumulated_hours"])
        self.record("2026-10-01T09:00", "2026-10-01T10:00")
        self.assertEqual(self.summary().json()["total_hours"], 1)

    def test_preserved_entries_count_on_completed_and_soft_deleted_tasks(self):
        self.record("2026-10-01T09:00", "2026-10-01T11:00")
        self.task.status = "completed"
        self.task.is_deleted = True
        self.task.save(update_fields=["status", "is_deleted"])
        self.sprint.is_deleted = True
        self.sprint.save(update_fields=["is_deleted"])
        self.assertEqual(self.summary().json()["total_hours"], 2)

    def test_inactive_member_history_is_available(self):
        self.record("2026-10-01T09:00", "2026-10-01T10:00", user=self.inactive)
        self.assertEqual(self.summary(member_id=self.inactive.pk).json()["total_hours"], 1)

    def test_existing_record_and_edit_endpoints_feed_live_summary(self):
        self.client.force_login(self.member)
        payload = {"start_date": "2026-10-01", "start_time": "09:00", "end_date": "2026-10-01", "end_time": "10:00"}
        record_url = reverse("backlog:record_task_time", args=[self.task.pk])
        self.assertEqual(self.client.post(record_url, payload).status_code, 302)
        session = TaskWorkSession.objects.get()
        self.client.force_login(self.admin)
        self.assertEqual(self.summary().json()["total_hours"], 1)
        self.client.force_login(self.member)
        edit_url = reverse("backlog:edit_task_time", args=[self.task.pk, session.pk])
        self.assertEqual(self.client.post(edit_url, {**payload, "end_time": "11:30"}).status_code, 302)
        self.client.force_login(self.admin)
        self.assertEqual(self.summary().json()["total_hours"], 2.5)

    def test_both_endpoints_require_login(self):
        self.client.logout()
        for url in (self.summary_url, self.members_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("accounts:login"), response.url)

    def test_non_admin_cannot_read_members_or_summary_even_with_invalid_inputs(self):
        self.client.force_login(self.member)
        for url in (self.summary_url, self.members_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)
                self.assertFalse(response.json()["ok"])

    def test_superuser_without_staff_flag_is_authorized(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.summary().status_code, 200)
        self.assertEqual(self.client.get(self.members_url).status_code, 200)

    def test_post_requests_are_rejected(self):
        for url in (self.summary_url, self.members_url):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url).status_code, 405)

    def test_first_login_password_policy_still_applies(self):
        AccountSecurity.objects.filter(user=self.admin).update(must_change_password=True)
        self.assertRedirects(self.summary(), reverse("accounts:change_password"))

    def test_missing_and_invalid_inputs_return_field_errors(self):
        cases = [
            ({"member_id": ""}, "member_id"),
            ({"member_id": "abc"}, "member_id"),
            ({"member_id": "0"}, "member_id"),
            ({"member_id": "-1"}, "member_id"),
            ({"start_date": ""}, "start_date"),
            ({"start_date": "2026-02-30"}, "start_date"),
            ({"start_date": "01/10/2026"}, "start_date"),
            ({"end_date": ""}, "end_date"),
            ({"end_date": "bad"}, "end_date"),
            ({"end_date": "2026-09-30"}, "end_date"),
            ({"end_date": "9999-12-31"}, "end_date"),
        ]
        for params, field in cases:
            with self.subTest(params=params):
                response = self.summary(**params)
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.json()["ok"])
                self.assertIn(field, response.json()["errors"])
        self.assertEqual(self.client.get(self.summary_url).status_code, 400)

    def test_nonexistent_member_and_admin_without_entries_return_404(self):
        for member_id in (999999, self.admin.pk):
            with self.subTest(member_id=member_id):
                response = self.summary(member_id=member_id)
                self.assertEqual(response.status_code, 404)
                self.assertIn("member_id", response.json()["errors"])

    def test_unrepresentable_timezone_boundary_returns_400(self):
        response = self.summary(start_date="0001-01-01", end_date="0001-01-02")
        self.assertEqual(response.status_code, 400)

    def test_leap_day_and_year_boundary_are_included(self):
        leap = self.summary(start_date="2024-02-28", end_date="2024-03-01").json()
        self.assertEqual(leap["chart"]["labels"], ["2024-02-28", "2024-02-29", "2024-03-01"])
        year = self.summary(start_date="2025-12-31", end_date="2026-01-01").json()
        self.assertEqual(year["chart"]["labels"], ["2025-12-31", "2026-01-01"])

    def test_dst_day_measures_elapsed_hours(self):
        with timezone.override("America/New_York"):
            self.record("2026-03-08T00:00", "2026-03-09T00:00")
            data = self.summary(start_date="2026-03-08", end_date="2026-03-09").json()
        self.assertEqual(data["chart"]["values"], [23, 0])
        self.assertEqual(data["total_hours"], 23)

    def test_summary_service_uses_one_query_for_all_days_and_tasks(self):
        self.record("2026-10-01T09:00", "2026-10-01T10:00")
        with self.assertNumQueries(1):
            data = build_member_time_summary(
                member=self.member, start_date=date(2026, 10, 1), end_date=date(2026, 10, 31),
            )
        self.assertEqual(len(data["daily_time"]), 31)

    def test_get_requests_leave_work_sessions_tasks_and_history_unchanged(self):
        session = self.record("2026-10-01T09:00", "2026-10-01T10:00")
        original = (session.started_at, session.ended_at, session.updated_at)
        history_count = TaskHistory.objects.count()
        for _ in range(2):
            self.assertEqual(self.summary().status_code, 200)
            self.assertEqual(self.client.get(self.members_url).status_code, 200)
        session.refresh_from_db()
        self.task.refresh_from_db()
        self.assertEqual((session.started_at, session.ended_at, session.updated_at), original)
        self.assertEqual(self.task.accumulated_hours, 0)
        self.assertEqual(TaskWorkSession.objects.count(), 1)
        self.assertEqual(TaskHistory.objects.count(), history_count)

    def test_private_summary_responses_are_not_cached(self):
        for response in (self.summary(), self.client.get(self.members_url)):
            self.assertIn("no-store", response["Cache-Control"])
