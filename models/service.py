from extensions import db
from models.user import utcnow


class Vehicle(db.Model):
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_type = db.Column(db.String(20), nullable=False, default="car")
    make = db.Column(db.String(80), nullable=False)
    model = db.Column(db.String(80), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    license_plate = db.Column(db.String(30), unique=True, nullable=False, index=True)
    vin = db.Column(db.String(40), default="")
    color = db.Column(db.String(40), default="")
    fuel_type = db.Column(db.String(30), default="Petrol")
    mileage = db.Column(db.Integer, default=0)
    image_path = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.CheckConstraint("year >= 1950 AND year <= 2100", name="ck_vehicle_year_range"),
        db.CheckConstraint("mileage >= 0", name="ck_vehicle_mileage_nonneg"),
    )

    bookings = db.relationship("Booking", backref="vehicle", lazy=True, cascade="all, delete-orphan")
    reminders = db.relationship("ServiceReminder", backref="vehicle", lazy=True, cascade="all, delete-orphan")

    @property
    def display_name(self) -> str:
        return f"{self.year} {self.make} {self.model} ({self.license_plate})"


class Service(db.Model):
    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    category = db.Column(db.String(80), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    base_price = db.Column(db.Float, nullable=False)
    estimated_duration_mins = db.Column(db.Integer, nullable=False, default=60)
    icon_class = db.Column(db.String(80), default="fa-solid fa-wrench")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.CheckConstraint("base_price >= 0", name="ck_service_price_nonneg"),
        db.CheckConstraint("estimated_duration_mins > 0", name="ck_service_duration_pos"),
    )

    bookings = db.relationship("Booking", backref="service", lazy=True)


class ServiceReminder(db.Model):
    __tablename__ = "service_reminders"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    service_type = db.Column(db.String(120), nullable=False)
    last_service_date = db.Column(db.Date, nullable=True)
    next_service_date = db.Column(db.Date, nullable=False, index=True)
    reminder_note = db.Column(db.String(255), default="")
    is_notified = db.Column(db.Boolean, nullable=False, default=False)
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
