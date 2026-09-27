from datetime import date, timedelta
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from .models import Task, Tag, Sprint, SprintHistory


class ProductBacklogTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="backlog_reader")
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


class CreateTaskTests(TestCase):
    """
    Automated tests for US-04:
    Create Product Backlog Task.
    """

    def setUp(self):
        self.client = Client()
        self.url = reverse("backlog:create_task")

        self.user = User.objects.create_user(
            username="siddharth",
            first_name="Siddharth",
            last_name="Mahendran",
        )
        self.client.force_login(self.user)

        self.tag = Tag.objects.create(name="UI")

        self.valid_data = {
            "title": "Create accessible task form",
            "item_type": "story",
            "story_points": 5,
            "tags": [self.tag.id],
            "priority": "important",
            "assignee": self.user.id,
            "description": (
                "Build a validated form for creating backlog tasks."
            ),
            "status": "not_started",
            "stage": "development",
        }

    def test_create_task_page_loads(self):
        """
        The create-task page should open successfully.
        """
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "backlog/create_task.html",
        )

    def test_story_is_selected_by_default(self):
        """
        Story should be the default task type.
        """
        response = self.client.get(self.url)
        form = response.context["form"]

        self.assertEqual(
            form.fields["item_type"].initial,
            "story",
        )

    def test_valid_submission_creates_task(self):
        """
        Valid information should create and save a task.
        """
        response = self.client.post(
            self.url,
            self.valid_data,
        )

        self.assertRedirects(
            response,
            reverse("backlog:product_backlog"),
        )

        task = Task.objects.get(
            title="Create accessible task form"
        )

        self.assertEqual(task.item_type, "story")
        self.assertEqual(task.story_points, 5)
        self.assertEqual(task.priority, "important")
        self.assertEqual(task.assignee, self.user)
        self.assertEqual(task.status, "not_started")
        self.assertEqual(task.stage, "development")

        self.assertIn(
            self.tag,
            task.tags.all(),
        )

    def test_created_task_appears_in_backlog(self):
        """
        A newly created task should appear in the backlog.
        """
        self.client.post(
            self.url,
            self.valid_data,
        )

        response = self.client.get(
            reverse("backlog:product_backlog")
        )

        self.assertContains(
            response,
            "Create accessible task form",
        )

    def test_story_points_above_ten_are_rejected(self):
        """
        Story points outside the 0-10 range should fail.
        """
        invalid_data = self.valid_data.copy()
        invalid_data["story_points"] = 11

        response = self.client.post(
            self.url,
            invalid_data,
        )

        self.assertEqual(response.status_code, 200)

        self.assertFormError(
            response.context["form"],
            "story_points",
            "Story points must be a whole number from 0 to 10.",
        )

        self.assertEqual(Task.objects.count(), 0)

    def test_at_least_one_tag_is_required(self):
        """
        A task cannot be created without a tag.
        """
        invalid_data = self.valid_data.copy()
        invalid_data["tags"] = []

        response = self.client.post(
            self.url,
            invalid_data,
        )

        self.assertEqual(response.status_code, 200)

        self.assertFormError(
            response.context["form"],
            "tags",
            "This field is required.",
        )

        self.assertEqual(Task.objects.count(), 0)

    def test_required_information_is_enforced(self):
        """
        Required task information cannot be empty.
        """
        invalid_data = self.valid_data.copy()
        invalid_data["title"] = ""
        invalid_data["description"] = ""
        invalid_data["assignee"] = ""

        response = self.client.post(
            self.url,
            invalid_data,
        )

        form = response.context["form"]

        self.assertEqual(response.status_code, 200)
        self.assertIn("title", form.errors)
        self.assertIn("description", form.errors)
        self.assertIn("assignee", form.errors)
        self.assertEqual(Task.objects.count(), 0)

    def test_removed_fields_are_not_in_create_form(self):
        """
        Removed fields should not appear in the create-task form.
        """
        response = self.client.get(self.url)
        form = response.context["form"]

        self.assertNotIn("acceptance_criteria", form.fields)
        self.assertNotIn("attachment", form.fields)
        self.assertNotContains(response, "Acceptance criteria")
        self.assertNotContains(response, "Task attachment")


