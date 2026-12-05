from datetime import date, time, timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from .models import Appointment, Doctor, Patient, Slot


class HospitalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.doctor = Doctor.objects.create(name="Mukamana", specialty="Cardiology", room="A1", fee=15000)
        cls.patient = Patient.objects.create(name="Eric", phone="0788000001")
        cls.other = Patient.objects.create(name="Diane", phone="0788000002")
        cls.slot = Slot.objects.create(doctor=cls.doctor, date=date.today() + timedelta(days=1),
                                       start_time=time(9, 0), end_time=time(9, 30))

    def test_pages_render(self):
        for url in ["/", "/doctors/", "/patients/", "/slots/", "/appointments/", "/slots/new/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_create_slot(self):
        response = self.client.post("/slots/new/", {"doctor": self.doctor.pk,
                                                    "date": (date.today() + timedelta(days=2)).isoformat(),
                                                    "start_time": "10:00", "end_time": "10:30"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Slot.objects.count(), 2)

    def test_slot_time_validation(self):
        response = self.client.post("/slots/new/", {"doctor": self.doctor.pk,
                                                    "date": (date.today() + timedelta(days=2)).isoformat(),
                                                    "start_time": "11:00", "end_time": "10:00"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Slot.objects.count(), 1)
        self.assertContains(response, "End time must be after start time")

    def test_past_slot_rejected(self):
        response = self.client.post("/slots/new/", {"doctor": self.doctor.pk,
                                                    "date": (date.today() - timedelta(days=1)).isoformat(),
                                                    "start_time": "09:00", "end_time": "09:30"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Slot.objects.count(), 1)

    def test_book_slot(self):
        response = self.client.post("/slots/%s/book/" % self.slot.pk, {"patient": self.patient.pk, "reason": "Chest pain"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 1)
        self.slot.refresh_from_db()
        self.assertTrue(self.slot.booked)

    def test_double_booking_rejected(self):
        self.client.post("/slots/%s/book/" % self.slot.pk, {"patient": self.patient.pk})
        response = self.client.post("/slots/%s/book/" % self.slot.pk, {"patient": self.other.pk})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_cancel_releases_slot(self):
        self.client.post("/slots/%s/book/" % self.slot.pk, {"patient": self.patient.pk})
        appointment = Appointment.objects.get()
        self.client.post("/appointments/%s/" % appointment.pk, {"action": "cancel"})
        appointment.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertEqual(appointment.status, "cancelled")
        self.assertFalse(self.slot.booked)

    def test_status_flow(self):
        self.client.post("/slots/%s/book/" % self.slot.pk, {"patient": self.patient.pk})
        appointment = Appointment.objects.get()
        self.client.post("/appointments/%s/" % appointment.pk, {"action": "complete"})
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, "requested")
        self.client.post("/appointments/%s/" % appointment.pk, {"action": "confirm"})
        self.client.post("/appointments/%s/" % appointment.pk, {"action": "complete"})
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, "completed")

    def test_seed_is_idempotent(self):
        out = StringIO()
        call_command("seed", stdout=out)
        first = Slot.objects.count()
        call_command("seed", stdout=out)
        self.assertEqual(Slot.objects.count(), first)
        self.assertGreaterEqual(Doctor.objects.count(), 4)