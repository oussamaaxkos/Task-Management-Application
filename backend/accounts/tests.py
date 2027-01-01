from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class RegistrationTest(TestCase):
    def test_logout_redirects_to_login(self):
        user = get_user_model().objects.create_user(
            username="existing",
            email="person@example.com",
            password="A-strong-password-123",
        )
        self.client.force_login(user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("login"))

    def test_login_uses_email_instead_of_username(self):
        get_user_model().objects.create_user(
            username="account@example.net",
            email="person@example.com",
            password="A-strong-password-123",
        )

        response = self.client.post(
            reverse("login"),
            {"username": "PERSON@example.com", "password": "A-strong-password-123"},
        )
        self.assertRedirects(response, reverse("dashboard"))

        self.client.logout()
        response = self.client.post(
            reverse("login"),
            {"username": "account@example.net", "password": "A-strong-password-123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_registration_requires_email(self):
        response = self.client.post(
            "/accounts/register/",
            {
                "username": "newuser",
                "password1": "A-strong-password-123",
                "password2": "A-strong-password-123",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="newuser").exists())

    def test_password_reset_sends_email_for_active_account(self):
        get_user_model().objects.create_user(
            username="existing",
            email="person@example.com",
            password="A-strong-password-123",
        )

        response = self.client.post(
            reverse("password_reset"),
            {"email": "person@example.com"},
        )

        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/accounts/reset/", mail.outbox[0].body)

    def test_password_reset_changes_password_with_valid_token(self):
        user = get_user_model().objects.create_user(
            username="existing",
            email="person@example.com",
            password="A-strong-password-123",
        )
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        response = self.client.post(
            reverse("password_reset_confirm", kwargs={"uidb64": uid, "token": token}),
            {
                "new_password1": "Another-strong-password-456",
                "new_password2": "Another-strong-password-456",
            },
        )

        user.refresh_from_db()
        self.assertRedirects(response, reverse("password_reset_complete"))
        self.assertTrue(user.check_password("Another-strong-password-456"))

    def test_registration_requires_email_and_sends_verification(self):
        response = self.client.post(
            "/accounts/register/",
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "A-strong-password-123",
                "password2": "A-strong-password-123",
            },
        )

        user = get_user_model().objects.get(username="newuser")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(user.is_active)
        self.assertEqual(user.email, "newuser@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/accounts/verify-email/", mail.outbox[0].body)

    def test_verification_link_activates_account(self):
        user = get_user_model().objects.create_user(
            username="newuser",
            email="newuser@example.com",
            password="A-strong-password-123",
            is_active=False,
        )
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        response = self.client.get(f"/accounts/verify-email/{uid}/{token}/")

        user.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(user.is_active)

    def test_duplicate_email_is_rejected(self):
        get_user_model().objects.create_user(
            username="existing",
            email="person@example.com",
            password="A-strong-password-123",
        )

        response = self.client.post(
            "/accounts/register/",
            {
                "username": "newuser",
                "email": "PERSON@example.com",
                "password1": "A-strong-password-123",
                "password2": "A-strong-password-123",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="newuser").exists())
