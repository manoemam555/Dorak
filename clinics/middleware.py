from django.shortcuts import render

# Every other page is blocked when the subscription expires
OPEN_PATHS = ("/login/", "/logout/", "/admin/", "/c/", "/t/")


class SubscriptionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if (
            user.is_authenticated
            and user.clinic
            and not request.path.startswith(OPEN_PATHS)
            and not user.clinic.is_active()
        ):
            return render(request, "expired.html", status=402)
        return self.get_response(request)