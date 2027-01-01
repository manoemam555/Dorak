from datetime import timedelta
from threading import Barrier, Thread

from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from .models import Clinic, Patient, Visit
from .services import BookingError, add_to_queue
from .views import BookingForm


class QueueTests(TestCase):
    def setUp(self):
        self.clinic = Clinic.objects.create(name="A", slug="a", daily_limit=2)

    def test_numbers_increase(self):
        first = add_to_queue(self.clinic, "Ali", "01000000001")
        second = add_to_queue(self.clinic, "Omar", "01000000002")
        self.assertEqual((first.queue_number, second.queue_number), (1, 2))

    def test_returning_patient_is_not_duplicated(self):
        visit = add_to_queue(self.clinic, "سارة", "01000000001")
        visit.date = timezone.localdate() - timedelta(days=1)
        visit.save()
        add_to_queue(self.clinic, "ساره", "01000000001")
        self.assertEqual(Patient.objects.count(), 1)
        self.assertEqual(Visit.objects.count(), 2)

    def test_same_patient_not_twice_today(self):
        add_to_queue(self.clinic, "Ali", "01000000001")
        with self.assertRaises(BookingError):
            add_to_queue(self.clinic, "Ali", "01000000001")

    def test_daily_limit(self):
        add_to_queue(self.clinic, "Ali", "01000000001")
        add_to_queue(self.clinic, "Omar", "01000000002")
        with self.assertRaises(BookingError):
            add_to_queue(self.clinic, "Mona", "01000000003")

    def test_phone_validation(self):
        good = BookingForm({"name": "Ali", "phone": "٠١٠٠٠٠٠٠٠٠١"})
        bad = BookingForm({"name": "Ali", "phone": "123"})
        self.assertTrue(good.is_valid())
        self.assertFalse(bad.is_valid())


class ConcurrencyTests(TransactionTestCase):
    def test_no_repeated_numbers(self):
        clinic = Clinic.objects.create(name="A", slug="a")
        barrier = Barrier(5)
        numbers = []

        def book(i):
            try:
                barrier.wait()  # start all bookings together
                visit = add_to_queue(clinic, f"P{i}", f"0100000000{i}")
                numbers.append(visit.queue_number)
            finally:
                connection.close()

        threads = [Thread(target=book, args=(i,)) for i in range(5)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(sorted(numbers), [1, 2, 3, 4, 5])