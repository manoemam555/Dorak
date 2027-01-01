
# Create your tests here.
from datetime import date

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