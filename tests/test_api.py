"""API tests. These need a real PostgreSQL (see TEST_DATABASE_URL in conftest)."""
from datetime import date, datetime, time, timedelta


def slot(day, hh, mm, minutes=15):
    start = datetime.combine(day, time(hh, mm))
    return start.isoformat(), (start + timedelta(minutes=minutes)).isoformat()


def book(client, start, end, doctor="dr-sharma", name="Meera Iyer"):
    return client.post("/appointments", json={
        "patient_name": name,
        "patient_phone": "9876543210",
        "doctor": doctor,
        "start_time": start,
        "end_time": end,
    })


NEXT_WEEK = date.today() + timedelta(days=7)


def test_ping(client):
    assert client.get("/ping").data == b"pong"


def test_health_and_ready(client):
    assert client.get("/health").get_json()["status"] == "ok"
    assert client.get("/ready").get_json() == {"status": "ready", "database": "up"}


def test_create_and_list(client):
    start, end = slot(NEXT_WEEK, 10, 0)
    r = book(client, start, end)
    assert r.status_code == 201

    r = client.get(f"/appointments?doctor=dr-sharma&date={NEXT_WEEK.isoformat()}")
    assert r.status_code == 200
    assert [a["start_time"] for a in r.get_json()] == [start]


def test_rejects_bad_phone(client):
    start, end = slot(NEXT_WEEK, 11, 0)
    r = client.post("/appointments", json={
        "patient_name": "X", "patient_phone": "123", "doctor": "dr-sharma",
        "start_time": start, "end_time": end,
    })
    assert r.status_code == 400


def test_overlapping_slots(client):
    # TODO(anjali): sometimes fails on CI, can't reproduce locally
    today = date.today()
    start, end = slot(today, 23, 30)
    assert book(client, start, end).status_code == 201

    s2, e2 = slot(today, 23, 40)
    r = book(client, s2, e2, name="Arjun Rao")
    assert r.status_code == 409


def test_different_doctor_same_time_is_fine(client):
    start, end = slot(NEXT_WEEK, 12, 0)
    assert book(client, start, end).status_code == 201
    assert book(client, start, end, doctor="dr-khan").status_code == 201


def test_cancel_frees_the_slot(client):
    start, end = slot(NEXT_WEEK, 14, 0)
    appt_id = book(client, start, end).get_json()["id"]
    assert client.delete(f"/appointments/{appt_id}").status_code == 200
    assert book(client, start, end, name="Arjun Rao").status_code == 201
