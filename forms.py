from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    IntegerField,
    FloatField,
    TextAreaField,
    SelectField,
    DateField,
    BooleanField,
)
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, Optional, ValidationError


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(message="Email is required."), Email(message="Enter a valid email address.")])
    password = PasswordField("Password", validators=[DataRequired(message="Password is required.")])
    remember_me = BooleanField("Remember Me", default=False)


class RegisterForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(message="Full name is required."), Length(min=2, max=120)])
    phone = StringField("Phone", validators=[DataRequired(message="Phone number is required."), Length(min=6, max=30)])
    email = StringField("Email", validators=[DataRequired(message="Email is required."), Email(message="Enter a valid email address.")])
    address = StringField("Address", validators=[Optional(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(message="Password is required."), Length(min=6, max=100, message="Password must be at least 6 characters.")])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(message="Please confirm your password."), EqualTo("password", message="Passwords must match.")],
    )

    def validate_phone(self, field):
        digits = [ch for ch in (field.data or "") if ch.isdigit()]
        if len(digits) < 7:
            raise ValidationError("Enter a valid phone number with at least 7 digits.")


class ProfileForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=120)])
    phone = StringField("Phone", validators=[DataRequired(), Length(min=6, max=30)])
    address = StringField("Address", validators=[Optional(), Length(max=255)])


class VehicleForm(FlaskForm):
    vehicle_type = SelectField(
        "Vehicle Type",
        choices=[("car", "Car"), ("bike", "Bike")],
        default="car",
    )
    make = StringField("Make", validators=[DataRequired(), Length(max=80)])
    model = StringField("Model", validators=[DataRequired(), Length(max=80)])
    year = IntegerField("Year", validators=[DataRequired(), NumberRange(min=1950, max=2100)])
    license_plate = StringField("License Plate", validators=[DataRequired(), Length(max=30)])
    vin = StringField("VIN", validators=[Optional(), Length(max=40)])
    color = StringField("Color", validators=[Optional(), Length(max=40)])
    fuel_type = SelectField(
        "Fuel Type",
        choices=[("Petrol", "Petrol"), ("Diesel", "Diesel"), ("Hybrid", "Hybrid"), ("Electric", "Electric")],
    )
    mileage = IntegerField("Mileage (km)", validators=[Optional(), NumberRange(min=0)], default=0)


class BookingForm(FlaskForm):
    vehicle_id = SelectField("Vehicle", coerce=int, validators=[DataRequired()])
    service_id = SelectField("Service", coerce=int, validators=[DataRequired()])
    booking_date = DateField("Preferred Date", validators=[DataRequired()])
    time_slot = SelectField("Time Slot", validators=[DataRequired()])
    notes = TextAreaField("Notes / Symptoms", validators=[Optional(), Length(max=1000)])


class ServiceForm(FlaskForm):
    name = StringField("Service Name", validators=[DataRequired(), Length(max=120)])
    category = SelectField(
        "Category",
        choices=[
            ("General servicing", "General servicing"),
            ("Engine repair", "Engine repair"),
            ("Oil change", "Oil change"),
            ("Brake repair", "Brake repair"),
            ("Battery replacement", "Battery replacement"),
            ("Tyre replacement", "Tyre replacement"),
            ("AC repair", "AC repair"),
            ("Car washing", "Car washing"),
            ("Wheel alignment", "Wheel alignment"),
            ("Vehicle inspection", "Vehicle inspection"),
        ],
    )
    description = TextAreaField("Description", validators=[DataRequired()])
    base_price = FloatField("Base Price ($)", validators=[DataRequired(), NumberRange(min=0)])
    estimated_duration_mins = IntegerField("Duration (mins)", validators=[DataRequired(), NumberRange(min=10)])
    icon_class = StringField("Icon Class", validators=[Optional(), Length(max=80)], default="fa-solid fa-wrench")
    is_active = BooleanField("Active", default=True)


class SparePartForm(FlaskForm):
    part_number = StringField("Part Number", validators=[DataRequired(), Length(max=40)])
    name = StringField("Part Name", validators=[DataRequired(), Length(max=120)])
    category = StringField("Category", validators=[DataRequired(), Length(max=80)])
    description = TextAreaField("Description", validators=[Optional()])
    unit_price = FloatField("Unit Price ($)", validators=[DataRequired(), NumberRange(min=0)])
    stock_quantity = IntegerField("Stock Quantity", validators=[DataRequired(), NumberRange(min=0)])
    min_stock_level = IntegerField("Min Stock Alert Level", validators=[DataRequired(), NumberRange(min=0)])
    supplier = StringField("Supplier", validators=[Optional(), Length(max=120)])
