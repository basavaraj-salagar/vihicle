from extensions import db
from models.user import utcnow


class GalleryVehicle(db.Model):
    __tablename__ = "gallery_vehicles"

    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(80), nullable=False, index=True)
    model = db.Column(db.String(100), nullable=False)
    vehicle_type = db.Column(db.String(20), nullable=False, default="car", index=True)
    category = db.Column(db.String(60), nullable=False, default="Sedan")
    image_path = db.Column(db.String(255), default="")
    fuel_type = db.Column(db.String(30), nullable=False, default="Petrol")
    description = db.Column(db.Text, default="")
    specifications = db.Column(db.Text, default="")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        db.CheckConstraint("vehicle_type IN ('car', 'bike')", name="ck_gallery_vehicle_type"),
    )
