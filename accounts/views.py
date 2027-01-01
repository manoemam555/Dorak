from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render


@login_required
def dashboard(request):
    # Only clinic staff are allowed
    if not request.user.clinic or not request.user.role:
        raise PermissionDenied
    return render(request, "dashboard.html")


@login_required
def summary(request):
    # Money summary is for the clinic's doctor only
    if not request.user.clinic or request.user.role != "doctor":
        raise PermissionDenied
    return render(request, "summary.html")