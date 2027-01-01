
# Create your tests here.
from datetime import date
from accounts.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from .models import Clinic, Patient, Visit


class ModelTests(TestCase):
    def setUp(self):
        self.a = Clinic.objects.create(name="A", slug="a")
        self.b = Clinic.objects.create(name="B", slug="b")
        self.patient = Patient.objects.create(
            clinic=self.a, name="سارة", phone="01000000000"
        )

    def test_same_name_different_spelling_is_rejected(self):
        with self.assertRaises(IntegrityError):
            Patient.objects.create(
                clinic=self.a, name="ساره", phone="01000000000"
            )

    def test_patient_cannot_visit_another_clinic(self):
        with self.assertRaises(ValidationError):
            Visit.objects.create(
                clinic=self.b, patient=self.patient,
                date=date.today(), queue_number=1,
            )

    def test_queue_number_cannot_repeat(self):
        data = dict(
            clinic=self.a, patient=self.patient,
            date=date.today(), queue_number=1,
        )
        Visit.objects.create(**data)
        with self.assertRaises(IntegrityError):
            Visit.objects.create(**data)


class IsolationTests(TestCase):
    def setUp(self):
        a = Clinic.objects.create(name="A", slug="a")
        b = Clinic.objects.create(name="B", slug="b")
        user = User.objects.create_user(
            "sec_a", password="Str0ng-Test-Pass!", clinic=a, role="secretary"
        )
        Patient.objects.create(clinic=a, name="Mine", phone="0101")
        self.other = Patient.objects.create(clinic=b, name="Other", phone="0102")
        self.url = f"/patients/{self.other.pk}/"
        self.client.force_login(user)

    def test_list_hides_other_clinic(self):
        response = self.client.get("/patients/")
        self.assertContains(response, "Mine")
        self.assertNotContains(response, "Other")

    def test_cannot_open_other_patient(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_cannot_edit_other_patient(self):
        response = self.client.post(self.url, {"name": "Hacked", "phone": "1"})
        self.assertEqual(response.status_code, 404)
        self.other.refresh_from_db()
        self.assertEqual(self.other.name, "Other")

    def test_anonymous_is_redirected(self):
        self.client.logout()
        self.assertEqual(self.client.get("/patients/").status_code, 302)