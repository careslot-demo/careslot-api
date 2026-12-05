from datetime import date, datetime, timedelta

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import text

from careslot import db
from careslot.booking import BookingError, parse_booking
from careslot.models import Appointment, utcnow

bp = Blueprint("api", __name__)


@bp.get("/ping")
def ping():
    return "pong"


@bp.get("/health")
def health():
    # Liveness: the process is up. Used by the Docker HEALTHCHECK.
    # Returns the git SHA so we can see exactly which build is running.
    return jsonify(status="ok", version=current_app.config["APP_VERSION"])


@bp.get("/ready")
def ready():
    # Readiness: we can actually reach the database.
    try:
        db.session.execute(text("SELECT 1"))
    except Exception as exc:
        current_app.logger.warning("readiness check failed: %s", type(exc).__name__)
        return jsonify(status="unavailable", database="down"), 503
    return jsonify(status="ready", database="up")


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
