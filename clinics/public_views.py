from django.core.cache import cache
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.conf import settings
from .models import Clinic, Visit
from .services import BookingError, add_to_queue
from .views import BookingForm


def too_many_requests(request):
    # Allow 10 booking attempts per hour for each IP
    key = f"book:{request.META.get('REMOTE_ADDR')}"
    cache.add(key, 0, 3600)
    return cache.incr(key) > settings.BOOKING_LIMIT


def book(request, slug):
    clinic = get_object_or_404(Clinic, slug=slug)
    if not clinic.is_active():
        return HttpResponse("الحجز متوقف حالياً، كلّم العيادة", status=403)
    form = BookingForm(request.POST or None)

    if request.method == "POST":
        if too_many_requests(request):
            return HttpResponse("محاولات كتير، جرّب بعدين", status=429)
        if form.is_valid():
            try:
                visit = add_to_queue(clinic, **form.cleaned_data)
            except BookingError:
                # Generic message: do not reveal who is already booked
                form.add_error(None, "مقدرناش نكمل الحجز، كلّم العيادة")
            else:
                return redirect("track", token=visit.token)

    return render(request, "book.html", {"clinic": clinic, "form": form})


@never_cache
def track(request, token):
    visit = get_object_or_404(Visit, token=token)
    visits = Visit.objects.filter(clinic=visit.clinic, date=visit.date)
    current = visits.filter(status="current").first()
    ahead = visits.filter(
        status="waiting", queue_number__lt=visit.queue_number
    ).count()
    return render(request, "track.html", {
        "visit": visit,
        "current": current,
        "ahead": ahead,
        "today": visit.date == timezone.localdate(),
    })