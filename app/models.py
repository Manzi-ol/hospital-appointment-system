from datetime import date

from django.core.exceptions import ValidationError
from django.db import models


class Doctor(models.Model):
    name = models.CharField(max_length=80)
    specialty = models.CharField(max_length=60)
    room = models.CharField(max_length=20)
    fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    def __str__(self):
        return "Dr. %s (%s)" % (self.name, self.specialty)


class Patient(models.Model):
    GENDERS = [("F", "Female"), ("M", "Male"), ("O", "Other")]
    name = models.CharField(max_length=80)
    phone = models.CharField(max_length=20)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDERS, default="F")

    def __str__(self):
        return self.name


class Slot(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="slots")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    booked = models.BooleanField(default=False)

    class Meta:
        ordering = ["date", "start_time"]
        constraints = [models.UniqueConstraint(fields=["doctor", "date", "start_time"], name="unique_doctor_slot")]

    def clean(self):
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError("End time must be after start time.")
        if self.date and self.date < date.today():
            raise ValidationError("Cannot create a slot in the past.")

    def __str__(self):
        return "%s %s %s" % (self.doctor.name, self.date, self.start_time)


class Appointment(models.Model):
    STATUS = [("requested", "Requested"), ("confirmed", "Confirmed"), ("completed", "Completed"),
              ("cancelled", "Cancelled")]
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="appointments")
    slot = models.OneToOneField(Slot, on_delete=models.PROTECT, related_name="appointment")
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="requested")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.slot_id and self.slot.booked and not Appointment.objects.filter(pk=self.pk).exists():
            raise ValidationError("That slot has already been booked.")
        if self.slot_id and self.slot.date < date.today():
            raise ValidationError("That slot is in the past.")

    def __str__(self):
        return "%s - %s" % (self.patient.name, self.slot)