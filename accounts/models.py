from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        DOCTOR = "doctor"
        SECRETARY = "secretary"

    clinic = models.ForeignKey(
        "clinics.Clinic", on_delete=models.PROTECT, null=True, blank=True
    )
    role = models.CharField(max_length=10, choices=Role.choices, blank=True)