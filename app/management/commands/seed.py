from datetime import date, time, timedelta

from django.core.management.base import BaseCommand

from app.models import Appointment, Doctor, Patient, Slot


class Command(BaseCommand):
    help = "Create demo clinic data."

    def handle(self, *args, **options):
        doctors = []
        for name, specialty, room, fee in [
            ("Mukamana", "Cardiology", "A1", 15000), ("Habimana", "Pediatrics", "B2", 10000),
            ("Uwase", "Dermatology", "C1", 12000), ("Ndayisaba", "General medicine", "D1", 8000)]:
            doctor, _ = Doctor.objects.get_or_create(name=name, defaults={
                "specialty": specialty, "room": room, "fee": fee})
            doctors.append(doctor)
        patients = []
        for index, name in enumerate(["Eric Niyonzima", "Diane Mukamana", "Jean Bosco", "Claudine Uwera",
                                      "Patrick Habimana", "Alice Ingabire", "Samuel Mugisha", "Grace Umutoni"]):
            patient, _ = Patient.objects.get_or_create(phone="07882000%02d" % (index + 1), defaults={
                "name": name, "dob": date(1990 + index % 15, 1 + index % 12, 1 + index % 27),
                "gender": "F" if index % 2 else "M"})
            patients.append(patient)
        for offset in range(3):
            day = date.today() + timedelta(days=offset)
            for doctor in doctors:
                for hour in (9, 10, 11):
                    Slot.objects.get_or_create(doctor=doctor, date=day, start_time=time(hour, 0), defaults={
                        "end_time": time(hour, 30)})
        open_slots = list(Slot.objects.filter(booked=False, date__gte=date.today())[:6])
        for index, slot in enumerate(open_slots):
            if not slot.booked:
                Appointment.objects.get_or_create(slot=slot, defaults={
                    "patient": patients[index % len(patients)], "reason": "Routine consultation",
                    "status": "requested" if index % 2 else "confirmed"})
                slot.booked = True
                slot.save(update_fields=["booked"])
        self.stdout.write("Seeded %d doctors, %d patients and %d slots." % (
            Doctor.objects.count(), Patient.objects.count(), Slot.objects.count()))