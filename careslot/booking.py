"""Booking rules. Kept free of Flask/DB so they are easy to unit test."""
from datetime import datetime, timedelta, timezone

MIN_SLOT = timedelta(minutes=10)
MAX_SLOT = timedelta(minutes=60)
REQUIRED_FIELDS = ("patient_name", "patient_phone", "doctor", "start_time", "end_time")


class BookingError(ValueError):
    pass


def _parse_time(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def parse_booking(payload, now):
    """Validate a booking request and return clean values.

    `now` is passed in (naive UTC) so tests can control time.
    """
    missing = [f for f in REQUIRED_FIELDS if not payload.get(f)]
    if missing:
        raise BookingError("missing fields: " + ", ".join(missing))

    phone = str(payload["patient_phone"]).strip()
    if not (phone.isdigit() and len(phone) == 10):
        raise BookingError("patient_phone must be 10 digits")

    try:
        start = _parse_time(payload["start_time"])
        end = _parse_time(payload["end_time"])
    except (TypeError, ValueError):
        raise BookingError("start_time and end_time must be ISO 8601 timestamps")

    if end <= start:
        raise BookingError("end_time must be after start_time")
    if not (MIN_SLOT <= end - start <= MAX_SLOT):
        raise BookingError("appointments must be between 10 and 60 minutes")
    if start < now:
        raise BookingError("cannot book a slot in the past")

    return {
        "patient_name": payload["patient_name"].strip(),
        "patient_phone": phone,
        "doctor": payload["doctor"].strip(),
        "start_time": start,
        "end_time": end,
    }


def overlaps(a_start, a_end, b_start, b_end):
    return a_start < b_end and b_start < a_end
