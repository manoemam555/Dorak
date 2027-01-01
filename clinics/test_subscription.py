from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts.models import User

from .models import Clinic


class SubscriptionTests(TestCase):
    def setUp(self):
        self.clinic = Clinic.objects.create(name="A", slug="a")
        self.user = User.objects.create_user(
            "sec", password="Str0ng-Test-Pass!",
            clinic=self.clinic, role="secretary",
        )
        self.client.force_login(self.user)

    def expire(self, days_ago):
        self.clinic.paid_until = timezone.localdate() - timedelta(days=days_ago)
        self.clinic.save()

    def test_new_clinic_gets_trial(self):
        self.assertTrue(self.clinic.is_active())

    def test_grace_period(self):
        self.expire(5)
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)

    def test_expired_blocks_staff(self):
        self.expire(6)
        self.assertEqual(self.client.get("/dashboard/").status_code, 402)
        self.assertEqual(self.client.post("/queue/next/").status_code, 402)

    def test_expired_blocks_public_booking(self):
        self.expire(6)
        self.assertEqual(self.client.get("/c/a/").status_code, 403)

    def test_logout_still_works(self):
        self.expire(6)
        self.assertEqual(self.client.post("/logout/").status_code, 302)

    def test_staff_cannot_open_admin(self):
        response = self.client.get("/admin/clinics/clinic/")
        self.assertEqual(response.status_code, 302)