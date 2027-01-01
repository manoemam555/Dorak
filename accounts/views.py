from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone

from clinics.models import Visit


@login_required
def dashboard(request):
    # Only clinic staff are allowed
    if not request.user.clinic or not request.user.role:
        raise PermissionDenied

    visits = (
        Visit.objects.filter(
            clinic=request.user.clinic, date=timezone.localdate()
        )
        .select_related("patient")
        .order_by("queue_number")
    )
    return render(request, "dashboard.html", {
        "current": visits.filter(status="current").first(),
        "waiting": visits.filter(status="waiting"),
    })


@login_required
def summary(request):
    # Money summary is for the clinic's doctor only
    if not request.user.clinic or request.user.role != "doctor":
        raise PermissionDenied
    return render(request, "summary.html")