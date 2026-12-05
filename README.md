# CareSlot API

[![CareSlot CI/CD](../../actions/workflows/ci-cd.yml/badge.svg)](../../actions/workflows/ci-cd.yml)

Appointment booking API for Sunrise Family Clinic. Used by the front desk app and the
patient booking form on the website.

Releases go through **GitHub Actions only**. Nobody needs SSH access to a server.
The rules behind this are in the **"CareSlot API – CI/CD Migration Specification"**
(Google Docs → Engineering → CareSlot). How to release is in the
**"CareSlot Release Runbook" v2.0** in the same folder.

## Stack

- Python 3.13 / Flask, gunicorn
- PostgreSQL (Flask-SQLAlchemy, psycopg 3)
- Docker image published to GitHub Container Registry (`ghcr.io/<org>/careslot-api`)

## Endpoints

| Method | Path | What it does |
|--------|------|--------------|
| GET | `/health` | liveness + running git SHA (used by the Docker HEALTHCHECK) |
| GET | `/ready` | readiness: can we reach the database? |
| GET | `/ping` | returns `pong` (kept for old monitors) |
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

## Configuration

All configuration comes from environment variables. Nothing secret is in the repo.

| Variable | Required | Notes |
|----------|----------|-------|
| `DATABASE_URL` | yes | e.g. `postgresql://user:pass@host:5432/careslot` |
| `SECRET_KEY` | in staging/production | app refuses to start without it there |
| `APP_ENV` | no | `development` (default), `staging`, `production` |
| `APP_VERSION` | no | set automatically to the git SHA inside the image |

## Running tests locally

```bash
docker run -d --name careslot-db -p 5432:5432 \
  -e POSTGRES_USER=careslot -e POSTGRES_PASSWORD=careslot -e POSTGRES_DB=careslot_test \
  postgres:16-alpine

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest tests/test_booking_rules.py   # unit tests
pytest tests/test_api.py             # integration tests (real PostgreSQL)
```

## Building and running the image locally

```bash
docker build --build-arg GIT_SHA=$(git rev-parse HEAD) -t careslot:local .
docker network create careslot-net
docker run -d --name careslot-pg --network careslot-net \
  -e POSTGRES_USER=careslot -e POSTGRES_PASSWORD=careslot -e POSTGRES_DB=careslot postgres:16-alpine
docker run -d --name careslot-app --network careslot-net -p 8000:8000 \
  -e APP_ENV=staging -e SECRET_KEY=local-only \
  -e DATABASE_URL=postgresql://careslot:careslot@careslot-pg:5432/careslot careslot:local
curl localhost:8000/health
```

## How a release works

1. Open a PR into `main`. CI runs unit tests, the PostgreSQL integration tests, builds the
   image and scans it with Trivy. Nothing is pushed or deployed from a PR.
2. Merge. The same checks run again, the scanned image is pushed to GHCR tagged with the
   full commit SHA, and it is deployed to **staging** automatically.
3. The **production** job waits for the designated reviewer to approve it in GitHub.
4. Rollback: Actions → **Rollback production** → Run workflow (leave the field empty for the
   previous release). Takes a couple of minutes, no SSH.

Security gates: any CRITICAL vulnerability blocks the release. HIGH vulnerabilities block
if a fix exists; HIGHs with no fix are listed in the run summary and the
`trivy-high-<sha>` artifact.
