from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Count, Q
from clinics.models import Visit
from django.shortcuts import redirect
from django.views.csrf import csrf_failure as default_csrf_failure
@login_required
def dashboard(request):
    # Only clinic staff are allowed
    # The site owner has no clinic
    if request.user.is_superuser and not request.user.clinic:
        return redirect("/admin/")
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
        "done": visits.filter(status="done"),
    })


@login_required
def summary(request):
    # Money summary is for the clinic's doctor only
    if not request.user.clinic or request.user.role != "doctor":
        raise PermissionDenied

    stats = Visit.objects.filter(
        clinic=request.user.clinic, date=timezone.localdate()
    ).aggregate(
        total=Count("id", filter=~Q(status="cancelled")),
        done=Count("id", filter=Q(status="done")),
        absent=Count("id", filter=Q(status="absent")),
        cancelled=Count("id", filter=Q(status="cancelled")),
        paid=Count("id", filter=Q(is_paid=True) & ~Q(status="cancelled")),
    )
    return render(request, "summary.html", stats)

def csrf_failure(request, reason=""):
    # A stale login page: load a fresh one
    if request.path == "/login/":
        return redirect("login")
    return default_csrf_failure(request, reason)