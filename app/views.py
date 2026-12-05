from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from .models import Appointment, Doctor, Patient, Slot


def opts(items, selected=None):
    return [{"value": str(i.pk), "label": str(i), "selected": str(i.pk) == str(selected or "")} for i in items]


def form_page(request, title, fields, save, cancel):
    if request.method == "POST":
        data = {f["name"]: request.POST.get(f["name"], "").strip() for f in fields}
        try:
            messages.success(request, "Saved successfully.")
            return redirect(save(data))
        except (ValidationError, ValueError, IntegrityError) as exc:
            if hasattr(exc, "messages"):
                message = exc.messages[0]
            elif "UNIQUE constraint failed" in str(exc):
                message = "That record already exists."
            else:
                message = str(exc) or "Please check the form."
            messages.error(request, message)
            for field in fields:
                if field["name"] in data:
                    field["value"] = data[field["name"]]
    return render(request, "form.html", {"title": title, "fields": fields, "cancel": cancel})


def table(request, title, columns, rows, add_url=None, subtitle=""):
    return render(request, "list.html", {"title": title, "columns": columns, "rows": rows,
                                         "add_url": add_url, "subtitle": subtitle})


def home(request):
    today = date.today()
    upcoming = Slot.objects.filter(date__gte=today, booked=False)
    return render(request, "index.html", {
        "doctors": Doctor.objects.count(), "patients": Patient.objects.count(),
        "open_slots": upcoming.count(), "today_appointments": Appointment.objects.filter(slot__date=today).count(),
        "recent": Appointment.objects.select_related("patient", "slot", "slot__doctor").order_by("-id")[:6],
        "today": today,
    })


def doctors(request):
    rows = [{"cells": [d.name, d.specialty, d.room, d.fee]} for d in Doctor.objects.order_by("name")]
    return table(request, "Doctors", ["Name", "Specialty", "Room", "Fee (RWF)"], rows, "/doctors/new/",
                 "Consultants available for booking.")


def doctor_new(request):
    fields = [
        {"name": "name", "label": "Full name", "required": True},
        {"name": "specialty", "label": "Specialty", "required": True},
        {"name": "room", "label": "Room", "required": True},
        {"name": "fee", "label": "Consultation fee (RWF)", "type": "number", "step": "0.01", "value": "0"},
    ]

    def save(data):
        doctor = Doctor(**data)
        doctor.full_clean()
        doctor.save()
        return "/doctors/"
    return form_page(request, "New doctor", fields, save, "/doctors/")


def patients(request):
    rows = [{"cells": [p.name, p.phone, p.dob or "-", p.get_gender_display()]} for p in Patient.objects.order_by("name")]
    return table(request, "Patients", ["Name", "Phone", "Date of birth", "Gender"], rows, "/patients/new/",
                 "Patients registered at the clinic.")


def patient_new(request):
    fields = [
        {"name": "name", "label": "Full name", "required": True},
        {"name": "phone", "label": "Phone", "required": True},
        {"name": "dob", "label": "Date of birth", "type": "date"},
        {"name": "gender", "label": "Gender", "type": "select", "options": [
            {"value": "F", "label": "Female", "selected": True}, {"value": "M", "label": "Male"},
            {"value": "O", "label": "Other"}]},
    ]

    def save(data):
        patient = Patient(name=data["name"], phone=data["phone"], dob=data["dob"] or None, gender=data["gender"])
        patient.full_clean()
        patient.save()
        return "/patients/"
    return form_page(request, "New patient", fields, save, "/patients/")


def slots(request):
    show = request.GET.get("show", "open")
    queryset = Slot.objects.select_related("doctor")
    if show == "open":
        queryset = queryset.filter(booked=False, date__gte=date.today())
    elif show == "booked":
        queryset = queryset.filter(booked=True)
    rows = []
    for slot in queryset.order_by("date", "start_time")[:200]:
        actions = []
        if not slot.booked and slot.date >= date.today():
            actions.append({"label": "Book", "url": "/slots/%s/book/" % slot.pk})
        rows.append({"cells": [slot.doctor.name, slot.date, "%s - %s" % (slot.start_time.strftime("%H:%M"),
                        slot.end_time.strftime("%H:%M")), slot.doctor.room, "Booked" if slot.booked else "Open"],
                     "actions": actions})
    return table(request, "Appointment slots", ["Doctor", "Date", "Time", "Room", "Status"], rows, "/slots/new/",
                 "Open slots are ready to book.")