class CreateSprintTests(TestCase):
    """
    Automated tests for User Story: Create a Sprint.
    Tests all acceptance criteria for sprint creation backend logic.
    """

    def setUp(self):
        self.client = Client()
        self.url = reverse("backlog:create_sprint")

        # Admin user
        self.admin = User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="Password123!",
        )

        # Regular user
        self.regular_user = User.objects.create_user(
            username="regular_member",
            email="member@example.com",
            password="Password123!",
            is_staff=False,
            is_superuser=False,
        )

        # Product Owner and Scrum Master
        self.po_user = User.objects.create_user(
            username="po_user",
            first_name="Product",
            last_name="Owner",
            email="po@example.com",
        )
        self.sm_user = User.objects.create_user(
            username="sm_user",
            first_name="Scrum",
            last_name="Master",
            email="sm@example.com",
        )
        self.dev1 = User.objects.create_user(
            username="dev1",
            first_name="Developer",
            last_name="One",
            email="dev1@example.com",
        )

        self.today = date.today()
        self.two_weeks_later = self.today + timedelta(days=14)

        self.valid_data = {
            "name": "Sprint 1 - Foundation",
            "start_date": self.today.strftime("%Y-%m-%d"),
            "end_date": self.two_weeks_later.strftime("%Y-%m-%d"),
            "product_owner": self.po_user.id,
            "scrum_master": self.sm_user.id,
            "team_members": [self.dev1.id],
            "goal": "Build foundation features and sprint setup.",
        }

    # AC: Only Admin can access sprint creation
    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.url)

    def test_regular_user_denied_access(self):
        self.client.force_login(self.regular_user)
        response = self.client.get(self.url, follow=True)
        self.assertRedirects(response, reverse("backlog:product_backlog"))
        self.assertContains(
            response,
            "Access denied: You do not have permission to create a sprint.",
        )

    def test_admin_can_access_create_sprint_page(self):
        self.client.force_login(self.admin)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)

    # AC: Admin can create a sprint, enter name, start date, end date, PO, SM, team members
    # AC: Newly created sprint has status Not Started
    def test_valid_sprint_creation(self):
        self.client.force_login(self.admin)
        response = self.client.post(self.url, self.valid_data)

        self.assertRedirects(response, reverse("backlog:product_backlog"))
        self.assertEqual(Sprint.objects.count(), 1)

        sprint = Sprint.objects.get(name="Sprint 1 - Foundation")
        self.assertEqual(sprint.start_date, self.today)
        self.assertEqual(sprint.end_date, self.two_weeks_later)
        self.assertEqual(sprint.product_owner, self.po_user)
        self.assertEqual(sprint.scrum_master, self.sm_user)
        self.assertIn(self.dev1, sprint.team_members.all())
        self.assertEqual(sprint.goal, "Build foundation features and sprint setup.")
        # AC: Newly created sprint has status Not Started
        self.assertEqual(sprint.status, "not_started")

    # AC: Product Owner and Scrum Master cannot be the same person
    def test_product_owner_and_scrum_master_cannot_be_same_person(self):
        self.client.force_login(self.admin)
        invalid_data = self.valid_data.copy()
        invalid_data["scrum_master"] = self.po_user.id  # Same as product owner

        response = self.client.post(self.url, invalid_data)
        self.assertEqual(response.status_code, 200)

        form = response.context["form"]
        self.assertIn("scrum_master", form.errors)
        self.assertIn(
            "Product Owner and Scrum Master cannot be the same person.",
            form.errors["scrum_master"],
        )
        self.assertEqual(Sprint.objects.count(), 0)

    # AC: End date cannot be earlier than start date
    def test_end_date_before_start_date_fails_validation(self):
        self.client.force_login(self.admin)
        invalid_data = self.valid_data.copy()
        invalid_data["end_date"] = (self.today - timedelta(days=1)).strftime("%Y-%m-%d")

        response = self.client.post(self.url, invalid_data)
        self.assertEqual(response.status_code, 200)

        form = response.context["form"]
        self.assertIn("end_date", form.errors)
        self.assertIn(
            "End date cannot be earlier than start date.",
            form.errors["end_date"],
        )
        self.assertEqual(Sprint.objects.count(), 0)

    # AC: Required fields enforcement
    def test_required_fields_enforced(self):
        self.client.force_login(self.admin)
        invalid_data = {
            "name": "",
            "start_date": "",
            "end_date": "",
            "product_owner": "",
            "scrum_master": "",
        }

        response = self.client.post(self.url, invalid_data)
        self.assertEqual(response.status_code, 200)

        form = response.context["form"]
        self.assertIn("name", form.errors)
        self.assertIn("start_date", form.errors)
        self.assertIn("end_date", form.errors)
        self.assertIn("product_owner", form.errors)
        self.assertIn("scrum_master", form.errors)
        self.assertEqual(Sprint.objects.count(), 0)

    # AC: Sprint creation is recorded in sprint history
    def test_sprint_creation_records_sprint_history(self):
        self.client.force_login(self.admin)
        self.client.post(self.url, self.valid_data)

        sprint = Sprint.objects.get(name="Sprint 1 - Foundation")
        history_entries = SprintHistory.objects.filter(sprint=sprint)
        self.assertEqual(history_entries.count(), 1)

        history = history_entries.first()
        self.assertEqual(history.changed_by, self.admin)
        self.assertIn("created sprint 'Sprint 1 - Foundation'", history.description)
        self.assertIn("Not Started", history.description)
        self.assertIsNotNone(history.timestamp)

    # UI: Admin sees 'Create new sprint' button on backlog page, regular user does not
    def test_create_sprint_button_visibility(self):
        # Regular user should not see 'Create new sprint'
        self.client.force_login(self.regular_user)
        response = self.client.get(reverse("backlog:product_backlog"))
        self.assertNotContains(response, "Create new sprint")

        # Admin user should see 'Create new sprint'
        self.client.force_login(self.admin)
        response = self.client.get(reverse("backlog:product_backlog"))
        self.assertContains(response, "Create new sprint")
        self.assertContains(response, reverse("backlog:create_sprint"))


