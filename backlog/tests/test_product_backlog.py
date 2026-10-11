from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from accounts.models import AccountSecurity
from backlog.models import Task, Tag, Sprint


class ProductBacklogTests(TestCase):
    """
    Automated tests for viewing and interacting with the Product Backlog.
    """

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="backlog_reader")
        AccountSecurity.objects.filter(user=self.user).update(must_change_password=False)
        self.client.force_login(self.user)

        self.tag_ui = Tag.objects.create(name="UI")
        self.tag_ux = Tag.objects.create(name="UX")
        self.tag_fe = Tag.objects.create(name="Front-end")

        self.sprint1 = Sprint.objects.create(
            name="Sprint 1",
            status="completed",
        )

        self.sprint2 = Sprint.objects.create(
            name="Sprint 2",
            status="active",
        )

        self.task1 = Task.objects.create(
            title="Task 1",
            item_type="story",
            priority="low",
            story_points=3,
        )

        self.task1.tags.add(
            self.tag_ui,
            self.tag_ux,
        )

        self.task2 = Task.objects.create(
            title="Task 2",
            item_type="story",
            priority="urgent",
            story_points=10,
        )

        self.task2.tags.add(self.tag_fe)

    def test_backlog_view_status_code(self):
        url = reverse("backlog:product_backlog")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "backlog/product_backlog.html",
        )

    def test_backlog_tasks_in_context(self):
        url = reverse("backlog:product_backlog")
        response = self.client.get(url)

        self.assertEqual(
            response.context["total_items"],
            2,
        )

        self.assertEqual(
            response.context["total_points"],
            13,
        )

    def test_tag_filtering(self):
        url = (
            reverse("backlog:product_backlog")
            + "?tag=Front-end"
        )

        response = self.client.get(url)
        tasks = response.context["tasks"]

        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].title, "Task 2")

    def test_priority_sorting_urgent_first(self):
        url = (
            reverse("backlog:product_backlog")
            + "?sort=priority_desc"
        )

        response = self.client.get(url)
        tasks = list(response.context["tasks"])

        self.assertEqual(tasks[0].title, "Task 2")
        self.assertEqual(tasks[1].title, "Task 1")

    def test_priority_sorting_lowest_first(self):
        url = (
            reverse("backlog:product_backlog")
            + "?sort=priority_asc"
        )

        response = self.client.get(url)
        tasks = list(response.context["tasks"])

        self.assertEqual(tasks[0].title, "Task 1")
        self.assertEqual(tasks[1].title, "Task 2")

    def test_backlog_header_title_without_selected_sprint(self):
        url = reverse("backlog:product_backlog")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_title"], "Sprint Backlog Management")
        self.assertContains(response, '<h1 class="backlog-title">Sprint Backlog Management</h1>')

    def test_backlog_header_title_with_selected_sprint(self):
        self.sprint2.team_members.add(self.user)
        url = reverse("backlog:sprint_backlog", args=[self.sprint2.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_title"], f"{self.sprint2.name} Backlog Management")
        self.assertContains(response, f'<h1 class="backlog-title">{self.sprint2.name} Backlog Management</h1>')

    def test_column_order_product_backlog_on_left_sprint_backlog_on_right(self):
        url = reverse("backlog:product_backlog")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")
        prod_index = content.find('id="product-backlog-dropzone"')
        sprint_index = content.find('Sprint Backlog</h2>')

        self.assertNotEqual(prod_index, -1)
        self.assertNotEqual(sprint_index, -1)
        self.assertLess(prod_index, sprint_index, "Product Backlog column should come before Sprint Backlog column")

    def test_product_backlog_does_not_contain_three_dots_or_create_actions(self):
        url = reverse("backlog:product_backlog")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Sprint Options")
        self.assertNotContains(response, "bi-three-dots-vertical")
        self.assertNotContains(response, "Create new task")
        self.assertNotContains(response, "Create new sprint")

    def test_admin_does_not_see_deleted_links_or_create_buttons(self):
        admin_user = User.objects.create_user(
            username="backlog_admin",
            is_staff=True,
            is_superuser=True,
        )
        AccountSecurity.objects.filter(user=admin_user).update(must_change_password=False)
        self.client.force_login(admin_user)

        url = reverse("backlog:product_backlog")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Deleted Tasks")
        self.assertNotContains(response, "Deleted Sprints")
        self.assertNotContains(response, reverse("backlog:deleted_tasks"))
        self.assertNotContains(response, reverse("backlog:deleted_sprints"))
        self.assertNotContains(response, "Create new task")
        self.assertNotContains(response, "Create new sprint")

