from django.db import transaction
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Clinic, Patient, Visit, normalize_name


class BookingError(Exception):
    pass


@transaction.atomic
def add_to_queue(clinic, name, phone):
    # Lock the clinic row so bookings happen one at a time
    clinic = Clinic.objects.select_for_update().get(pk=clinic.pk)
    today = timezone.localdate()

    patient, _ = Patient.objects.get_or_create(
        clinic=clinic,
        phone=phone,
        normalized_name=normalize_name(name),
        defaults={"name": name},
    )

    visits = Visit.objects.filter(clinic=clinic, date=today)
    if visits.filter(patient=patient, status__in=["waiting", "current"]).exists():
        raise BookingError("المريض ده في الدور بالفعل")
    if visits.exclude(status="cancelled").count() >= clinic.daily_limit:
        raise BookingError("الحجز اكتمل النهارده")

    last = visits.aggregate(last=Max("queue_number"))["last"] or 0
    return Visit.objects.create(
        clinic=clinic, patient=patient, date=today, queue_number=last + 1
    )


@transaction.atomic
def call_next(clinic, expected_current):
    Clinic.objects.select_for_update().get(pk=clinic.pk)
    visits = Visit.objects.filter(clinic=clinic, date=timezone.localdate())
    current = visits.filter(status="current").first()

    # Ignore a double click or an outdated page
    if (current.pk if current else 0) != expected_current:
        return

    if current:
        current.status = "done"
        current.finished_at = timezone.now()  # visit ended
        current.save()

    waiting = visits.filter(status="waiting").order_by("queue_number").first()
    if waiting:
        waiting.status = "current"
        waiting.started_at = timezone.now()  # visit started
        waiting.save()


@transaction.atomic
def change_status(clinic, pk, new_status):
    Clinic.objects.select_for_update().get(pk=clinic.pk)
    visit = get_object_or_404(
        Visit, pk=pk, clinic=clinic, date=timezone.localdate()
    )
    # Only these changes are allowed
    allowed = {"absent": "current", "cancelled": "waiting"}
    if visit.status == allowed[new_status]:
        visit.status = new_status
        visit.save()