import json
import os
import uuid
from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_file, abort, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import (
    Vehicle,
    Service,
    Booking,
    ServiceUpdate,
    Invoice,
    Payment,
    Review,
    Notification,
    ServiceReminder,
    SERVICE_STATUSES,
    TIME_SLOTS,
)
from forms import ProfileForm, VehicleForm, BookingForm
from utils.security import role_required, save_uploaded_image
from utils.notifications import notify_admins, notify_user
from utils.pdf_invoice import generate_invoice_pdf
from utils.ai_damage import analyze_vehicle_damage
from utils.workflow import record_workflow_activity, get_stage_timestamps, get_combined_activity_logs

customer_bp = Blueprint("customer", __name__, url_prefix="/customer")


def _slot_is_available(booking_date, time_slot, exclude_booking_id=None) -> bool:
    query = Booking.query.filter(
        Booking.booking_date == booking_date,
        Booking.time_slot == time_slot,
        Booking.status != "Cancelled",
    )
    if exclude_booking_id:
        query = query.filter(Booking.id != exclude_booking_id)
    max_slots = current_app.config.get("MAX_CONCURRENT_BOOKINGS_PER_SLOT", 2)
    return query.count() < max_slots


@customer_bp.route("/dashboard")
@login_required
@role_required("customer")
def dashboard():
    vehicles = Vehicle.query.filter_by(user_id=current_user.id).all()
    bookings = (
        Booking.query.filter_by(customer_id=current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )
    ongoing_statuses = {
        "Vehicle Received",
        "Inspection",
        "Service In Progress",
        "Quality Check",
        "Ready for Delivery",
    }
    active_bookings = [b for b in bookings if b.status in ongoing_statuses]
    reminders = (
        ServiceReminder.query.filter_by(customer_id=current_user.id, is_completed=False)
        .order_by(ServiceReminder.next_service_date.asc())
        .all()
    )
    notifications = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    )
    unpaid_invoices = (
        Invoice.query.join(Booking)
        .filter(Booking.customer_id == current_user.id, Invoice.payment_status == "Unpaid")
        .count()
    )
    return render_template(
        "customer/dashboard.html",
        vehicles=vehicles,
        bookings=bookings[:5],
        active_bookings=active_bookings,
        reminders=reminders[:4],
        notifications=notifications,
        unpaid_invoices=unpaid_invoices,
    )


@customer_bp.route("/profile", methods=["GET", "POST"])
@login_required
@role_required("customer")
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.phone = form.phone.data.strip()
        current_user.address = (form.address.data or "").strip()
        db.session.commit()
        flash("Profile updated successfully.", "success")
        return redirect(url_for("customer.profile"))
    return render_template("customer/profile.html", form=form)


@customer_bp.route("/vehicles", methods=["GET", "POST"])
@login_required
@role_required("customer")
def vehicles():
    form = VehicleForm()
    if form.validate_on_submit():
        plate = form.license_plate.data.strip().upper()
        if Vehicle.query.filter_by(license_plate=plate).first():
            flash("A vehicle with this license plate is already registered.", "warning")
            return redirect(url_for("customer.vehicles"))

        img_path = ""
        if "vehicle_image" in request.files and request.files["vehicle_image"].filename:
            try:
                img_path = save_uploaded_image(request.files["vehicle_image"], "vehicles") or ""
            except ValueError as exc:
                flash(str(exc), "danger")
                return redirect(url_for("customer.vehicles"))

        v = Vehicle(
            user_id=current_user.id,
            vehicle_type=form.vehicle_type.data,
            make=form.make.data.strip(),
            model=form.model.data.strip(),
            year=form.year.data,
            license_plate=plate,
            vin=(form.vin.data or "").strip().upper(),
            color=(form.color.data or "").strip(),
            fuel_type=form.fuel_type.data,
            mileage=form.mileage.data or 0,
            image_path=img_path,
        )
        db.session.add(v)
        db.session.commit()
        flash("Vehicle added to your garage.", "success")
        return redirect(url_for("customer.vehicles"))

    my_vehicles = Vehicle.query.filter_by(user_id=current_user.id).order_by(Vehicle.created_at.desc()).all()
    return render_template("customer/vehicles.html", form=form, vehicles=my_vehicles)


