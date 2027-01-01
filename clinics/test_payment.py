from django.test import TestCase

from accounts.models import User

from .models import Clinic
from .services import add_to_queue


class PaymentTests(TestCase):
    def setUp(self):
        clinic = Clinic.objects.create(name="A", slug="a")
        other = Clinic.objects.create(name="B", slug="b")
        self.doctor = User.objects.create_user(
            "doc", password="Str0ng-Test-Pass!", clinic=clinic, role="doctor"
        )
        self.visit = add_to_queue(clinic, "Ali", "01000000001")
        self.other = add_to_queue(other, "Mona", "01000000002")
        self.client.force_login(self.doctor)

    def pay(self, visit, value):
        response = self.client.post(f"/queue/{visit.pk}/paid/", {"paid": value})
        visit.refresh_from_db()
        return response

    def test_mark_paid_and_unpaid(self):
        self.pay(self.visit, "1")
        self.assertTrue(self.visit.is_paid)
        self.pay(self.visit, "0")
        self.assertFalse(self.visit.is_paid)

    def test_cannot_pay_other_clinic(self):
        self.assertEqual(self.pay(self.other, "1").status_code, 404)
        self.assertFalse(self.other.is_paid)

    def test_summary_counts(self):
        self.pay(self.visit, "1")
        response = self.client.get("/summary/")
        self.assertEqual(response.context["total"], 1)
        self.assertEqual(response.context["paid"], 1)