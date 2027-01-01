from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.forms import modelform_factory
from django.shortcuts import get_object_or_404, redirect, render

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