class EditSprintTests(TestCase):
    """
    Automated tests for User Story US-13: Edit Sprint.
    Tests all acceptance criteria for sprint editing backend logic and permissions.
    """

    def setUp(self):
        self.client = Client()

        # Admin user
        self.admin = User.objects.create_superuser(
            username="admin_editor",
            email="admin_editor@example.com",
            password="Password123!",
        )

        # Authorized Sprint Members
        self.po_user = User.objects.create_user(
            username="po_user",
            first_name="Alice",
            last_name="PO",
            email="alice.po@example.com",
        )
        self.sm_user = User.objects.create_user(
            username="sm_user",
            first_name="Bob",
            last_name="SM",
            email="bob.sm@example.com",
        )
        self.member1 = User.objects.create_user(
            username="dev_member1",
            first_name="Charlie",
            last_name="Dev",
            email="charlie.dev@example.com",
        )
        self.new_po_user = User.objects.create_user(
            username="new_po_user",
            first_name="David",
            last_name="NewPO",
            email="david.po@example.com",
        )
        self.new_sm_user = User.objects.create_user(
            username="new_sm_user",
            first_name="Eve",
            last_name="NewSM",
            email="eve.sm@example.com",
        )
        self.new_member = User.objects.create_user(
            username="new_member",
            first_name="Frank",
            last_name="NewDev",
            email="frank.dev@example.com",
        )

        # Unauthorized regular user (not part of this sprint)
        self.unauthorized_user = User.objects.create_user(
            username="unauthorized_user",
            email="unauth@example.com",
            password="Password123!",
            is_staff=False,
            is_superuser=False,
        )

        self.today = date.today()
        self.end_date = self.today + timedelta(days=14)

        # Create base sprint for testing
        self.sprint = Sprint.objects.create(
            name="Sprint 1 - Original",
            start_date=self.today,
            end_date=self.end_date,
            product_owner=self.po_user,
            scrum_master=self.sm_user,
            goal="Original goal statement.",
            status="not_started",
        )
        self.sprint.team_members.add(self.member1)

        self.url = reverse("backlog:edit_sprint", kwargs={"sprint_id": self.sprint.id})

        self.valid_edit_data = {
            "name": "Sprint 1 - Renamed",
            "start_date": (self.today + timedelta(days=2)).strftime("%Y-%m-%d"),
            "end_date": (self.end_date + timedelta(days=7)).strftime("%Y-%m-%d"),
            "product_owner": self.new_po_user.id,
            "scrum_master": self.new_sm_user.id,
            "team_members": [self.member1.id, self.new_member.id],
            "goal": "Updated sprint goal.",
            "status": "active",
        }

    # AC: Anonymous user redirected to login
    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.url)

    # AC: Unauthorized user cannot access sprint edit page
    def test_unauthorized_user_denied_access(self):
        self.client.force_login(self.unauthorized_user)
        response = self.client.get(self.url, follow=True)
        self.assertRedirects(response, reverse("backlog:product_backlog"))
        self.assertContains(
            response,
            "Access denied: You do not have permission to edit this sprint.",
        )

    # AC: Authorized users (Admin, PO, SM, Team Member) can access edit sprint page
    def test_authorized_users_can_access_edit_page(self):
        for user in [self.admin, self.po_user, self.sm_user, self.member1]:
            self.client.force_login(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, "backlog/edit_sprint.html")
            self.assertIn("form", response.context)
            self.assertEqual(response.context["sprint"], self.sprint)

    # AC: Sprint name can be changed
    def test_sprint_name_can_be_changed(self):
        self.client.force_login(self.admin)
        data = self.valid_edit_data.copy()
        data["name"] = "Sprint Alpha - New Name"

        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("backlog:product_backlog"))

        self.sprint.refresh_from_db()
        self.assertEqual(self.sprint.name, "Sprint Alpha - New Name")

    # AC: Start and end dates can be changed
    def test_start_and_end_dates_can_be_changed(self):
        self.client.force_login(self.admin)
        new_start = self.today + timedelta(days=3)
        new_end = self.today + timedelta(days=20)
        data = self.valid_edit_data.copy()
        data["start_date"] = new_start.strftime("%Y-%m-%d")
        data["end_date"] = new_end.strftime("%Y-%m-%d")

        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("backlog:product_backlog"))

        self.sprint.refresh_from_db()
        self.assertEqual(self.sprint.start_date, new_start)
        self.assertEqual(self.sprint.end_date, new_end)

    # AC: Product Owner can be changed
    def test_product_owner_can_be_changed(self):
        self.client.force_login(self.admin)
        data = self.valid_edit_data.copy()
        data["product_owner"] = self.new_po_user.id

        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("backlog:product_backlog"))

        self.sprint.refresh_from_db()
        self.assertEqual(self.sprint.product_owner, self.new_po_user)

    # AC: Scrum Master can be changed
    def test_scrum_master_can_be_changed(self):
        self.client.force_login(self.admin)
        data = self.valid_edit_data.copy()
        data["scrum_master"] = self.new_sm_user.id

        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("backlog:product_backlog"))

        self.sprint.refresh_from_db()
        self.assertEqual(self.sprint.scrum_master, self.new_sm_user)

    # AC: Team members can be changed
    def test_team_members_can_be_changed(self):
        self.client.force_login(self.admin)
        data = self.valid_edit_data.copy()
        data["team_members"] = [self.new_member.id]

        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("backlog:product_backlog"))

        self.sprint.refresh_from_db()
        team_members = list(self.sprint.team_members.all())
        self.assertEqual(team_members, [self.new_member])
        self.assertNotIn(self.member1, team_members)

    # AC: Product Owner and Scrum Master cannot become the same person
    def test_product_owner_and_scrum_master_cannot_become_same_person(self):
        self.client.force_login(self.admin)
        invalid_data = self.valid_edit_data.copy()
        invalid_data["scrum_master"] = invalid_data["product_owner"]

        response = self.client.post(self.url, invalid_data)
        self.assertEqual(response.status_code, 200)

        form = response.context["form"]
        self.assertIn("scrum_master", form.errors)
        self.assertIn(
            "Product Owner and Scrum Master cannot be the same person.",
            form.errors["scrum_master"],
        )

        # Sprint in database should remain unchanged
        self.sprint.refresh_from_db()
        self.assertEqual(self.sprint.name, "Sprint 1 - Original")

    # AC: Changes are recorded in sprint history
    def test_changes_are_recorded_in_sprint_history(self):
        self.client.force_login(self.admin)
        initial_history_count = SprintHistory.objects.filter(sprint=self.sprint).count()

        response = self.client.post(self.url, self.valid_edit_data)
        self.assertRedirects(response, reverse("backlog:product_backlog"))

        history_entries = SprintHistory.objects.filter(sprint=self.sprint).order_by("-timestamp")
        self.assertGreater(history_entries.count(), initial_history_count)

        # Check descriptions recorded for changes
        descriptions = [h.description for h in history_entries]
        self.assertTrue(any("edited sprint name to \"Sprint 1 - Renamed\"" in desc for desc in descriptions))
        self.assertTrue(any("edited goal" in desc for desc in descriptions))
        for h in history_entries:
            self.assertEqual(h.changed_by, self.admin)


