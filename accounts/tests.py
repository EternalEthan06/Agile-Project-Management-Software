from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class LoginTests(TestCase):
    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="login_test",
            email="member@example.com",
            password="TestPassword123!",
        )

        self.login_url = reverse("accounts:login")
        self.backlog_url = reverse("backlog:product_backlog")

    def test_login_page_displays_email_and_password(self):
        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'name="password"')
        self.assertContains(response, 'type="password"')

    def test_valid_login_redirects_to_backlog(self):
        response = self.client.post(
            self.login_url,
            {
                "email": "member@example.com",
                "password": "TestPassword123!",
            },
        )

        self.assertRedirects(response, self.backlog_url)
        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(self.user.pk),
        )

    def test_invalid_password_displays_error(self):
        response = self.client.post(
            self.login_url,
            {
                "email": "member@example.com",
                "password": "WrongPassword!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid email or password.")
        self.assertNotIn("_auth_user_id", self.client.session)

class LogoutTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="logout_test",
            email="logout@example.com",
            password="TestPassword123!",
        )

        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.backlog_url = reverse("backlog:product_backlog")

        self.client.force_login(self.user)

    def test_logout_button_is_visible_when_logged_in(self):
        response = self.client.get(self.backlog_url)

        self.assertContains(response, "Log out")
        self.assertContains(response, f'action="{self.logout_url}"')

    def test_logout_clears_session_and_redirects(self):
        session = self.client.session
        session["test_marker"] = "saved before logout"
        session.save()

        response = self.client.post(self.logout_url)

        self.assertRedirects(response, self.login_url)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertNotIn("test_marker", self.client.session)

        response = self.client.get(self.backlog_url)
        self.assertRedirects(
            response,
            f"{self.login_url}?next={self.backlog_url}",
        )

    def test_logout_button_is_hidden_when_logged_out(self):
        self.client.logout()

        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Log out")

    def test_get_request_does_not_log_user_out(self):
        response = self.client.get(self.logout_url)

        self.assertEqual(response.status_code, 405)
        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(self.user.pk),
        )

    def test_logout_requires_valid_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)

        # Open the page to obtain its CSRF cookie.
        page = client.get(self.backlog_url)
        self.assertEqual(page.status_code, 200)
        token = client.cookies["csrftoken"].value

        # A request without a token must not log the user out.
        response = client.post(self.logout_url)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            client.session.get("_auth_user_id"),
            str(self.user.pk),
        )

        # A request with a valid token should log the user out.
        response = client.post(
            self.logout_url,
            {"csrfmiddlewaretoken": token},
        )

        self.assertRedirects(response, self.login_url)
        self.assertNotIn("_auth_user_id", client.session)


