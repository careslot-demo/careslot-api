from datetime import datetime, timezone

from careslot import db


def utcnow():
    # we store everything as naive UTC
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    patient_name = db.Column(db.String(120), nullable=False)
    patient_phone = db.Column(db.String(15), nullable=False)
    doctor = db.Column(db.String(80), nullable=False, index=True)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="booked")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "patient_name": self.patient_name,
            "patient_phone": self.patient_phone,
            "doctor": self.doctor,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "status": self.status,
        }
