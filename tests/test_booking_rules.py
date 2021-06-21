from datetime import datetime

import pytest

from careslot.booking import BookingError, overlaps, parse_booking

NOW = datetime(2026, 1, 10, 9, 0)


def payload(**kw):
    p = {
        "patient_name": "Meera Iyer",
        "patient_phone": "9876543210",
        "doctor": "dr-sharma",
        "start_time": "2026-01-12T10:00:00",
        "end_time": "2026-01-12T10:15:00",
    }
    p.update(kw)
    return p


def test_valid_booking():
    data = parse_booking(payload(), NOW)
    assert data["start_time"] == datetime(2026, 1, 12, 10, 0)
    assert data["patient_phone"] == "9876543210"


def test_missing_fields():
    with pytest.raises(BookingError, match="missing fields: doctor"):
        parse_booking(payload(doctor=""), NOW)


@pytest.mark.parametrize("phone", ["12345", "98765abcde", "98765432101"])
def test_bad_phone(phone):
    with pytest.raises(BookingError, match="10 digits"):
        parse_booking(payload(patient_phone=phone), NOW)


def test_end_before_start():
    with pytest.raises(BookingError, match="after start_time"):
        parse_booking(payload(end_time="2026-01-12T09:50:00"), NOW)


def test_slot_too_long():
    with pytest.raises(BookingError, match="between 10 and 60"):
        parse_booking(payload(end_time="2026-01-12T11:30:00"), NOW)


def test_slot_in_past():
    with pytest.raises(BookingError, match="in the past"):
        parse_booking(payload(start_time="2026-01-09T10:00:00",
                              end_time="2026-01-09T10:15:00"), NOW)


def test_timezone_is_converted_to_utc():
    data = parse_booking(payload(start_time="2026-01-12T15:30:00+05:30",
                                 end_time="2026-01-12T15:45:00+05:30"), NOW)
    assert data["start_time"] == datetime(2026, 1, 12, 10, 0)


def test_overlaps():
    a = (datetime(2026, 1, 12, 10, 0), datetime(2026, 1, 12, 10, 30))
    assert overlaps(*a, datetime(2026, 1, 12, 10, 15), datetime(2026, 1, 12, 10, 45))
    assert not overlaps(*a, datetime(2026, 1, 12, 10, 30), datetime(2026, 1, 12, 11, 0))
