import os
import uuid
from sqlalchemy import func
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_file
from flask_login import login_required, current_user
from extensions import db
from models import (
    User,
    MechanicProfile,
    Vehicle,
    Service,
    Booking,
    MechanicAssignment,
    ServiceUpdate,
    SparePart,
    Invoice,
    Payment,
    Review,
    GalleryVehicle,
    SERVICE_STATUSES,
    ALL_BOOKING_STATUSES,
)
from forms import ServiceForm, SparePartForm
from utils.security import role_required
from utils.notifications import notify_user
from utils.pdf_invoice import generate_invoice_pdf
from utils.workflow import (
    validate_workflow_transition,
    record_workflow_activity,
    get_stage_timestamps,
    get_combined_activity_logs,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@login_required
@role_required("admin")
def dashboard():
    total_bookings = Booking.query.count()
    pending_bookings = Booking.query.filter(Booking.status.in_(["Booking Requested", "Booking Confirmed"])).count()
    completed_services = Booking.query.filter_by(status="Delivered").count()
    total_customers = User.query.filter_by(role="customer").count()
    total_vehicles = Vehicle.query.count()
    total_mechanics = User.query.filter_by(role="mechanic").count()
    low_stock_parts = SparePart.query.filter(SparePart.stock_quantity <= SparePart.min_stock_level).all()

    total_revenue = (
        db.session.query(func.coalesce(func.sum(Invoice.total_amount), 0.0))
        .filter(Invoice.payment_status.in_(["Paid", "Demo Paid"]))
        .scalar()
    )

    # Chart 1: Popular services
    svc_counts = (
        db.session.query(Service.category, func.count(Booking.id))
        .join(Booking, Booking.service_id == Service.id)
        .group_by(Service.category)
        .all()
    )
    service_labels = [row[0] for row in svc_counts] or ["No Bookings Yet"]
    service_values = [int(row[1]) for row in svc_counts] or [0]

    # Chart 2: Booking status breakdown
    status_counts = (
        db.session.query(Booking.status, func.count(Booking.id))
        .group_by(Booking.status)
        .all()
    )
    status_labels = [row[0] for row in status_counts] or ["None"]
    status_values = [int(row[1]) for row in status_counts] or [0]

    # Chart 3: Mechanic workload
    mech_counts = (
        db.session.query(User.full_name, func.count(MechanicAssignment.id))
        .join(MechanicProfile, MechanicProfile.user_id == User.id)
        .outerjoin(MechanicAssignment, MechanicAssignment.mechanic_id == MechanicProfile.id)
        .group_by(User.full_name)
        .all()
    )

    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(6).all()

    return render_template(
        "admin/dashboard.html",
        total_bookings=total_bookings,
        pending_bookings=pending_bookings,
        completed_services=completed_services,
        total_customers=total_customers,
        total_vehicles=total_vehicles,
        total_mechanics=total_mechanics,
        total_revenue=total_revenue,
        low_stock_parts=low_stock_parts,
        recent_bookings=recent_bookings,
        service_labels=service_labels,
        service_values=service_values,
        status_labels=status_labels,
        status_values=status_values,
        mech_counts=mech_counts,
    )


@admin_bp.route("/bookings")
@login_required
@role_required("admin")
def bookings():
    search = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip()
    query = Booking.query.join(User, Booking.customer_id == User.id).join(Vehicle, Booking.vehicle_id == Vehicle.id)
    if search:
        like = f"%{search}%"
        query = query.filter(
            (Booking.booking_code.ilike(like))
            | (User.full_name.ilike(like))
            | (Vehicle.license_plate.ilike(like))
        )
    if status_filter:
        query = query.filter(Booking.status == status_filter)

    all_bookings = query.order_by(Booking.created_at.desc()).all()
    mechanics = MechanicProfile.query.join(User).filter(User.is_active.is_(True)).all()
    return render_template(
        "admin/bookings.html",
        bookings=all_bookings,
        mechanics=mechanics,
        statuses=ALL_BOOKING_STATUSES,
        search=search,
        status_filter=status_filter,
    )


@admin_bp.route("/bookings/<int:booking_id>")
@login_required
@role_required("admin")
def booking_detail(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    mechanics = MechanicProfile.query.join(User).filter(User.is_active.is_(True)).all()
    return render_template(
        "admin/booking_detail.html",
        booking=booking,
        mechanics=mechanics,
        statuses=SERVICE_STATUSES,
        all_statuses=ALL_BOOKING_STATUSES,
        stage_timestamps=get_stage_timestamps(booking),
        activity_logs=get_combined_activity_logs(booking),
    )


@admin_bp.route("/bookings/<int:booking_id>/assign", methods=["POST"])
@login_required
@role_required("admin")
def assign_mechanic(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    mechanic_id = request.form.get("mechanic_id", type=int)
    notes = request.form.get("notes", "").strip()
    mechanic = MechanicProfile.query.get_or_404(mechanic_id)

    # Deactivate prior active assignments
    MechanicAssignment.query.filter_by(booking_id=booking.id, is_active=True).update({"is_active": False})
    db.session.add(
        MechanicAssignment(
            booking_id=booking.id,
            mechanic_id=mechanic.id,
            assigned_by_id=current_user.id,
            notes=notes,
            is_active=True,
        )
    )
    if booking.status == "Booking Requested":
        record_workflow_activity(
            booking=booking,
            previous_status="Booking Requested",
            new_status="Booking Confirmed",
            description=f"Confirmed and assigned to {mechanic.user.full_name}.",
            actor_user=current_user,
        )
    notify_user(mechanic.user_id, f"New Job Assigned: {booking.booking_code}", f"{booking.vehicle.display_name} - {booking.service.name}", "info", f"/mechanic/jobs/{booking.id}")
    notify_user(booking.customer_id, f"Booking Confirmed: {booking.booking_code}", f"Mechanic {mechanic.user.full_name} has been assigned.", "success", f"/customer/bookings/{booking.id}")
    db.session.commit()
    flash(f"Assigned {mechanic.user.full_name} to {booking.booking_code}.", "success")
    return redirect(request.referrer or url_for("admin.bookings"))


@admin_bp.route("/bookings/<int:booking_id>/status", methods=["POST"])
@login_required
@role_required("admin")
def update_booking_status(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    new_status = request.form.get("status", "").strip()
    note = request.form.get("notes", "").strip()

    is_valid, err_msg = validate_workflow_transition(booking.status, new_status)
    if not is_valid:
        flash(err_msg, "warning")
        return redirect(request.referrer or url_for("admin.booking_detail", booking_id=booking.id))

    prev_status = booking.status
    added = record_workflow_activity(
        booking=booking,
        previous_status=prev_status,
        new_status=new_status,
        description=note or f"Status updated from {prev_status} to {new_status} by Admin.",
        actor_user=current_user,
    )
    if added:
        notify_user(
            booking.customer_id,
            f"Booking Update: {booking.booking_code}",
            f"Status is now {new_status}.",
            "info",
            f"/customer/bookings/{booking.id}",
        )
    db.session.commit()
    flash(f"Booking {booking.booking_code} updated to {new_status}.", "success")
    return redirect(request.referrer or url_for("admin.booking_detail", booking_id=booking.id))


@admin_bp.route("/services", methods=["GET", "POST"])
@login_required
@role_required("admin")
def services():
    form = ServiceForm()
    if form.validate_on_submit():
        if Service.query.filter_by(name=form.name.data.strip()).first():
            flash("A service with this name already exists.", "warning")
            return redirect(url_for("admin.services"))
        svc = Service(
            name=form.name.data.strip(),
            category=form.category.data,
            description=form.description.data.strip(),
            base_price=form.base_price.data,
            estimated_duration_mins=form.estimated_duration_mins.data,
            icon_class=form.icon_class.data.strip() or "fa-solid fa-wrench",
            is_active=form.is_active.data,
        )
        db.session.add(svc)
        db.session.commit()
        flash("Service category added.", "success")
        return redirect(url_for("admin.services"))

    all_services = Service.query.order_by(Service.id.asc()).all()
    return render_template("admin/services.html", form=form, services=all_services)


@admin_bp.route("/services/<int:service_id>/edit", methods=["POST"])
@login_required
@role_required("admin")
def edit_service(service_id):
    svc = Service.query.get_or_404(service_id)
    svc.name = request.form.get("name", svc.name).strip()
    svc.category = request.form.get("category", svc.category)
    svc.base_price = float(request.form.get("base_price", svc.base_price))
    svc.estimated_duration_mins = int(request.form.get("estimated_duration_mins", svc.estimated_duration_mins))
    svc.description = request.form.get("description", svc.description).strip()
    svc.is_active = request.form.get("is_active") == "on"
    db.session.commit()
    flash("Service updated.", "success")
    return redirect(url_for("admin.services"))


@admin_bp.route("/services/<int:service_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_service(service_id):
    svc = Service.query.get_or_404(service_id)
    if svc.bookings:
        svc.is_active = False
        db.session.commit()
        flash("Service has existing bookings, so it was deactivated instead of deleted.", "warning")
    else:
        db.session.delete(svc)
        db.session.commit()
        flash("Service deleted.", "info")
    return redirect(url_for("admin.services"))


@admin_bp.route("/inventory", methods=["GET", "POST"])
@login_required
@role_required("admin")
def inventory():
    form = SparePartForm()
    if form.validate_on_submit():
        pn = form.part_number.data.strip().upper()
        if SparePart.query.filter_by(part_number=pn).first():
            flash("Part number already exists.", "warning")
            return redirect(url_for("admin.inventory"))
        part = SparePart(
            part_number=pn,
            name=form.name.data.strip(),
            category=form.category.data.strip(),
            description=(form.description.data or "").strip(),
            unit_price=form.unit_price.data,
            stock_quantity=form.stock_quantity.data,
            min_stock_level=form.min_stock_level.data,
            supplier=(form.supplier.data or "").strip(),
        )
        db.session.add(part)
        db.session.commit()
        flash("Spare part added to inventory.", "success")
        return redirect(url_for("admin.inventory"))

    parts = SparePart.query.order_by(SparePart.stock_quantity.asc()).all()
    return render_template("admin/inventory.html", form=form, parts=parts)


@admin_bp.route("/inventory/<int:part_id>/edit", methods=["POST"])
@login_required
@role_required("admin")
def edit_part(part_id):
    part = SparePart.query.get_or_404(part_id)
    part.name = request.form.get("name", part.name).strip()
    part.unit_price = max(0.0, float(request.form.get("unit_price", part.unit_price)))
    part.stock_quantity = max(0, int(request.form.get("stock_quantity", part.stock_quantity)))
    part.min_stock_level = max(0, int(request.form.get("min_stock_level", part.min_stock_level)))
    db.session.commit()
    flash(f"Updated {part.name}.", "success")
    return redirect(url_for("admin.inventory"))


@admin_bp.route("/inventory/<int:part_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_part(part_id):
    part = SparePart.query.get_or_404(part_id)
    if part.usages:
        flash("Cannot delete part with historical repair usage records.", "warning")
    else:
        db.session.delete(part)
        db.session.commit()
        flash("Spare part deleted.", "info")
    return redirect(url_for("admin.inventory"))


@admin_bp.route("/mechanics", methods=["GET", "POST"])
@login_required
@role_required("admin")
def mechanics():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        spec = request.form.get("specialization", "General Automotive").strip() or "General Automotive"
        try:
            exp = max(0, int(request.form.get("experience_years", 2) or 0))
        except ValueError:
            exp = 0
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
        elif not full_name or "@" not in email or len(password) < 6:
            flash("Provide valid name, email, and password (min 6 chars).", "danger")
        else:
            u = User(full_name=full_name, email=email, phone=phone or "+1-555-0199", role="mechanic")
            u.set_password(password)
            db.session.add(u)
            db.session.flush()
            db.session.add(MechanicProfile(user_id=u.id, specialization=spec, experience_years=exp))
            db.session.commit()
            flash(f"Mechanic {full_name} created.", "success")
            return redirect(url_for("admin.mechanics"))

    all_mechanics = MechanicProfile.query.join(User).all()
    return render_template("admin/mechanics.html", mechanics=all_mechanics)


@admin_bp.route("/mechanics/<int:profile_id>/toggle", methods=["POST"])
@login_required
@role_required("admin")
def toggle_mechanic(profile_id):
    mp = MechanicProfile.query.get_or_404(profile_id)
    mp.is_available = not mp.is_available
    db.session.commit()
    flash("Mechanic availability updated.", "success")
    return redirect(url_for("admin.mechanics"))


@admin_bp.route("/customers")
@login_required
@role_required("admin")
def customers():
    all_customers = User.query.filter_by(role="customer").order_by(User.created_at.desc()).all()
    vehicles = Vehicle.query.order_by(Vehicle.created_at.desc()).all()
    return render_template("admin/customers.html", customers=all_customers, vehicles=vehicles)


@admin_bp.route("/invoices")
@login_required
@role_required("admin")
def invoices():
    all_invoices = Invoice.query.order_by(Invoice.created_at.desc()).all()
    return render_template("admin/invoices.html", invoices=all_invoices)


@admin_bp.route("/invoices/<int:invoice_id>/update", methods=["POST"])
@login_required
@role_required("admin")
def update_invoice(invoice_id):
    inv = Invoice.query.get_or_404(invoice_id)
    inv.labour_charges = max(0.0, float(request.form.get("labour_charges", inv.labour_charges)))
    inv.additional_charges = max(0.0, float(request.form.get("additional_charges", inv.additional_charges)))
    inv.tax_rate = max(0.0, float(request.form.get("tax_rate", inv.tax_rate)))
    inv.recalculate()
    db.session.commit()
    flash(f"Invoice {inv.invoice_number} recalculated.", "success")
    return redirect(url_for("admin.invoices"))


@admin_bp.route("/invoices/<int:invoice_id>/mark-paid", methods=["POST"])
@login_required
@role_required("admin")
def mark_invoice_paid(invoice_id):
    inv = Invoice.query.get_or_404(invoice_id)
    method = request.form.get("payment_method", "Cash / Counter").strip()
    inv.payment_status = "Paid"
    db.session.add(
        Payment(
            invoice_id=inv.id,
            amount=inv.total_amount,
            payment_method=method,
            transaction_ref=f"ADM-{uuid.uuid4().hex[:8].upper()}",
            is_demo=False,
            status="Verified by Admin",
        )
    )
    db.session.commit()
    flash(f"Invoice {inv.invoice_number} marked as Paid ({method}).", "success")
    return redirect(url_for("admin.invoices"))


@admin_bp.route("/invoices/<int:invoice_id>/pdf")
@login_required
@role_required("admin")
def download_invoice_pdf(invoice_id):
    inv = Invoice.query.get_or_404(invoice_id)
    rel_path = generate_invoice_pdf(inv)
    inv.pdf_path = rel_path
    db.session.commit()
    abs_path = os.path.join(current_app.config["UPLOAD_FOLDER"], rel_path)
    return send_file(abs_path, as_attachment=True, download_name=f"{inv.invoice_number}.pdf")


@admin_bp.route("/reviews")
@login_required
@role_required("admin")
def reviews():
    all_reviews = Review.query.order_by(Review.created_at.desc()).all()
    return render_template("admin/reviews.html", reviews=all_reviews)


@admin_bp.route("/reviews/<int:review_id>/respond", methods=["POST"])
@login_required
@role_required("admin")
def respond_review(review_id):
    rev = Review.query.get_or_404(review_id)
    rev.admin_response = request.form.get("admin_response", "").strip()
    rev.is_approved = request.form.get("is_approved") == "on"
    db.session.commit()
    flash("Review updated.", "success")
    return redirect(url_for("admin.reviews"))


@admin_bp.route("/gallery", methods=["GET", "POST"])
@login_required
@role_required("admin")
def gallery():
    if request.method == "POST":
        brand = request.form.get("brand", "").strip()
        model = request.form.get("model", "").strip()
        vtype = request.form.get("vehicle_type", "car").strip()
        category = request.form.get("category", "Sedan").strip()
        fuel = request.form.get("fuel_type", "Petrol").strip()
        desc = request.form.get("description", "").strip()
        specs = request.form.get("specifications", "").strip()
        if not brand or not model or vtype not in ("car", "bike"):
            flash("Brand, model, and valid vehicle type are required.", "danger")
        else:
            default_img = "images/hero-car.png" if vtype == "car" else "images/workshop.png"
            item = GalleryVehicle(
                brand=brand,
                model=model,
                vehicle_type=vtype,
                category=category,
                fuel_type=fuel,
                image_path=default_img,
                description=desc,
                specifications=specs,
                is_active=True,
            )
            db.session.add(item)
            db.session.commit()
            flash(f"Added {brand} {model} to public gallery.", "success")
            return redirect(url_for("admin.gallery"))

    items = GalleryVehicle.query.order_by(GalleryVehicle.vehicle_type.asc(), GalleryVehicle.brand.asc()).all()
    return render_template("admin/gallery.html", items=items)


@admin_bp.route("/gallery/<int:item_id>/toggle", methods=["POST"])
@login_required
@role_required("admin")
def toggle_gallery_item(item_id):
    item = GalleryVehicle.query.get_or_404(item_id)
    item.is_active = not item.is_active
    db.session.commit()
    flash(f"Updated visibility for {item.brand} {item.model}.", "success")
    return redirect(url_for("admin.gallery"))
