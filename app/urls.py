from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("doctors/", views.doctors, name="doctors"),
    path("doctors/new/", views.doctor_new, name="doctor_new"),
    path("patients/", views.patients, name="patients"),
    path("patients/new/", views.patient_new, name="patient_new"),
    path("slots/", views.slots, name="slots"),
    path("slots/new/", views.slot_new, name="slot_new"),
    path("slots/<int:pk>/book/", views.book, name="book"),
    path("appointments/", views.appointments, name="appointments"),
    path("appointments/<int:pk>/", views.appointment_detail, name="appointment_detail"),
]