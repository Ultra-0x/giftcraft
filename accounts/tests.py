from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(
    STORAGES={
        **settings.STORAGES,
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }
)
class PasswordVisibilityTests(TestCase):
    def test_login_password_field_has_visibility_toggle(self):
        response = self.client.get(reverse("accounts:login"))

        self.assertContains(response, 'data-password-toggle data-password-target="id_password"')
        self.assertContains(response, 'aria-label="Show password"')
        self.assertContains(response, 'class="bi bi-eye"')

    def test_staff_creation_password_field_has_visibility_toggle(self):
        user_model = get_user_model()
        admin = user_model.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(admin)

        response = self.client.get(reverse("accounts:staff_create"))

        self.assertContains(response, 'data-password-toggle data-password-target="id_password"')


@override_settings(
    STORAGES={
        **settings.STORAGES,
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }
)
class AdminLoginTests(TestCase):
    def test_admin_login_page_is_available(self):
        response = self.client.get(reverse("accounts:admin_login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Administrator sign in")
        self.assertContains(response, "Use staff login")

    def test_superuser_can_use_admin_login(self):
        user_model = get_user_model()
        admin = user_model.objects.create_superuser(
            username="super-admin",
            email="super-admin@example.com",
            password="test-password",
        )

        response = self.client.post(
            reverse("accounts:admin_login"),
            {"username": admin.username, "password": "test-password"},
        )

        self.assertRedirects(response, reverse("dashboard:home"))

    def test_regular_staff_cannot_use_admin_login(self):
        user_model = get_user_model()
        staff = user_model.objects.create_user(
            username="cashier",
            password="test-password",
        )
        from .models import StaffProfile

        StaffProfile.objects.create(user=staff, role=StaffProfile.ROLE_CASHIER)

        response = self.client.post(
            reverse("accounts:admin_login"),
            {"username": staff.username, "password": "test-password"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "does not have administrator access")
        self.assertFalse(response.wsgi_request.user.is_authenticated)
