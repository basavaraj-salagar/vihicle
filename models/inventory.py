from extensions import db
from models.user import utcnow


class SparePart(db.Model):
    __tablename__ = "spare_parts"

    id = db.Column(db.Integer, primary_key=True)
    part_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="General")
    description = db.Column(db.Text, default="")
    unit_price = db.Column(db.Float, nullable=False)
    stock_quantity = db.Column(db.Integer, nullable=False, default=0)
    min_stock_level = db.Column(db.Integer, nullable=False, default=5)
    supplier = db.Column(db.String(120), default="")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.CheckConstraint("unit_price >= 0", name="ck_part_price_nonneg"),
        db.CheckConstraint("stock_quantity >= 0", name="ck_part_stock_nonneg"),
        db.CheckConstraint("min_stock_level >= 0", name="ck_part_min_stock_nonneg"),
    )

    usages = db.relationship("PartUsage", backref="spare_part", lazy=True)

    @property
    def is_low_stock(self) -> bool:
        return self.stock_quantity <= self.min_stock_level


class PartUsage(db.Model):
    __tablename__ = "part_usages"

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True)
    spare_part_id = db.Column(db.Integer, db.ForeignKey("spare_parts.id", ondelete="RESTRICT"), nullable=False, index=True)
    recorded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price_at_use = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_part_usage_qty_pos"),
        db.CheckConstraint("unit_price_at_use >= 0", name="ck_part_usage_price_nonneg"),
    )

    @property
    def subtotal(self) -> float:
        return round(self.quantity * self.unit_price_at_use, 2)
