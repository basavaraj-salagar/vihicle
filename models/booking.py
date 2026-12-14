from extensions import db
from models.user import utcnow

SERVICE_STATUSES = [
    "Booking Requested",
    "Booking Confirmed",
    "Vehicle Received",
    "Inspection",
    "Service In Progress",
    "Quality Check",
    "Ready for Delivery",
    "Delivered",
]

ALL_BOOKING_STATUSES = SERVICE_STATUSES + ["Cancelled"]

TIME_SLOTS = [
    "09:00 AM",
    "10:30 AM",
    "12:00 PM",
    "02:00 PM",
    "03:30 PM",
    "05:00 PM",
]


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    booking_code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id = db.Column(db.Integer, db.ForeignKey("services.id", ondelete="RESTRICT"), nullable=False, index=True)
    booking_date = db.Column(db.Date, nullable=False, index=True)
    time_slot = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(40), nullable=False, default="Booking Requested", index=True)
    notes = db.Column(db.Text, default="")
    damage_image_path = db.Column(db.String(255), default="")
    ai_analysis_json = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    assignments = db.relationship(
        "MechanicAssignment", backref="booking", lazy=True, cascade="all, delete-orphan",
        order_by="MechanicAssignment.assigned_at.desc()"
    )
    updates = db.relationship(
        "ServiceUpdate", backref="booking", lazy=True, cascade="all, delete-orphan",
        order_by="ServiceUpdate.created_at.asc()"
    )
    activity_logs = db.relationship(
        "ServiceActivityLog", backref="booking", lazy=True, cascade="all, delete-orphan",
        order_by="ServiceActivityLog.created_at.asc(), ServiceActivityLog.id.asc()"
    )
    part_usages = db.relationship("PartUsage", backref="booking", lazy=True, cascade="all, delete-orphan")
    invoice = db.relationship("Invoice", backref="booking", uselist=False, cascade="all, delete-orphan")
    review = db.relationship("Review", backref="booking", uselist=False, cascade="all, delete-orphan")

    @property
    def active_assignment(self):
        for a in self.assignments:
            if a.is_active:
                return a
        return None

    @property
    def status_index(self) -> int:
        if self.status in SERVICE_STATUSES:
            return SERVICE_STATUSES.index(self.status)
        return -1

    @property
    def progress_percent(self) -> int:
        if self.status == "Cancelled" or self.status_index < 0:
            return 0
        return round(((self.status_index + 1) / len(SERVICE_STATUSES)) * 100)

    @property
    def next_workflow_status(self):
        idx = self.status_index
        if 0 <= idx < len(SERVICE_STATUSES) - 1:
            return SERVICE_STATUSES[idx + 1]
        return None


class MechanicAssignment(db.Model):
    __tablename__ = "mechanic_assignments"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    mechanic_id = db.Column(db.Integer, db.ForeignKey("mechanic_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    notes = db.Column(db.String(255), default="")
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class ServiceUpdate(db.Model):
    __tablename__ = "service_updates"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = db.Column(db.String(40), nullable=False)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    updated_by = db.relationship("User", foreign_keys=[updated_by_id])


class ServiceActivityLog(db.Model):
    __tablename__ = "service_activity_log"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_status = db.Column(db.String(40), nullable=False, default="")
    new_status = db.Column(db.String(40), nullable=False)
    activity_description = db.Column(db.Text, nullable=False, default="")
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by_name = db.Column(db.String(120), nullable=False, default="System")
    updated_by_role = db.Column(db.String(30), nullable=False, default="system")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    updated_by = db.relationship("User", foreign_keys=[updated_by_id])
