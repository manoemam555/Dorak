from django.test import Client, TestCase

from accounts.models import User

from .models import Clinic
from .services import add_to_queue, call_next


class DashboardTests(TestCase):
    def setUp(self):
        self.clinic = Clinic.objects.create(name="A", slug="a")
        other = Clinic.objects.create(name="B", slug="b")
        self.user = User.objects.create_user(
            "sec", password="Str0ng-Test-Pass!",
            clinic=self.clinic, role="secretary",
        )
        self.v1 = add_to_queue(self.clinic, "Ali", "01000000001")
        self.v2 = add_to_queue(self.clinic, "Omar", "01000000002")
        self.other = add_to_queue(other, "Mona", "01000000003")
        self.client.force_login(self.user)

    def status(self, visit):
        visit.refresh_from_db()
        return visit.status

    def test_next_moves_in_order(self):
        call_next(self.clinic, 0)
        call_next(self.clinic, self.v1.pk)
        self.assertEqual(self.status(self.v1), "done")
        self.assertEqual(self.status(self.v2), "current")

    def test_double_click_does_not_skip(self):
        call_next(self.clinic, 0)
        call_next(self.clinic, 0)
        self.assertEqual(self.status(self.v1), "current")
        self.assertEqual(self.status(self.v2), "waiting")

    def test_absent_and_cancel(self):
        call_next(self.clinic, 0)
        self.client.post(f"/queue/{self.v1.pk}/absent/")
        self.client.post(f"/queue/{self.v2.pk}/cancel/")
        self.assertEqual(self.status(self.v1), "absent")
        self.assertEqual(self.status(self.v2), "cancelled")

    def test_other_clinic_is_protected(self):
        response = self.client.post(f"/queue/{self.other.pk}/cancel/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.status(self.other), "waiting")

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get("/queue/next/").status_code, 405)

    def test_csrf_is_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post("/queue/next/").status_code, 403)

        def test_dashboard_page_opens(self):
            call_next(self.clinic, 0)
            response = self.client.get("/dashboard/")
            self.assertContains(response, "Ali")
            self.assertContains(response, "Omar")
            self.assertNotContains(response, "Mona")