@customer_bp.route("/vehicles/<int:vehicle_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("customer")
def edit_vehicle(vehicle_id):
    v = Vehicle.query.filter_by(id=vehicle_id, user_id=current_user.id).first_or_404()
    if request.method == "GET":
        form = VehicleForm(obj=v)
        return render_template("customer/edit_vehicle.html", form=form, vehicle=v)

    new_plate = request.form.get("license_plate", v.license_plate).strip().upper()
    if new_plate != v.license_plate and Vehicle.query.filter_by(license_plate=new_plate).first():
        flash("Another vehicle with this license plate is already registered.", "warning")
        return redirect(url_for("customer.edit_vehicle", vehicle_id=v.id))

    v.make = request.form.get("make", v.make).strip() or v.make
    v.model = request.form.get("model", v.model).strip() or v.model
    vtype = request.form.get("vehicle_type", v.vehicle_type)
    if vtype in ("car", "bike"):
        v.vehicle_type = vtype
    try:
        year_val = int(request.form.get("year", v.year))
        if 1950 <= year_val <= 2100:
            v.year = year_val
    except ValueError:
        pass
    v.license_plate = new_plate
    v.vin = request.form.get("vin", v.vin or "").strip().upper()
    v.color = request.form.get("color", v.color or "").strip()
    fuel = request.form.get("fuel_type", v.fuel_type)
    if fuel in ("Petrol", "Diesel", "Hybrid", "Electric"):
        v.fuel_type = fuel
    try:
        v.mileage = max(0, int(request.form.get("mileage", v.mileage or 0)))
    except ValueError:
        pass

    if "vehicle_image" in request.files and request.files["vehicle_image"].filename:
        try:
            v.image_path = save_uploaded_image(request.files["vehicle_image"], "vehicles") or v.image_path
        except ValueError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("customer.edit_vehicle", vehicle_id=v.id))

    db.session.commit()
    flash("Vehicle details updated.", "success")
    return redirect(url_for("customer.vehicles"))


@customer_bp.route("/vehicles/<int:vehicle_id>/delete", methods=["POST"])
@login_required
@role_required("customer")
def delete_vehicle(vehicle_id):
    v = Vehicle.query.filter_by(id=vehicle_id, user_id=current_user.id).first_or_404()
    db.session.delete(v)
    db.session.commit()
    flash("Vehicle removed from your garage.", "info")
    return redirect(url_for("customer.vehicles"))


@customer_bp.route("/book", methods=["GET", "POST"])
@login_required
@role_required("customer")
def book_service():
    my_vehicles = Vehicle.query.filter_by(user_id=current_user.id).all()
    active_services = Service.query.filter_by(is_active=True).order_by(Service.name.asc()).all()

    form = BookingForm()
    form.vehicle_id.choices = [(v.id, v.display_name) for v in my_vehicles]
    form.service_id.choices = [(s.id, f"{s.name} (${s.base_price:.2f})") for s in active_services]
    form.time_slot.choices = [(slot, slot) for slot in TIME_SLOTS]

    preselected_service = request.args.get("service_id", type=int)
    if request.method == "GET" and preselected_service:
        form.service_id.data = preselected_service

    if form.validate_on_submit():
        if form.booking_date.data < date.today():
            flash("Booking date cannot be in the past.", "danger")
            return render_template("customer/book_service.html", form=form, vehicles=my_vehicles)

        vehicle = Vehicle.query.filter_by(id=form.vehicle_id.data, user_id=current_user.id).first()
        if not vehicle:
            abort(403)

        if not _slot_is_available(form.booking_date.data, form.time_slot.data):
            flash(
                f"Sorry, {form.time_slot.data} on {form.booking_date.data.strftime('%d %b %Y')} is fully booked. Please choose another slot.",
                "warning",
            )
            return render_template("customer/book_service.html", form=form, vehicles=my_vehicles)

        damage_img_path = ""
        ai_json = ""
        if "damage_image" in request.files and request.files["damage_image"].filename:
            try:
                damage_img_path = save_uploaded_image(request.files["damage_image"], "damage") or ""
                if damage_img_path:
                    ai_result = analyze_vehicle_damage(damage_img_path)
                    ai_json = json.dumps(ai_result)
            except ValueError as exc:
                flash(str(exc), "danger")
                return render_template("customer/book_service.html", form=form, vehicles=my_vehicles)

        code = f"BK-{date.today().year}-{uuid.uuid4().hex[:5].upper()}"
        booking = Booking(
            booking_code=code,
            customer_id=current_user.id,
            vehicle_id=vehicle.id,
            service_id=form.service_id.data,
            booking_date=form.booking_date.data,
            time_slot=form.time_slot.data,
            status="Booking Requested",
            notes=(form.notes.data or "").strip(),
            damage_image_path=damage_img_path,
            ai_analysis_json=ai_json,
        )
        db.session.add(booking)
        db.session.flush()

        record_workflow_activity(
            booking=booking,
            previous_status="",
            new_status="Booking Requested",
            description="Customer submitted service booking.",
            actor_user=current_user,
            update_booking_status=False,
        )
        notify_admins(
            title=f"New Booking {code}",
            message=f"{current_user.full_name} booked {booking.service.name} for {vehicle.display_name}.",
            notif_type="info",
            link_url="/admin/bookings",
        )
        db.session.commit()
        flash(f"Booking {code} submitted! You can track its progress below.", "success")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    return render_template("customer/book_service.html", form=form, vehicles=my_vehicles)


