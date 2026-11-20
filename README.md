# CareSlot API

> **Nov 2026 – read this first.** Deployment is moving from `deploy.sh` to GitHub Actions.
> Before touching anything to do with CI, deploys or servers, read the
> **"CareSlot API – CI/CD Migration Specification"** in Google Docs
> (Engineering → CareSlot). The current process is in the
> **"CareSlot Release Runbook"** doc in the same folder.

[![Build Status](https://travis-ci.com/sunrise-clinic/careslot-api.svg?branch=master)](https://travis-ci.com/sunrise-clinic/careslot-api)

Appointment booking API for Sunrise Family Clinic. Used by the front desk app and the
patient booking form on the website.

## Stack

- Python / Flask
- PostgreSQL (Flask-SQLAlchemy)
- gunicorn behind nginx on the clinic server

## Endpoints

| Method | Path | What it does |
|--------|------|--------------|
| GET | `/ping` | returns `pong` |
| GET | `/appointments?doctor=&date=YYYY-MM-DD` | list booked appointments |
| POST | `/appointments` | book a slot (JSON body) |
| DELETE | `/appointments/<id>` | cancel an appointment |

Example booking:

```json
{
  "patient_name": "Meera Iyer",
  "patient_phone": "9876543210",
  "doctor": "dr-sharma",
  "start_time": "2026-12-01T10:00:00",
  "end_time": "2026-12-01T10:15:00"
}
```

Times are stored as UTC. Slots must be 10–60 minutes and can't overlap another booking
for the same doctor.

## Running locally

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# edit config.py to point at your local postgres
python -c "from wsgi import app; app.run(debug=True)"
```

## Tests

Tests need a local PostgreSQL with a `careslot_test` database:

```bash
createuser careslot -P        # password: careslot
createdb careslot_test -O careslot
pip install pytest
pytest
```

## Deploying

Run `./deploy.sh` from your laptop. You need the server key first – see the
Release Runbook in Google Drive.
