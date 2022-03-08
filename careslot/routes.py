from datetime import date, datetime, timedelta

from flask import Blueprint, jsonify, request

from careslot import db
from careslot.booking import BookingError, parse_booking
from careslot.models import Appointment, utcnow

bp = Blueprint("api", __name__)


@bp.get("/ping")
def ping():
    return "pong"


@bp.get("/appointments")
def list_appointments():
    q = Appointment.query.filter_by(status="booked")

    doctor = request.args.get("doctor")
    if doctor:
        q = q.filter_by(doctor=doctor)

    day = request.args.get("date")
    if day:
        try:
            d = date.fromisoformat(day)
        except ValueError:
            return jsonify(error="date must be YYYY-MM-DD"), 400
        start = datetime.combine(d, datetime.min.time())
        q = q.filter(Appointment.start_time >= start,
                     Appointment.start_time < start + timedelta(days=1))

    return jsonify([a.to_dict() for a in q.order_by(Appointment.start_time)])


@bp.post("/appointments")
def create_appointment():
    payload = request.get_json(silent=True) or {}
    try:
        data = parse_booking(payload, now=utcnow())
    except BookingError as e:
        return jsonify(error=str(e)), 400

    # same doctor, overlapping time, still booked -> reject
    clash = Appointment.query.filter(
        Appointment.doctor == data["doctor"],
        Appointment.status == "booked",
        Appointment.start_time < data["end_time"],
        Appointment.end_time > data["start_time"],
    ).first()
    if clash:
        return jsonify(error="slot overlaps an existing appointment", conflict_id=clash.id), 409

    appt = Appointment(**data)
    db.session.add(appt)
    db.session.commit()
    return jsonify(appt.to_dict()), 201


@bp.delete("/appointments/<int:appt_id>")
def cancel_appointment(appt_id):
    appt = db.session.get(Appointment, appt_id)
    if appt is None:
        return jsonify(error="not found"), 404
    appt.status = "cancelled"
    db.session.commit()
    return jsonify(appt.to_dict())