@customer_bp.route("/bookings")
@login_required
@role_required("customer")
def bookings():
    status_filter = request.args.get("status", "").strip()
    query = Booking.query.filter_by(customer_id=current_user.id)
    if status_filter:
        query = query.filter_by(status=status_filter)
    all_bookings = query.order_by(Booking.created_at.desc()).all()
    return render_template("customer/bookings.html", bookings=all_bookings, statuses=SERVICE_STATUSES + ["Cancelled"], status_filter=status_filter)


@customer_bp.route("/bookings/<int:booking_id>")
@login_required
@role_required("customer")
def booking_detail(booking_id):
    booking = Booking.query.filter_by(id=booking_id, customer_id=current_user.id).first_or_404()
    ai_data = None
    if booking.ai_analysis_json:
        try:
            ai_data = json.loads(booking.ai_analysis_json)
        except Exception:
            ai_data = None
    return render_template(
        "customer/booking_detail.html",
        booking=booking,
        statuses=SERVICE_STATUSES,
        time_slots=TIME_SLOTS,
        ai_data=ai_data,
        stage_timestamps=get_stage_timestamps(booking),
        activity_logs=get_combined_activity_logs(booking),
    )


@customer_bp.route("/bookings/<int:booking_id>/status-json")
@login_required
@role_required("customer")
def booking_status_json(booking_id):
    booking = Booking.query.filter_by(id=booking_id, customer_id=current_user.id).first_or_404()
    logs = get_combined_activity_logs(booking)
    return jsonify({
        "booking_code": booking.booking_code,
        "status": booking.status,
        "progress_percent": booking.progress_percent,
        "logs_count": len(logs),
    })


