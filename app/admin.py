from django.contrib import admin

from .models import Appointment, Doctor, Patient, Slot

admin.site.register([Doctor, Patient, Slot, Appointment])