class RegisterAccountTests(TestCase):
    """
    Automated unit tests for US-33: Registering a new account.
    Tests all acceptance criteria for admin user registration.
    """

    def setUp(self):
        self.User = get_user_model()
        self.admin_user = self.User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="User",
        )
        self.regular_user = self.User.objects.create_user(
            username="regular_member",
            email="member@example.com",
            password="MemberPassword123!",
            first_name="Regular",
            last_name="Member",
            is_staff=False,
            is_superuser=False,
        )
        self.register_url = reverse("accounts:register_account")
        self.user_accounts_url = reverse("accounts:user_accounts")
        self.login_url = reverse("accounts:login")
        self.backlog_url = reverse("backlog:product_backlog")

        self.valid_registration_data = {
            "first_name": "Alice",
            "last_name": "Smith",
            "email": "alice.smith@example.com",
            "username": "alicesmith",
            "role": "member",
            "status": "active",
            "password": "SecurePassword123!",
            "password_confirm": "SecurePassword123!",
        }

    # -------------------------------------------------------------------------
    # AC1: Only the Admin can access the user registration function.
    # -------------------------------------------------------------------------
    def test_anonymous_user_cannot_access_register_page(self):
        response = self.client.get(self.register_url)
        self.assertRedirects(
            response,
            f"{self.login_url}?next={self.register_url}",
        )

    def test_anonymous_user_cannot_submit_registration(self):
        response = self.client.post(
            self.register_url,
            self.valid_registration_data,
        )
        self.assertRedirects(
            response,
            f"{self.login_url}?next={self.register_url}",
        )
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    def test_regular_user_denied_access_to_register_page(self):
        self.client.force_login(self.regular_user)
        response = self.client.get(self.register_url, follow=True)
        self.assertRedirects(response, self.backlog_url)
        self.assertContains(
            response,
            "Access denied: You do not have permission to register new accounts.",
        )

    def test_regular_user_cannot_submit_registration(self):
        self.client.force_login(self.regular_user)
        response = self.client.post(
            self.register_url,
            self.valid_registration_data,
            follow=True,
        )
        self.assertRedirects(response, self.backlog_url)
        self.assertContains(
            response,
            "Access denied: You do not have permission to register new accounts.",
        )
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    def test_admin_can_access_register_page(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.register_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/register_account.html")

    # -------------------------------------------------------------------------
    # AC2: Admin can enter the new user's email address.
    # -------------------------------------------------------------------------
    def test_register_page_contains_email_field(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.register_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'type="email"')

    # -------------------------------------------------------------------------
    # AC3: Admin can set an initial password for the new user.
    # -------------------------------------------------------------------------
    def test_register_page_contains_password_fields(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.register_url)
        self.assertContains(response, 'name="password"')
        self.assertContains(response, 'name="password_confirm"')

    def test_password_mismatch_fails_validation(self):
        self.client.force_login(self.admin_user)
        invalid_data = self.valid_registration_data.copy()
        invalid_data["password_confirm"] = "DifferentPassword123!"

        response = self.client.post(self.register_url, invalid_data)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "password_confirm",
            "Passwords do not match.",
        )
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    # -------------------------------------------------------------------------
    # AC4: The password is securely stored and cannot be viewed by other users.
    # -------------------------------------------------------------------------
    def test_password_is_securely_hashed_in_database(self):
        self.client.force_login(self.admin_user)
        self.client.post(self.register_url, self.valid_registration_data)

        user = self.User.objects.get(username="alicesmith")
        # Ensure password is not plaintext
        self.assertNotEqual(user.password, "SecurePassword123!")
        # Ensure hash is verifiable
        self.assertTrue(user.check_password("SecurePassword123!"))

    def test_user_accounts_page_does_not_reveal_passwords(self):
        self.client.force_login(self.admin_user)
        self.client.post(self.register_url, self.valid_registration_data)

        user = self.User.objects.get(username="alicesmith")
        response = self.client.get(self.user_accounts_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "SecurePassword123!")
        self.assertNotContains(response, user.password)

    # -------------------------------------------------------------------------
    # AC5: The system validates that the email address is in a valid format.
    # -------------------------------------------------------------------------
    def test_invalid_email_format_fails_validation(self):
        self.client.force_login(self.admin_user)
        invalid_emails = [
            "plainaddress",
            "@missinguser.com",
            "missing-domain@",
            "user@domain..com",
        ]
        for invalid_email in invalid_emails:
            with self.subTest(email=invalid_email):
                data = self.valid_registration_data.copy()
                data["email"] = invalid_email
                response = self.client.post(self.register_url, data)
                self.assertEqual(response.status_code, 200)
                form = response.context["form"]
                self.assertIn("email", form.errors)
                self.assertFalse(
                    self.User.objects.filter(username="alicesmith").exists()
                )

    # -------------------------------------------------------------------------
    # AC6: The system prevents registration if email is already associated.
    # -------------------------------------------------------------------------
    def test_duplicate_email_prevents_registration(self):
        self.client.force_login(self.admin_user)
        duplicate_data = self.valid_registration_data.copy()
        duplicate_data["email"] = "admin@example.com"

        response = self.client.post(self.register_url, duplicate_data)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "email",
            "An account with this email address already exists.",
        )
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    def test_duplicate_email_case_insensitive_prevents_registration(self):
        self.client.force_login(self.admin_user)
        duplicate_data = self.valid_registration_data.copy()
        duplicate_data["email"] = "ADMIN@EXAMPLE.COM"

        response = self.client.post(self.register_url, duplicate_data)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "email",
            "An account with this email address already exists.",
        )

    def test_duplicate_username_prevents_registration(self):
        self.client.force_login(self.admin_user)
        duplicate_data = self.valid_registration_data.copy()
        duplicate_data["username"] = "admin_user"

        response = self.client.post(self.register_url, duplicate_data)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "username",
            "This username is already taken.",
        )

    # -------------------------------------------------------------------------
    # AC7: System validates password meets security requirements.
    # -------------------------------------------------------------------------
    def test_short_password_fails_security_requirements(self):
        self.client.force_login(self.admin_user)
        invalid_data = self.valid_registration_data.copy()
        invalid_data["password"] = "Short1"
        invalid_data["password_confirm"] = "Short1"

        response = self.client.post(self.register_url, invalid_data)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("password", form.errors)
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    def test_entirely_numeric_password_fails_security_requirements(self):
        self.client.force_login(self.admin_user)
        invalid_data = self.valid_registration_data.copy()
        invalid_data["password"] = "12345678"
        invalid_data["password_confirm"] = "12345678"

        response = self.client.post(self.register_url, invalid_data)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("password", form.errors)
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    def test_common_password_fails_security_requirements(self):
        self.client.force_login(self.admin_user)
        invalid_data = self.valid_registration_data.copy()
        invalid_data["password"] = "password123"
        invalid_data["password_confirm"] = "password123"

        response = self.client.post(self.register_url, invalid_data)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("password", form.errors)
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    # -------------------------------------------------------------------------
    # AC8: The new account is successfully saved in the database.
    # -------------------------------------------------------------------------
    def test_successful_registration_saves_user_in_database(self):
        self.client.force_login(self.admin_user)
        initial_count = self.User.objects.count()

        response = self.client.post(
            self.register_url,
            self.valid_registration_data,
        )

        self.assertRedirects(response, self.user_accounts_url)
        self.assertEqual(self.User.objects.count(), initial_count + 1)

        user = self.User.objects.get(username="alicesmith")
        self.assertEqual(user.first_name, "Alice")
        self.assertEqual(user.last_name, "Smith")
        self.assertEqual(user.email, "alice.smith@example.com")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_successful_registration_sets_staff_for_owner_role(self):
        self.client.force_login(self.admin_user)
        owner_data = self.valid_registration_data.copy()
        owner_data["username"] = "bob_owner"
        owner_data["email"] = "bob@example.com"
        owner_data["role"] = "owner"

        response = self.client.post(self.register_url, owner_data)
        self.assertRedirects(response, self.user_accounts_url)

        user = self.User.objects.get(username="bob_owner")
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_successful_registration_sets_superuser_for_admin_role(self):
        self.client.force_login(self.admin_user)
        admin_data = self.valid_registration_data.copy()
        admin_data["username"] = "carol_admin"
        admin_data["email"] = "carol@example.com"
        admin_data["role"] = "admin"

        response = self.client.post(self.register_url, admin_data)
        self.assertRedirects(response, self.user_accounts_url)

        user = self.User.objects.get(username="carol_admin")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    # -------------------------------------------------------------------------
    # AC9: Newly registered user can use email and password to log in.
    # -------------------------------------------------------------------------
    def test_newly_registered_user_can_log_in(self):
        self.client.force_login(self.admin_user)
        self.client.post(self.register_url, self.valid_registration_data)

        # Logout admin
        self.client.logout()

        # Login with new user's email and password
        login_response = self.client.post(
            self.login_url,
            {
                "email": "alice.smith@example.com",
                "password": "SecurePassword123!",
            },
        )
        self.assertRedirects(login_response, self.backlog_url)

        new_user = self.User.objects.get(username="alicesmith")
        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(new_user.pk),
        )

    # -------------------------------------------------------------------------
    # AC10: The new account is included in registered user accounts list.
    # -------------------------------------------------------------------------
    def test_newly_registered_user_appears_in_user_accounts_list(self):
        self.client.force_login(self.admin_user)
        self.client.post(self.register_url, self.valid_registration_data)

        accounts_response = self.client.get(self.user_accounts_url)
        self.assertEqual(accounts_response.status_code, 200)
        self.assertTemplateUsed(
            accounts_response,
            "accounts/user_accounts.html",
        )
        self.assertContains(accounts_response, "Alice Smith")
        self.assertContains(accounts_response, "@alicesmith")
        self.assertContains(accounts_response, "alice.smith@example.com")
        self.assertContains(accounts_response, "Team member")
        self.assertContains(accounts_response, "Active")