@customer_bp.route("/bookings/<int:booking_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("customer")
def edit_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, customer_id=current_user.id).first_or_404()
    if booking.status not in ("Booking Requested", "Booking Confirmed"):
        flash("Only requested or confirmed bookings can be edited.", "warning")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    my_vehicles = Vehicle.query.filter_by(user_id=current_user.id).all()
    active_services = Service.query.filter_by(is_active=True).order_by(Service.name.asc()).all()

    form = BookingForm(obj=booking)
    form.vehicle_id.choices = [(v.id, v.display_name) for v in my_vehicles]
    form.service_id.choices = [(s.id, f"{s.name} (${s.base_price:.2f})") for s in active_services]
    form.time_slot.choices = [(slot, slot) for slot in TIME_SLOTS]

    if form.validate_on_submit():
        if form.booking_date.data < date.today():
            flash("Booking date cannot be in the past.", "danger")
            return render_template("customer/edit_booking.html", form=form, booking=booking)

        vehicle = Vehicle.query.filter_by(id=form.vehicle_id.data, user_id=current_user.id).first()
        if not vehicle:
            abort(403)

        if not _slot_is_available(form.booking_date.data, form.time_slot.data, exclude_booking_id=booking.id):
            flash(
                f"Sorry, {form.time_slot.data} on {form.booking_date.data.strftime('%d %b %Y')} is fully booked. Please choose another slot.",
                "warning",
            )
            return render_template("customer/edit_booking.html", form=form, booking=booking)

        if "damage_image" in request.files and request.files["damage_image"].filename:
            try:
                damage_img_path = save_uploaded_image(request.files["damage_image"], "damage") or ""
                if damage_img_path:
                    booking.damage_image_path = damage_img_path
                    booking.ai_analysis_json = json.dumps(analyze_vehicle_damage(damage_img_path))
            except ValueError as exc:
                flash(str(exc), "danger")
                return render_template("customer/edit_booking.html", form=form, booking=booking)

        booking.vehicle_id = vehicle.id
        booking.service_id = form.service_id.data
        booking.booking_date = form.booking_date.data
        booking.time_slot = form.time_slot.data
        booking.notes = (form.notes.data or "").strip()

        record_workflow_activity(
            booking=booking,
            previous_status=booking.status,
            new_status=booking.status,
            description=f"Booking details updated by customer ({booking.booking_date.strftime('%d %b %Y')} at {booking.time_slot}).",
            actor_user=current_user,
            update_booking_status=False,
        )
        db.session.commit()
        flash(f"Booking {booking.booking_code} updated successfully.", "success")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    return render_template("customer/edit_booking.html", form=form, booking=booking)


@customer_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
@role_required("customer")
def cancel_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, customer_id=current_user.id).first_or_404()
    if booking.status in ("Service In Progress", "Quality Check", "Ready for Delivery", "Delivered", "Cancelled"):
        flash("This booking can no longer be cancelled.", "warning")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    prev_status = booking.status
    record_workflow_activity(
        booking=booking,
        previous_status=prev_status,
        new_status="Cancelled",
        description="Cancelled by customer.",
        actor_user=current_user,
    )
    db.session.commit()
    flash(f"Booking {booking.booking_code} has been cancelled.", "info")
    return redirect(url_for("customer.booking_detail", booking_id=booking.id))


@customer_bp.route("/bookings/<int:booking_id>/reschedule", methods=["POST"])
@login_required
@role_required("customer")
def reschedule_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, customer_id=current_user.id).first_or_404()
    if booking.status not in ("Booking Requested", "Booking Confirmed"):
        flash("Only requested or confirmed bookings can be rescheduled.", "warning")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    new_date_str = request.form.get("booking_date", "")
    new_slot = request.form.get("time_slot", "")
    try:
        new_date = date.fromisoformat(new_date_str)
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    if new_date < date.today():
        flash("Rescheduled date cannot be in the past.", "danger")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    if new_slot not in TIME_SLOTS or not _slot_is_available(new_date, new_slot, exclude_booking_id=booking.id):
        flash("Selected time slot is unavailable. Please pick another.", "warning")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    booking.booking_date = new_date
    booking.time_slot = new_slot
    record_workflow_activity(
        booking=booking,
        previous_status=booking.status,
        new_status=booking.status,
        description=f"Rescheduled to {new_date.strftime('%d %b %Y')} at {new_slot}.",
        actor_user=current_user,
        update_booking_status=False,
    )
    db.session.commit()
    flash("Booking rescheduled successfully.", "success")
    return redirect(url_for("customer.booking_detail", booking_id=booking.id))


@customer_bp.route("/bookings/<int:booking_id>/review", methods=["POST"])
@login_required
@role_required("customer")
def submit_review(booking_id):
    booking = Booking.query.filter_by(id=booking_id, customer_id=current_user.id).first_or_404()
    if booking.status != "Delivered":
        flash("You can submit feedback once your vehicle is delivered.", "warning")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))
    if booking.review:
        flash("You have already reviewed this service.", "info")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    rating = int(request.form.get("rating", 5))
    rating = max(1, min(5, rating))
    comment = request.form.get("comment", "").strip()
    if not comment:
        flash("Please write a short comment with your rating.", "danger")
        return redirect(url_for("customer.booking_detail", booking_id=booking.id))

    review = Review(booking_id=booking.id, customer_id=current_user.id, rating=rating, comment=comment)
    db.session.add(review)
    notify_admins("New Customer Review", f"{current_user.full_name} rated {booking.booking_code} ({rating}/5).", "info", "/admin/reviews")
    db.session.commit()
    flash("Thank you for your feedback!", "success")
    return redirect(url_for("customer.booking_detail", booking_id=booking.id))


