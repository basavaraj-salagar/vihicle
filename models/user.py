from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.String(255), default="")
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer", index=True)
    preferred_language = db.Column(db.String(10), nullable=False, default="en")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.CheckConstraint("role IN ('admin', 'customer', 'mechanic')", name="ck_users_role"),
    )

    vehicles = db.relationship("Vehicle", backref="owner", lazy=True, cascade="all, delete-orphan")
    bookings = db.relationship("Booking", backref="customer", lazy=True, foreign_keys="Booking.customer_id")
    mechanic_profile = db.relationship("MechanicProfile", backref="user", uselist=False, cascade="all, delete-orphan")
    notifications = db.relationship("Notification", backref="user", lazy=True, cascade="all, delete-orphan")
    reviews = db.relationship("Review", backref="customer", lazy=True)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


class MechanicProfile(db.Model):
    __tablename__ = "mechanic_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    specialization = db.Column(db.String(150), nullable=False, default="General Automotive")
    experience_years = db.Column(db.Integer, nullable=False, default=1)
    certification = db.Column(db.String(150), default="ASE Certified")
    is_available = db.Column(db.Boolean, nullable=False, default=True)
    hourly_rate = db.Column(db.Float, nullable=False, default=45.0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.CheckConstraint("experience_years >= 0", name="ck_mechanic_exp_nonneg"),
        db.CheckConstraint("hourly_rate >= 0", name="ck_mechanic_rate_nonneg"),
    )

    assignments = db.relationship("MechanicAssignment", backref="mechanic_profile", lazy=True)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