class ViewSprintTests(TestCase):
    """
    Automated tests for User Story US-14: View Sprint.
    Tests all acceptance criteria for sprint details view, task list, metrics, and permissions.
    """

    def setUp(self):
        self.client = Client()

        # Admin user (not a direct sprint member)
        self.admin = User.objects.create_superuser(
            username="admin_viewer",
            email="admin_viewer@example.com",
            password="Password123!",
        )

        # Sprint roles
        self.po_user = User.objects.create_user(
            username="po_viewer",
            first_name="Alice",
            last_name="PO",
            email="alice@example.com",
        )
        self.sm_user = User.objects.create_user(
            username="sm_viewer",
            first_name="Bob",
            last_name="SM",
            email="bob@example.com",
        )
        self.member1 = User.objects.create_user(
            username="dev_viewer1",
            first_name="Charlie",
            last_name="Dev",
            email="charlie@example.com",
        )

        # Unauthorized user (not member and not admin)
        self.unauthorized_user = User.objects.create_user(
            username="unauthorized_viewer",
            email="unauth_viewer@example.com",
            password="Password123!",
            is_staff=False,
            is_superuser=False,
        )

        # Tags
        self.tag_backend = Tag.objects.create(name="Backend")
        self.tag_auth = Tag.objects.create(name="Auth")

        # Sprint setup
        self.today = date.today()
        self.end_date = self.today + timedelta(days=14)
        self.sprint = Sprint.objects.create(
            name="Sprint 2 - User Management",
            goal="Implement sprint viewing and task management.",
            status="active",
            start_date=self.today,
            end_date=self.end_date,
            product_owner=self.po_user,
            scrum_master=self.sm_user,
        )
        self.sprint.team_members.add(self.member1)

        # Sprint Tasks
        self.task1 = Task.objects.create(
            title="Create sprint dashboard",
            item_type="story",
            priority="urgent",
            story_points=5,
            accumulated_hours=6.5,
            status="in_progress",
            assignee=self.member1,
            sprint=self.sprint,
        )
        self.task1.tags.add(self.tag_backend, self.tag_auth)

        self.task2 = Task.objects.create(
            title="Fix sprint filter bug",
            item_type="bug",
            priority="medium",
            story_points=3,
            accumulated_hours=2.0,
            status="completed",
            assignee=self.po_user,
            sprint=self.sprint,
        )
        self.task2.tags.add(self.tag_backend)

        self.task3_deleted = Task.objects.create(
            title="Deleted old sprint task",
            item_type="story",
            priority="low",
            story_points=1,
            accumulated_hours=0.0,
            status="not_started",
            is_deleted=True,
            sprint=self.sprint,
        )

        self.url = reverse("backlog:sprint_detail", kwargs={"sprint_id": self.sprint.id})

    # AC: Anonymous user redirected to login
    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.url)

    # AC: Unauthorized user denied access
    def test_unauthorized_user_denied_access(self):
        self.client.force_login(self.unauthorized_user)
        response = self.client.get(self.url, follow=True)
        self.assertRedirects(response, reverse("backlog:product_backlog"))
        self.assertContains(
            response,
            "Access denied: You do not have permission to view this sprint.",
        )

    # AC: Admin can view sprint information without being a sprint member
    def test_admin_can_view_sprint_without_being_a_member(self):
        self.client.force_login(self.admin)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "backlog/sprint_detail.html")
        self.assertEqual(response.context["sprint"], self.sprint)

    # AC: Sprint members (PO, SM, Team Member) can view sprint
    def test_sprint_members_can_view_sprint(self):
        for user in [self.po_user, self.sm_user, self.member1]:
            self.client.force_login(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, "backlog/sprint_detail.html")

    # AC: Sprint details are displayed (name, goal, start/end date, PO, SM)
    def test_sprint_details_are_displayed(self):
        self.client.force_login(self.member1)
        response = self.client.get(self.url)

        self.assertContains(response, "Sprint 2 - User Management")
        self.assertContains(response, "Implement sprint viewing and task management.")
        self.assertContains(response, "Alice PO")
        self.assertContains(response, "Bob SM")
        self.assertContains(response, f"{self.today.day} {self.today.strftime('%b %Y')}")

    # AC: Sprint status is displayed
    def test_sprint_status_is_displayed(self):
        self.client.force_login(self.member1)
        response = self.client.get(self.url)

        self.assertContains(response, "Active")
        self.assertEqual(response.context["sprint"].status, "active")

    # AC: Sprint team members are displayed
    def test_sprint_team_members_are_displayed(self):
        self.client.force_login(self.member1)
        response = self.client.get(self.url)

        self.assertIn(self.member1, response.context["team_members"])
        self.assertContains(response, "Charlie Dev")

    # AC: Sprint tasks are displayed with task name, type, tags, priority, story points, assignee, and accumulated hours
    def test_sprint_tasks_and_information_displayed(self):
        self.client.force_login(self.member1)
        response = self.client.get(self.url)

        tasks = list(response.context["tasks"])
        self.assertIn(self.task1, tasks)
        self.assertIn(self.task2, tasks)
        # Soft-deleted tasks must NOT be included
        self.assertNotIn(self.task3_deleted, tasks)

        # Check task fields in rendered HTML
        self.assertContains(response, "Create sprint dashboard")
        self.assertContains(response, "Fix sprint filter bug")
        self.assertContains(response, "Story")
        self.assertContains(response, "Bug")
        self.assertContains(response, "Backend")
        self.assertContains(response, "Auth")
        self.assertContains(response, "Urgent")
        self.assertContains(response, "Medium")
        self.assertContains(response, "5")  # Story points
        self.assertContains(response, "6.5")  # Accumulated hours
        self.assertContains(response, "2.0")  # Accumulated hours

    # AC: Metrics / Summary metrics are calculated correctly in context
    def test_sprint_task_metrics_calculated(self):
        self.client.force_login(self.member1)
        response = self.client.get(self.url)

        self.assertEqual(response.context["total_tasks"], 2)
        self.assertEqual(response.context["total_story_points"], 8)
        self.assertEqual(response.context["total_accumulated_hours"], 8.5)
        self.assertEqual(response.context["completed_tasks"], 1)
        self.assertEqual(response.context["in_progress_tasks"], 1)
        self.assertEqual(response.context["not_started_tasks"], 0)

    # AC: Available sprints shown in product backlog dropdown for authorized users
    def test_accessible_sprints_in_product_backlog(self):
        # Sprint member sees sprint in accessible_sprints dropdown
        self.client.force_login(self.member1)
        response = self.client.get(reverse("backlog:product_backlog"))
        self.assertIn(self.sprint, response.context["accessible_sprints"])
        self.assertContains(response, self.sprint.name)

        # Admin sees all sprints in accessible_sprints
        self.client.force_login(self.admin)
        response = self.client.get(reverse("backlog:product_backlog"))
        self.assertIn(self.sprint, response.context["accessible_sprints"])
        self.assertContains(response, self.sprint.name)

        # Unauthorized user does not see this sprint in accessible_sprints
        self.client.force_login(self.unauthorized_user)
        response = self.client.get(reverse("backlog:product_backlog"))
        self.assertNotIn(self.sprint, response.context["accessible_sprints"])


