from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.forms import modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
import re
from django import forms
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Visit
from .services import call_next, change_status
from .services import BookingError, add_to_queue
from .models import Patient

PatientForm = modelform_factory(Patient, fields=["name", "phone"])


def staff_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.clinic or not request.user.role:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


@staff_required
def patient_list(request):
    # Only this clinic's patients
    patients = Patient.objects.filter(clinic=request.user.clinic)
    return render(request, "patients.html", {"patients": patients})


@staff_required
def patient_edit(request, pk):
    # Another clinic's patient gives 404
    patient = get_object_or_404(Patient, pk=pk, clinic=request.user.clinic)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
            return redirect("patient_list")
        except IntegrityError:
            form.add_error(None, "This patient already exists")
    return render(request, "patient_edit.html", {"form": form})

class BookingForm(forms.Form):
    name = forms.CharField(max_length=100, label="الاسم")
    phone = forms.CharField(max_length=15, label="الموبايل")

    def clean_phone(self):
        # Convert Arabic digits to English digits
        digits = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
        phone = self.cleaned_data["phone"].translate(digits)
        if not re.fullmatch(r"01[0125][0-9]{8}", phone):
            raise forms.ValidationError("رقم موبايل غير صحيح")
        return phone


@staff_required
def queue_add(request):
    form = BookingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            visit = add_to_queue(request.user.clinic, **form.cleaned_data)
        except BookingError as error:
            form.add_error(None, str(error))
        else:
            messages.success(request, f"رقم الدور: {visit.queue_number}")
            return redirect("queue_add")
    return render(request, "queue_add.html", {"form": form})

@require_POST
@staff_required
def queue_next(request):
    value = request.POST.get("current", "")
    call_next(request.user.clinic, int(value) if value.isdecimal() else -1)
    return redirect("dashboard")


@require_POST
@staff_required
def queue_status(request, pk, status):
    change_status(request.user.clinic, pk, status)
    return redirect("dashboard")

@require_POST
@staff_required
def queue_paid(request, pk):
    # Only today's visits of this clinic
    visit = get_object_or_404(
        Visit, pk=pk, clinic=request.user.clinic, date=timezone.localdate()
    )
    visit.is_paid = request.POST.get("paid") == "1"
    visit.save()
    return redirect("dashboard")