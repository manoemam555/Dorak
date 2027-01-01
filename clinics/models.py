from django.db import models

# Create your models here.
import secrets

from django.core.exceptions import ValidationError
from django.db import models


def make_token():
    # Random, hard-to-guess code for the patient's tracking link
    return secrets.token_urlsafe(16)


class Clinic(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    paid_until = models.DateField(null=True, blank=True)
    daily_limit = models.PositiveIntegerField(default=50)

    def __str__(self):
        return self.name


class Patient(models.Model):
    clinic = models.ForeignKey(Clinic, on_delete=models.PROTECT)
    name = models.CharField(max_length=100)
    normalized_name = models.CharField(max_length=100, editable=False)
    phone = models.CharField(max_length=15)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["clinic", "phone", "normalized_name"],
                name="unique_patient_per_clinic",
            )
        ]

    def save(self, *args, **kwargs):
        # Unify common Arabic spelling differences before comparing
        table = str.maketrans("ةأإآى", "هاااي")
        text = " ".join(self.name.split()).translate(table)
        # Remove Arabic diacritics
        self.normalized_name = "".join(
            c for c in text if not "\u064b" <= c <= "\u0652"
        )
        super().save(*args, **kwargs)


class Visit(models.Model):
    class Status(models.TextChoices):
        WAITING = "waiting"
        CURRENT = "current"
        DONE = "done"
        ABSENT = "absent"
        CANCELLED = "cancelled"

    clinic = models.ForeignKey(Clinic, on_delete=models.PROTECT)
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT)
    date = models.DateField()
    queue_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.WAITING
    )
    is_paid = models.BooleanField(default=False)
    token = models.CharField(
        max_length=32, unique=True, default=make_token, editable=False
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["clinic", "date", "queue_number"],
                name="unique_queue_number_per_day",
            )
        ]

    def save(self, *args, **kwargs):
        # A visit must belong to the same clinic as its patient
        if self.patient.clinic_id != self.clinic_id:
            raise ValidationError("Patient belongs to another clinic")
        super().save(*args, **kwargs)