@customer_bp.route("/invoices")
@login_required
@role_required("customer")
def invoices():
    my_invoices = (
        Invoice.query.join(Booking)
        .filter(Booking.customer_id == current_user.id)
        .order_by(Invoice.created_at.desc())
        .all()
    )
    return render_template("customer/invoices.html", invoices=my_invoices)


@customer_bp.route("/invoices/<int:invoice_id>/pdf")
@login_required
@role_required("customer")
def download_invoice_pdf(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    if invoice.booking.customer_id != current_user.id:
        abort(403)
    rel_path = generate_invoice_pdf(invoice)
    invoice.pdf_path = rel_path
    db.session.commit()
    abs_path = os.path.join(current_app.config["UPLOAD_FOLDER"], rel_path)
    return send_file(abs_path, as_attachment=True, download_name=f"{invoice.invoice_number}.pdf")


@customer_bp.route("/invoices/<int:invoice_id>/demo-pay", methods=["POST"])
@login_required
@role_required("customer")
def demo_pay_invoice(invoice_id):
    """Clearly labelled development-only demo payment simulation."""
    invoice = Invoice.query.get_or_404(invoice_id)
    if invoice.booking.customer_id != current_user.id:
        abort(403)
    if invoice.payment_status in ("Paid", "Demo Paid"):
        flash("Invoice is already marked paid.", "info")
        return redirect(url_for("customer.invoices"))

    invoice.payment_status = "Demo Paid"
    payment = Payment(
        invoice_id=invoice.id,
        amount=invoice.total_amount,
        payment_method="Demo Payment (Dev Only)",
        transaction_ref=f"DEMO-{uuid.uuid4().hex[:8].upper()}",
        is_demo=True,
        status="Demo Completed",
    )
    db.session.add(payment)
    notify_user(current_user.id, "Demo Payment Recorded", f"Invoice {invoice.invoice_number} marked as Demo Paid.", "success", "/customer/invoices")
    db.session.commit()
    flash("Demo payment recorded for development testing (not a real financial transaction).", "success")
    return redirect(url_for("customer.invoices"))


@customer_bp.route("/reminders", methods=["GET", "POST"])
@login_required
@role_required("customer")
def reminders():
    my_vehicles = Vehicle.query.filter_by(user_id=current_user.id).all()
    if request.method == "POST":
        vehicle_id = request.form.get("vehicle_id", type=int)
        service_type = request.form.get("service_type", "").strip()
        next_date_str = request.form.get("next_service_date", "")
        note = request.form.get("reminder_note", "").strip()
        vehicle = Vehicle.query.filter_by(id=vehicle_id, user_id=current_user.id).first()
        if not vehicle or not service_type or not next_date_str:
            flash("Please fill in all reminder fields.", "danger")
        else:
            rem = ServiceReminder(
                vehicle_id=vehicle.id,
                customer_id=current_user.id,
                service_type=service_type,
                next_service_date=date.fromisoformat(next_date_str),
                reminder_note=note,
            )
            db.session.add(rem)
            db.session.commit()
            flash("Service reminder created.", "success")
            return redirect(url_for("customer.reminders"))

    my_reminders = ServiceReminder.query.filter_by(customer_id=current_user.id).order_by(ServiceReminder.next_service_date.asc()).all()
    return render_template("customer/reminders.html", reminders=my_reminders, vehicles=my_vehicles)


@customer_bp.route("/reminders/<int:rem_id>/complete", methods=["POST"])
@login_required
@role_required("customer")
def complete_reminder(rem_id):
    rem = ServiceReminder.query.filter_by(id=rem_id, customer_id=current_user.id).first_or_404()
    rem.is_completed = True
    db.session.commit()
    flash("Reminder marked as completed.", "success")
    return redirect(url_for("customer.reminders"))


@customer_bp.route("/notifications/read-all", methods=["POST"])
@login_required
@role_required("customer")
def mark_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return redirect(url_for("customer.dashboard"))
