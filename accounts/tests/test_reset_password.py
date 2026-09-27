from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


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
