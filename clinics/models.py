from django.db import models

# Create your models here.
import secrets

from django.core.exceptions import ValidationError
from django.db import models
from datetime import timedelta

from django.utils import timezone

def make_token():
    # Random, hard-to-guess code for the patient's tracking link
    return secrets.token_urlsafe(16)


def normalize_name(name):
    # Unify common Arabic spelling differences
    text = " ".join(name.split()).translate(str.maketrans("ةأإآى", "هاااي"))
    # Remove Arabic diacritics
    return "".join(c for c in text if not "\u064b" <= c <= "\u0652")
GRACE_DAYS = 5

def trial_end():
    # New clinics get a 30-day free trial
    return timezone.localdate() + timedelta(days=30)
class Clinic(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    paid_until = models.DateField(null=True, blank=True, default=trial_end)

    daily_limit = models.PositiveIntegerField(default=50)

    def __str__(self):
        return self.name

    def is_active(self):
        if self.paid_until is None:
            return False
        return timezone.localdate() <= self.paid_until + timedelta(days=GRACE_DAYS)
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
        self.normalized_name = normalize_name(self.name)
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
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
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