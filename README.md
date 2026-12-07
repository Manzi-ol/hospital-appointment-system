# Hospital Appointment System

> Project #62 - [Manzi's 100 GitHub Projects Roadmap](https://github.com/Manzi-ol)

A Django + SQLite booking desk for a clinic in Kigali. Receptionists publish
doctor slots, book patients into them, and move each visit through a clear
requested -> confirmed -> completed flow.

## Features

- Doctor directory with specialty, room and consultation fee
- Patient registry with phone, date of birth and gender
- Publish appointment slots per doctor, date and time
- Booking form that marks a slot as taken and refuses double bookings
- Appointment list and detail page with confirm, complete and cancel actions
- Cancelling an appointment releases the slot for another patient
- Past slots cannot be created or booked
- Dashboard with today's workload and demo data seeder

## Install and run

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS / Linux
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py seed
python manage.py runserver
```

Open http://127.0.0.1:8000.

## Demo data and login

`python manage.py seed` creates four doctors, eight patients, slots for the next
three days and a few booked appointments. It is safe to run twice. Public pages
need no login. The Django admin at `/admin/` needs your own `createsuperuser`
account.

## Test

```bash
python manage.py test
```

## Structure

| Path | Purpose |
|------|---------|
| `manage.py` | Django entry point |
| `config/settings.py` | Settings and SQLite database |
| `config/urls.py` | Root URLs |
| `app/models.py` | Doctor, Patient, Slot, Appointment |
| `app/views.py` | Dashboard, booking and status actions |
| `app/urls.py` | App routes |
| `app/tests.py` | Model and view tests |
| `app/management/commands/seed.py` | Demo data seeder |
| `templates/` | Server-rendered pages |
| `app/static/style.css` | Styling |

---

Built by [Manzi](https://github.com/Manzi-ol) - Phase 4: Full Stack & Impact.

## Deploy

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Manzi-ol/hospital-appointment-system)

The repo ships a `render.yaml` blueprint, a `Procfile`, and a `Dockerfile`, so it can run on any container host:

```bash
docker build -t hospital-appointment-system .
docker run -p 8000:8000 -e PORT=8000 hospital-appointment-system
```