class ViewUserAccountsTests(TestCase):
    """
    Automated unit tests for US-27: View user accounts.
    Tests all acceptance criteria for viewing the user-management area.
    """

    def setUp(self):
        self.User = get_user_model()
        self.admin_user = self.User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="User",
        )
        self.regular_user = self.User.objects.create_user(
            username="regular_member",
            email="member@example.com",
            password="MemberPassword123!",
            first_name="Regular",
            last_name="Member",
            is_staff=False,
            is_superuser=False,
        )
        self.user_accounts_url = reverse("accounts:user_accounts")
        self.backlog_url = reverse("backlog:product_backlog")

    # -------------------------------------------------------------------------
    # AC1: Admin can access the user-management area.
    # -------------------------------------------------------------------------
    def test_admin_can_access_user_management_area(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/user_accounts.html")

    def test_regular_user_cannot_access_user_management_area(self):
        self.client.force_login(self.regular_user)
        response = self.client.get(self.user_accounts_url)
        self.assertRedirects(response, self.backlog_url)
        
    def test_anonymous_user_cannot_access_user_management_area(self):
        response = self.client.get(self.user_accounts_url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.user_accounts_url}")

    # -------------------------------------------------------------------------
    # AC2 & AC3: Registered users, names, and emails are displayed.
    # -------------------------------------------------------------------------
    def test_registered_users_names_and_emails_are_displayed(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        
        # Check Admin User details
        self.assertContains(response, "Admin User")
        self.assertContains(response, "@admin_user")
        self.assertContains(response, "admin@example.com")
        
        # Check Regular Member details
        self.assertContains(response, "Regular Member")
        self.assertContains(response, "@regular_member")
        self.assertContains(response, "member@example.com")

    # -------------------------------------------------------------------------
    # AC4: User roles are displayed.
    # -------------------------------------------------------------------------
    def test_user_roles_are_displayed(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        
        self.assertContains(response, "Administrator")
        self.assertContains(response, "Team member")

    # -------------------------------------------------------------------------
    # AC5: Passwords are never displayed.
    # -------------------------------------------------------------------------
    def test_passwords_are_never_displayed(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        form = response.context["form"]
        self.assertIn("password", form.errors)
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    def test_common_password_fails_security_requirements(self):
        self.client.force_login(self.admin_user)
        invalid_data = self.valid_registration_data.copy()
        invalid_data["password"] = "password123"
        invalid_data["password_confirm"] = "password123"

        response = self.client.post(self.register_url, invalid_data)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertIn("password", form.errors)
        self.assertFalse(
            self.User.objects.filter(username="alicesmith").exists()
        )

    # -------------------------------------------------------------------------
    # AC8: The new account is successfully saved in the database.
    # -------------------------------------------------------------------------
    def test_successful_registration_saves_user_in_database(self):
        self.client.force_login(self.admin_user)
        initial_count = self.User.objects.count()

        response = self.client.post(
            self.register_url,
            self.valid_registration_data,
        )

        self.assertRedirects(response, self.user_accounts_url)
        self.assertEqual(self.User.objects.count(), initial_count + 1)

        user = self.User.objects.get(username="alicesmith")
        self.assertEqual(user.first_name, "Alice")
        self.assertEqual(user.last_name, "Smith")
        self.assertEqual(user.email, "alice.smith@example.com")
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_successful_registration_sets_staff_for_owner_role(self):
        self.client.force_login(self.admin_user)
        owner_data = self.valid_registration_data.copy()
        owner_data["username"] = "bob_owner"
        owner_data["email"] = "bob@example.com"
        owner_data["role"] = "owner"

        response = self.client.post(self.register_url, owner_data)
        self.assertRedirects(response, self.user_accounts_url)

        user = self.User.objects.get(username="bob_owner")
        self.assertTrue(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_successful_registration_sets_superuser_for_admin_role(self):
        self.client.force_login(self.admin_user)
        admin_data = self.valid_registration_data.copy()
        admin_data["username"] = "carol_admin"
        admin_data["email"] = "carol@example.com"
        admin_data["role"] = "admin"

        response = self.client.post(self.register_url, admin_data)
        self.assertRedirects(response, self.user_accounts_url)

        user = self.User.objects.get(username="carol_admin")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    # -------------------------------------------------------------------------
    # AC9: Newly registered user can use email and password to log in.
    # -------------------------------------------------------------------------
    def test_newly_registered_user_can_log_in(self):
        self.client.force_login(self.admin_user)
        self.client.post(self.register_url, self.valid_registration_data)

        # Logout admin
        self.client.logout()

        # Login with new user's email and password
        login_response = self.client.post(
            self.login_url,
            {
                "email": "alice.smith@example.com",
                "password": "SecurePassword123!",
            },
        )
        self.assertRedirects(login_response, self.backlog_url)

        new_user = self.User.objects.get(username="alicesmith")
        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(new_user.pk),
        )

    # -------------------------------------------------------------------------
    # AC10: The new account is included in registered user accounts list.
    # -------------------------------------------------------------------------
    def test_newly_registered_user_appears_in_user_accounts_list(self):
        self.client.force_login(self.admin_user)
        self.client.post(self.register_url, self.valid_registration_data)

        accounts_response = self.client.get(self.user_accounts_url)
        self.assertEqual(accounts_response.status_code, 200)
        self.assertTemplateUsed(
            accounts_response,
            "accounts/user_accounts.html",
        )
        self.assertContains(accounts_response, "Alice Smith")
        self.assertContains(accounts_response, "@alicesmith")
        self.assertContains(accounts_response, "alice.smith@example.com")
        self.assertContains(accounts_response, "Team member")
        self.assertContains(accounts_response, "Active")


class ViewUserAccountsTests(TestCase):
    """
    Automated unit tests for US-27: View user accounts.
    Tests all acceptance criteria for viewing the user-management area.
    """

    def setUp(self):
        self.User = get_user_model()
        self.admin_user = self.User.objects.create_superuser(
            username="admin_user",
            email="admin@example.com",
            password="AdminPassword123!",
            first_name="Admin",
            last_name="User",
        )
        self.regular_user = self.User.objects.create_user(
            username="regular_member",
            email="member@example.com",
            password="MemberPassword123!",
            first_name="Regular",
            last_name="Member",
            is_staff=False,
            is_superuser=False,
        )
        self.user_accounts_url = reverse("accounts:user_accounts")
        self.backlog_url = reverse("backlog:product_backlog")

    # -------------------------------------------------------------------------
    # AC1: Admin can access the user-management area.
    # -------------------------------------------------------------------------
    def test_admin_can_access_user_management_area(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/user_accounts.html")

    def test_regular_user_cannot_access_user_management_area(self):
        self.client.force_login(self.regular_user)
        response = self.client.get(self.user_accounts_url)
        self.assertRedirects(response, self.backlog_url)
        
    def test_anonymous_user_cannot_access_user_management_area(self):
        response = self.client.get(self.user_accounts_url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.user_accounts_url}")

    # -------------------------------------------------------------------------
    # AC2 & AC3: Registered users, names, and emails are displayed.
    # -------------------------------------------------------------------------
    def test_registered_users_names_and_emails_are_displayed(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        
        # Check Admin User details
        self.assertContains(response, "Admin User")
        self.assertContains(response, "@admin_user")
        self.assertContains(response, "admin@example.com")
        
        # Check Regular Member details
        self.assertContains(response, "Regular Member")
        self.assertContains(response, "@regular_member")
        self.assertContains(response, "member@example.com")

    # -------------------------------------------------------------------------
    # AC4: User roles are displayed.
    # -------------------------------------------------------------------------
    def test_user_roles_are_displayed(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        
        self.assertContains(response, "Administrator")
        self.assertContains(response, "Team member")

    # -------------------------------------------------------------------------
    # AC5: Passwords are never displayed.
    # -------------------------------------------------------------------------
    def test_passwords_are_never_displayed(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(self.user_accounts_url)
        
        # Raw passwords should not be in the HTML
        self.assertNotContains(response, "AdminPassword123!")
        self.assertNotContains(response, "MemberPassword123!")
        
        # Hashed passwords should also not be rendered in the HTML
        self.assertNotContains(response, self.admin_user.password)
        self.assertNotContains(response, self.regular_user.password)


class ResetPasswordTests(TestCase):
    """
    Automated unit tests for US-11: Password reset for users.
    Tests all acceptance criteria for resetting a password.
    """

    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.create_user(
            username="reset_user",
            email="reset@example.com",
            password="OldPassword123!",
        )
        self.reset_url = reverse("accounts:reset_password")
        self.login_url = reverse("accounts:login")
        self.backlog_url = reverse("backlog:product_backlog")

    # -------------------------------------------------------------------------
    # AC1: User can access the password reset function.
    # -------------------------------------------------------------------------
    def test_user_can_access_password_reset_page(self):
        response = self.client.get(self.reset_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/reset_password.html")
        self.assertContains(response, 'name="email"')
        self.assertContains(response, 'name="new_password"')
        self.assertContains(response, 'name="confirm_password"')

    # -------------------------------------------------------------------------
    # AC2: User can securely set a new password.
    # -------------------------------------------------------------------------
    def test_user_can_set_new_password_securely(self):
        response = self.client.post(
            self.reset_url,
            {
                "email": "reset@example.com",
                "new_password": "NewSecurePassword123!",
                "confirm_password": "NewSecurePassword123!",
            },
        )
        # Should redirect to login on success
        self.assertRedirects(response, self.login_url)

    def test_passwords_must_match(self):
        response = self.client.post(
            self.reset_url,
            {
                "email": "reset@example.com",
                "new_password": "NewSecurePassword123!",
                "confirm_password": "DifferentPassword123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "confirm_password",
            "Passwords do not match.",
        )

    # -------------------------------------------------------------------------
    # AC3: The existing password is not displayed to the user.
    # -------------------------------------------------------------------------
    def test_existing_password_is_not_displayed(self):
        response = self.client.get(self.reset_url)
        self.assertNotContains(response, "OldPassword123!")
        self.assertNotContains(response, self.user.password)

    # -------------------------------------------------------------------------
    # AC4: The new password is securely stored.
    # -------------------------------------------------------------------------
    def test_new_password_is_securely_stored(self):
        self.client.post(
            self.reset_url,
            {
                "email": "reset@example.com",
                "new_password": "NewSecurePassword123!",
                "confirm_password": "NewSecurePassword123!",
            },
        )
        self.user.refresh_from_db()
        # Raw password should not be stored
        self.assertNotEqual(self.user.password, "NewSecurePassword123!")
        # But the hash should match the new password
        self.assertTrue(self.user.check_password("NewSecurePassword123!"))

    # -------------------------------------------------------------------------
    # AC5: User can log in using the new password.
    # -------------------------------------------------------------------------
    def test_user_can_login_with_new_password(self):
        self.client.post(
            self.reset_url,
            {
                "email": "reset@example.com",
                "new_password": "NewSecurePassword123!",
                "confirm_password": "NewSecurePassword123!",
            },
        )
        
        # Try to log in with the old password (should fail)
        login_fail_response = self.client.post(
            self.login_url,
            {
                "email": "reset@example.com",
                "password": "OldPassword123!",
            },
        )
        self.assertContains(login_fail_response, "Invalid email or password.")
        self.assertNotIn("_auth_user_id", self.client.session)
        
        # Try to log in with the new password (should succeed)
        login_success_response = self.client.post(
            self.login_url,
            {
                "email": "reset@example.com",
                "password": "NewSecurePassword123!",
            },
        )
        self.assertRedirects(login_success_response, self.backlog_url)
        self.assertEqual(
            self.client.session.get("_auth_user_id"),
            str(self.user.pk),
        )