def slot_new(request):
    fields = [
        {"name": "doctor", "label": "Doctor", "type": "select", "options": opts(Doctor.objects.order_by("name"))},
        {"name": "date", "label": "Date", "type": "date", "required": True},
        {"name": "start_time", "label": "Start time", "type": "time", "required": True},
        {"name": "end_time", "label": "End time", "type": "time", "required": True},
    ]

    def save(data):
        slot = Slot(doctor_id=data["doctor"] or None, date=data["date"],
                    start_time=data["start_time"], end_time=data["end_time"])
        slot.full_clean()
        slot.save()
        return "/slots/"
    return form_page(request, "Publish a slot", fields, save, "/slots/")


def book(request, pk):
    slot = get_object_or_404(Slot.objects.select_related("doctor"), pk=pk)
    if slot.booked:
        messages.error(request, "That slot has already been booked.")
        return redirect("/slots/")
    if slot.date < date.today():
        messages.error(request, "That slot is in the past.")
        return redirect("/slots/")
    fields = [
        {"name": "patient", "label": "Patient", "type": "select",
         "options": opts(Patient.objects.order_by("name"))},
        {"name": "reason", "label": "Reason for visit", "type": "textarea"},
    ]

    def save(data):
        appointment = Appointment(patient_id=data["patient"] or None, slot=slot, reason=data["reason"])
        appointment.full_clean()
        appointment.save()
        slot.booked = True
        slot.save(update_fields=["booked"])
        return "/appointments/%s/" % appointment.pk
    return form_page(request, "Book with Dr. %s" % slot.doctor.name, fields, save, "/slots/")


def appointments(request):
    rows = [{"cells": [a.patient.name, "Dr. " + a.slot.doctor.name, a.slot.date,
                       a.slot.start_time.strftime("%H:%M"), a.get_status_display()],
             "actions": [{"label": "Open", "url": "/appointments/%s/" % a.pk}]}
            for a in Appointment.objects.select_related("patient", "slot", "slot__doctor").order_by("-id")]
    return table(request, "Appointments", ["Patient", "Doctor", "Date", "Time", "Status"], rows,
                 None, "Every booking and its current status.")


def appointment_detail(request, pk):
    appointment = get_object_or_404(Appointment.objects.select_related("patient", "slot", "slot__doctor"), pk=pk)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "confirm" and appointment.status == "requested":
            appointment.status = "confirmed"
            appointment.save(update_fields=["status"])
            messages.success(request, "Appointment confirmed.")
        elif action == "complete" and appointment.status == "confirmed":
            appointment.status = "completed"
            appointment.save(update_fields=["status"])
            messages.success(request, "Appointment completed.")
        elif action == "cancel" and appointment.status in ("requested", "confirmed"):
            appointment.status = "cancelled"
            appointment.save(update_fields=["status"])
            appointment.slot.booked = False
            appointment.slot.save(update_fields=["booked"])
            messages.success(request, "Appointment cancelled and slot released.")
        else:
            messages.error(request, "That action is not allowed from the current status.")
        return redirect("/appointments/%s/" % pk)
    pairs = [
        ("Patient", appointment.patient.name), ("Phone", appointment.patient.phone),
        ("Doctor", "Dr. " + appointment.slot.doctor.name), ("Specialty", appointment.slot.doctor.specialty),
        ("Date", appointment.slot.date), ("Time", "%s - %s" % (appointment.slot.start_time.strftime("%H:%M"),
                                                              appointment.slot.end_time.strftime("%H:%M"))),
        ("Room", appointment.slot.doctor.room), ("Fee", "%s RWF" % appointment.slot.doctor.fee),
        ("Reason", appointment.reason or "-"), ("Status", appointment.get_status_display()),
    ]
    actions = []
    if appointment.status == "requested":
        actions = [{"label": "Confirm", "value": "confirm"}, {"label": "Cancel", "value": "cancel"}]
    elif appointment.status == "confirmed":
        actions = [{"label": "Mark completed", "value": "complete"}, {"label": "Cancel", "value": "cancel"}]
    return render(request, "detail.html", {"title": "Appointment", "pairs": pairs, "actions": actions,
                                           "back": "/appointments/"})