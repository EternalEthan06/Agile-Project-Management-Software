from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Sprint, SprintBoardPreference, Task, TaskHistory


class SprintBackendTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="sprint_member",
            password="TestPassword123!",
        )
        self.client.force_login(self.user)

        self.active_sprint = Sprint.objects.create(
            name="Active Sprint",
            status="active",
        )
        self.planning_sprint = Sprint.objects.create(
            name="Planning Sprint",
            status="planning",
        )
        self.completed_sprint = Sprint.objects.create(
            name="Completed Sprint",
            status="completed",
        )

        self.backlog_task = Task.objects.create(
            title="Backlog task",
            priority="important",
            story_points=5,
            status="not_started",
        )
        self.sprint_task = Task.objects.create(
            title="Sprint task",
            priority="urgent",
            story_points=8,
            status="not_started",
            sprint=self.active_sprint,
        )


class MoveTaskBackendTests(SprintBackendTestCase):
    def test_moves_backlog_task_to_active_sprint_and_records_history(self):
        response = self.client.post(
            reverse("backlog:move_task", args=[self.backlog_task.pk]),
            {"sprint_id": self.active_sprint.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["changed"])

        self.backlog_task.refresh_from_db()
        self.assertEqual(self.backlog_task.sprint, self.active_sprint)

        self.assertTrue(
            TaskHistory.objects.filter(
                task=self.backlog_task,
                description__contains="Product Backlog to Active Sprint",
            ).exists()
        )

    def test_moves_sprint_task_back_to_product_backlog(self):
        response = self.client.post(
            reverse("backlog:move_task", args=[self.sprint_task.pk]),
            {"sprint_id": ""},
        )

        self.assertEqual(response.status_code, 200)

        self.sprint_task.refresh_from_db()
        self.assertIsNone(self.sprint_task.sprint)

    def test_rejects_move_into_non_active_sprint(self):
        response = self.client.post(
            reverse("backlog:move_task", args=[self.backlog_task.pk]),
            {"sprint_id": self.planning_sprint.pk},
        )

        self.assertEqual(response.status_code, 409)

        self.backlog_task.refresh_from_db()
        self.assertIsNone(self.backlog_task.sprint)

    def test_move_endpoint_requires_login(self):
        self.client.logout()

        response = self.client.post(
            reverse("backlog:move_task", args=[self.backlog_task.pk]),
            {"sprint_id": self.active_sprint.pk},
        )

        self.assertEqual(response.status_code, 302)


class SprintTaskStatusBackendTests(SprintBackendTestCase):
    def test_changes_active_sprint_task_status_and_records_history(self):
        response = self.client.post(
            reverse(
                "backlog:sprint_task_status",
                args=[self.sprint_task.pk],
            ),
            {"status": "in_progress"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["changed"])

        self.sprint_task.refresh_from_db()
        self.assertEqual(self.sprint_task.status, "in_progress")

        self.assertTrue(
            TaskHistory.objects.filter(
                task=self.sprint_task,
                description__contains="Not Started to In Progress",
            ).exists()
        )

    def test_rejects_invalid_task_status(self):
        response = self.client.post(
            reverse(
                "backlog:sprint_task_status",
                args=[self.sprint_task.pk],
            ),
            {"status": "blocked"},
        )

        self.assertEqual(response.status_code, 400)

        self.sprint_task.refresh_from_db()
        self.assertEqual(self.sprint_task.status, "not_started")

    def test_rejects_status_change_for_product_backlog_task(self):
        response = self.client.post(
            reverse(
                "backlog:sprint_task_status",
                args=[self.backlog_task.pk],
            ),
            {"status": "in_progress"},
        )

        self.assertEqual(response.status_code, 409)

    def test_rejects_status_change_in_completed_sprint(self):
        task = Task.objects.create(
            title="Completed Sprint task",
            sprint=self.completed_sprint,
        )

        response = self.client.post(
            reverse(
                "backlog:sprint_task_status",
                args=[task.pk],
            ),
            {"status": "completed"},
        )

        self.assertEqual(response.status_code, 409)


class SprintBoardBackendTests(SprintBackendTestCase):
    def test_board_data_returns_tasks_grouped_by_status(self):
        Task.objects.create(
            title="Completed task",
            status="completed",
            sprint=self.active_sprint,
        )
        Task.objects.create(
            title="Deleted task",
            is_deleted=True,
            sprint=self.active_sprint,
        )

        response = self.client.get(
            reverse(
                "backlog:sprint_board_data",
                args=[self.active_sprint.pk],
            )
        )

        self.assertEqual(response.status_code, 200)

        payload = response.json()

        self.assertEqual(payload["view_mode"], "kanban")
        self.assertEqual(len(payload["tasks"]), 2)
        self.assertEqual(
            len(payload["tasks_by_status"]["not_started"]),
            1,
        )
        self.assertEqual(
            len(payload["tasks_by_status"]["completed"]),
            1,
        )

    def test_saves_and_returns_list_view_preference(self):
        view_url = reverse(
            "backlog:sprint_board_view",
            args=[self.active_sprint.pk],
        )

        response = self.client.post(
            view_url,
            {"view_mode": "list"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["view_mode"], "list")

        preference = SprintBoardPreference.objects.get(
            user=self.user,
            sprint=self.active_sprint,
        )
        self.assertEqual(preference.view_mode, "list")

        board_response = self.client.get(
            reverse(
                "backlog:sprint_board_data",
                args=[self.active_sprint.pk],
            )
        )

        self.assertEqual(
            board_response.json()["view_mode"],
            "list",
        )

    def test_rejects_invalid_board_view(self):
        response = self.client.post(
            reverse(
                "backlog:sprint_board_view",
                args=[self.active_sprint.pk],
            ),
            {"view_mode": "cards"},
        )

        self.assertEqual(response.status_code, 400)


class SprintStatusBackendTests(SprintBackendTestCase):
    def test_rejects_second_active_sprint(self):
        response = self.client.post(
            reverse(
                "backlog:sprint_status",
                args=[self.planning_sprint.pk],
            ),
            {"status": "active"},
        )

        self.assertEqual(response.status_code, 409)

        self.planning_sprint.refresh_from_db()
        self.assertEqual(
            self.planning_sprint.status,
            "planning",
        )

    def test_completes_active_sprint_then_activates_another(self):
        complete_response = self.client.post(
            reverse(
                "backlog:sprint_status",
                args=[self.active_sprint.pk],
            ),
            {"status": "completed"},
        )

        activate_response = self.client.post(
            reverse(
                "backlog:sprint_status",
                args=[self.planning_sprint.pk],
            ),
            {"status": "active"},
        )

        self.assertEqual(complete_response.status_code, 200)
        self.assertEqual(activate_response.status_code, 200)

        self.active_sprint.refresh_from_db()
        self.planning_sprint.refresh_from_db()

        self.assertEqual(
            self.active_sprint.status,
            "completed",
        )
        self.assertEqual(
            self.planning_sprint.status,
            "active",
        )

    def test_database_constraint_prevents_two_active_sprints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Sprint.objects.create(
                    name="Second Active",
                    status="active",
                )

    def test_rejects_invalid_sprint_status(self):
        response = self.client.post(
            reverse(
                "backlog:sprint_status",
                args=[self.planning_sprint.pk],
            ),
            {"status": "cancelled"},
        )

        self.assertEqual(response.status_code, 400)