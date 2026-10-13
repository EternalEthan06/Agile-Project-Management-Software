from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from backlog.models import Task, TaskWorkSession
from django.utils import timezone
from datetime import timedelta


class AdminDashboardUITests(TestCase):
    """
    Automated unit tests for Admin Dashboard UI functionality and profile menu link removal.
    """

    def setUp(self):
        self.User = get_user_model()
        self.admin_user = self.User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="Superuser",
        )
        self.member_user = self.User.objects.create_user(
            username="member_user",
            email="member@example.com",
            password="MemberPassword123!",
            first_name="Member",
            last_name="Regular",
            is_staff=False,
            is_superuser=False,
        )
        self.dashboard_url = reverse("accounts:admin_dashboard")
        self.backlog_url = reverse("backlog:product_backlog")

    def test_admin_dashboard_profile_dropdown_button_removed(self):
        """
        Verify that the Admin Dashboard button is removed from the profile dropdown menu,
        while Manage Accounts, Reset Password, and Log out remain present for admin.
        """
        self.client.force_login(self.admin_user)
        response = self.client.get(self.backlog_url)
        self.assertEqual(response.status_code, 200)

        content = response.content.decode()
        # Find the profile dropdown menu
        dropdown_start = content.find('id="profileDropdownMenu"')
        self.assertNotEqual(dropdown_start, -1, "Profile dropdown menu not found")
        dropdown_end = content.find('</ul>', dropdown_start)
        profile_dropdown_html = content[dropdown_start:dropdown_end]

        # The profile dropdown must NOT contain the Admin Dashboard button
        self.assertNotIn("Admin Dashboard", profile_dropdown_html)

        # Other profile items must still be present
        self.assertIn("Manage Accounts", profile_dropdown_html)
        self.assertIn("Reset Password", profile_dropdown_html)
        self.assertIn("Log out", profile_dropdown_html)

    def test_admin_dashboard_access_allowed_for_admin(self):
        """Admin can access the Admin Dashboard UI."""
        self.client.force_login(self.admin_user)
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/admin_dashboard.html")

        # Top tab bar includes Sprint Board, Product Backlog, Dashboard
        self.assertContains(response, "Sprint Board")
        self.assertContains(response, "Product Backlog")
        self.assertContains(response, "Dashboard")

    def test_admin_dashboard_access_denied_for_regular_user(self):
        """Non-admin user cannot access Admin Dashboard UI and is redirected."""
        self.client.force_login(self.member_user)
        response = self.client.get(self.dashboard_url)
        self.assertRedirects(response, self.backlog_url)

    def test_admin_dashboard_context_data(self):
        """Admin Dashboard view provides rich context including all_users, backlog_tasks, and chart_data."""
        self.client.force_login(self.admin_user)
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 200)

        self.assertIn("members", response.context)
        self.assertIn("all_users", response.context)
        self.assertIn("backlog_tasks", response.context)
        self.assertIn("current_team", response.context)
        self.assertIn("current_view", response.context)
        self.assertIn("chart_data_json", response.context)

        # all_users contains both users
        usernames = [u["username"] for u in response.context["all_users"]]
        self.assertIn("admin_user", usernames)
        self.assertIn("member_user", usernames)

    def test_admin_dashboard_timeline_filtering(self):
        """Filtering with start_date and end_date updates total_days and calculates averages."""
        self.client.force_login(self.admin_user)
        today = timezone.localdate()
        start = (today - timedelta(days=6)).strftime("%Y-%m-%d")
        end = today.strftime("%Y-%m-%d")

        response = self.client.get(f"{self.dashboard_url}?start_date={start}&end_date={end}&view=analytics&team=Team%201")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["start_date"], start)
        self.assertEqual(response.context["end_date"], end)
        self.assertEqual(response.context["total_days"], 7)
        self.assertEqual(response.context["current_view"], "analytics")
        self.assertEqual(response.context["current_team"], "Team 1")

    def test_admin_dashboard_sort_order(self):
        """Sort query parameter 'asc' and 'desc' adjusts sort order."""
        self.client.force_login(self.admin_user)

        resp_asc = self.client.get(f"{self.dashboard_url}?sort=asc")
        self.assertEqual(resp_asc.status_code, 200)
        self.assertEqual(resp_asc.context["current_sort"], "asc")

        resp_desc = self.client.get(f"{self.dashboard_url}?sort=desc")
        self.assertEqual(resp_desc.status_code, 200)
        self.assertEqual(resp_desc.context["current_sort"], "desc")

    def test_admin_dashboard_template_interactive_components(self):
        """Verify presence of key interactive features in template."""
        self.client.force_login(self.admin_user)
        response = self.client.get(self.dashboard_url)
        content = response.content.decode()

        # Sidebar and Panels
        self.assertIn('id="teamsListContainer"', content)
        self.assertIn('id="sidebarActionBtn"', content)
        self.assertIn('id="viewTeamMembers"', content)
        self.assertIn('id="viewAdminDashboard"', content)
        self.assertIn('id="viewUserSummary"', content)

        # Modals
        self.assertIn('id="modalCreateTeam"', content)
        self.assertIn('id="modalAddTeamMember"', content)
        self.assertIn('id="modalAssignTask"', content)
        self.assertIn('id="modalConfirmRemoveMember"', content)

        # Declarative modal triggers
        self.assertIn('id="btnAddMemberTrigger" data-bs-toggle="modal" data-bs-target="#modalAddTeamMember"', content)
        self.assertIn('id="sidebarActionBtn" data-bs-toggle="modal" data-bs-target="#modalCreateTeam"', content)

        # Lifecycle and modal helpers
        self.assertIn('initAdminDashboard', content)
        self.assertIn('showModalById', content)
        self.assertIn('hideModalById', content)

        # Timeline and Quick Presets
        self.assertIn('timeline-quick-btn', content)
        self.assertIn('summary-quick-btn', content)
        self.assertIn('id="summaryBarChartVisual"', content)
        self.assertIn('id="summaryMemberTasksList"', content)

