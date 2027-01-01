from django.db import transaction
from django.db.models import Max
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