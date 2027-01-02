from django.core.cache import cache

from .models import Clinic, Visit
from .services import add_to_queue
from django.test import Client, TestCase, override_settings

class PublicTests(TestCase):
    def setUp(self):
        cache.clear()
        self.clinic = Clinic.objects.create(name="Clinic", slug="a")
        self.data = {"name": "Zzsecond", "phone": "01000000002"}

    def test_booking_redirects_to_tracking(self):
        response = self.client.post("/c/a/", self.data)
        visit = Visit.objects.get()
        self.assertRedirects(response, f"/t/{visit.token}/")

    def test_tracking_counts_without_names(self):
        add_to_queue(self.clinic, "Zzfirst", "01000000001")
        visit = add_to_queue(self.clinic, **self.data)
        response = self.client.get(f"/t/{visit.token}/")
        self.assertEqual(response.context["ahead"], 1)
        self.assertNotContains(response, "Zzfirst")
        self.assertNotContains(response, "01000000001")

    def test_duplicate_does_not_leak_link(self):
        visit = add_to_queue(self.clinic, **self.data)
        response = self.client.post("/c/a/", self.data)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, visit.token)
    @override_settings(BOOKING_LIMIT=10)
    def test_rate_limit(self):
        for _ in range(10):
            self.client.post("/c/a/", {})
        response = self.client.post("/c/a/", self.data)
        self.assertEqual(response.status_code, 429)

    def test_unknown_links(self):
        self.assertEqual(self.client.get("/c/nope/").status_code, 404)
        self.assertEqual(self.client.get("/t/nope/").status_code, 404)

    def test_csrf_is_required(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/c/a/", self.data).status_code, 403)