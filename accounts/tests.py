from django.test import TestCase

from clinics.models import Clinic

from .models import User

PASSWORD = "Str0ng-Test-Pass!"


class AuthTests(TestCase):
    def setUp(self):
        clinic = Clinic.objects.create(name="A", slug="a")
        self.doctor = User.objects.create_user(
            "doc", password=PASSWORD, clinic=clinic, role="doctor"
        )
        self.secretary = User.objects.create_user(
            "sec", password=PASSWORD, clinic=clinic, role="secretary"
        )

    def test_anonymous_is_redirected(self):
        response = self.client.get("/dashboard/")
        self.assertRedirects(response, "/login/?next=/dashboard/")

    def test_secretary_cannot_see_summary(self):
        self.client.force_login(self.secretary)
        self.assertEqual(self.client.get("/summary/").status_code, 403)

    def test_doctor_can_see_summary(self):
        self.client.force_login(self.doctor)
        self.assertEqual(self.client.get("/summary/").status_code, 200)

    def test_user_without_clinic_is_blocked(self):
        user = User.objects.create_user("x", password=PASSWORD)
        self.client.force_login(user)
        self.assertEqual(self.client.get("/dashboard/").status_code, 403)

    def test_lockout_after_failed_attempts(self):
        for _ in range(5):
            self.client.post("/login/", {"username": "sec", "password": "bad"})
        response = self.client.post(
            "/login/", {"username": "sec", "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 429)