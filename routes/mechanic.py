import uuid
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import login_required, current_user
from extensions import db
from models import (
    Booking,
    MechanicAssignment,
    ServiceUpdate,
    SparePart,
    PartUsage,
    Invoice,
    SERVICE_STATUSES,
)
from utils.security import role_required
from utils.notifications import notify_user, notify_admins
from utils.workflow import record_workflow_activity

mechanic_bp = Blueprint("mechanic", __name__, url_prefix="/mechanic")

MECHANIC_ALLOWED_STATUSES = [
    "Vehicle Received",
    "Inspection",
    "Service In Progress",
    "Quality Check",
    "Ready for Delivery",
    "Delivered",
]


def _get_assigned_booking_or_403(booking_id: int) -> Booking:
    booking = Booking.query.get_or_404(booking_id)
    profile = current_user.mechanic_profile
    if not profile:
        abort(403)
    assignment = MechanicAssignment.query.filter_by(
        booking_id=booking.id, mechanic_id=profile.id, is_active=True
    ).first()
    if not assignment:
        abort(403)
    return booking


def _ensure_or_update_invoice(booking: Booking) -> Invoice:
    parts_total = round(sum(pu.subtotal for pu in booking.part_usages), 2)
    invoice = booking.invoice
    if not invoice:
        invoice = Invoice(
            invoice_number=f"INV-{booking.booking_date.year}-{uuid.uuid4().hex[:5].upper()}",
            booking_id=booking.id,
            labour_charges=booking.service.base_price,
            parts_cost=parts_total,
            additional_charges=0.0,
            tax_rate=current_app.config.get("DEFAULT_TAX_RATE", 18.0),
            payment_status="Unpaid",
        )
        db.session.add(invoice)
    else:
        invoice.parts_cost = parts_total
    invoice.recalculate()
    return invoice


@mechanic_bp.route("/dashboard")
@login_required
@role_required("mechanic")
def dashboard():
    profile = current_user.mechanic_profile
    assigned_bookings = []
    if profile:
        assigned_bookings = (
            Booking.query.join(MechanicAssignment)
            .filter(MechanicAssignment.mechanic_id == profile.id, MechanicAssignment.is_active.is_(True))
            .order_by(Booking.booking_date.asc())
            .all()
        )
    active_jobs = [b for b in assigned_bookings if b.status not in ("Delivered", "Cancelled")]
    completed_jobs = [b for b in assigned_bookings if b.status == "Delivered"]
    return render_template(
        "mechanic/dashboard.html",
        profile=profile,
        assigned_bookings=assigned_bookings,
        active_count=len(active_jobs),
        completed_count=len(completed_jobs),
    )


@mechanic_bp.route("/jobs/<int:booking_id>")
@login_required
@role_required("mechanic")
def job_detail(booking_id):
    booking = _get_assigned_booking_or_403(booking_id)
    spare_parts = SparePart.query.filter(SparePart.stock_quantity > 0).order_by(SparePart.name.asc()).all()
    return render_template(
        "mechanic/job_detail.html",
        booking=booking,
        statuses=SERVICE_STATUSES,
        allowed_statuses=MECHANIC_ALLOWED_STATUSES,
        spare_parts=spare_parts,
    )


@mechanic_bp.route("/jobs/<int:booking_id>/status", methods=["POST"])
@login_required
@role_required("mechanic")
def update_job_status(booking_id):
    booking = _get_assigned_booking_or_403(booking_id)
    new_status = request.form.get("status", "").strip()
    notes = request.form.get("notes", "").strip()

    if new_status not in MECHANIC_ALLOWED_STATUSES:
        flash("Invalid or unauthorized status transition.", "danger")
        return redirect(url_for("mechanic.job_detail", booking_id=booking.id))

    if booking.status in SERVICE_STATUSES and new_status in SERVICE_STATUSES:
        if SERVICE_STATUSES.index(new_status) < SERVICE_STATUSES.index(booking.status):
            flash("Cannot move repair status backwards to an earlier stage.", "warning")
            return redirect(url_for("mechanic.job_detail", booking_id=booking.id))

    prev_status = booking.status
    added = record_workflow_activity(
        booking=booking,
        previous_status=prev_status,
        new_status=new_status,
        description=notes or f"Updated from {prev_status} to {new_status} by {current_user.full_name}.",
        actor_user=current_user,
    )
    if added:
        notify_user(
            booking.customer_id,
            f"Service Update: {booking.booking_code}",
            f"Your {booking.vehicle.make} {booking.vehicle.model} is now: {new_status}.",
            "info",
            f"/customer/bookings/{booking.id}",
        )
    db.session.commit()
    flash(f"Job {booking.booking_code} updated to {new_status}.", "success")
    return redirect(url_for("mechanic.job_detail", booking_id=booking.id))


@mechanic_bp.route("/jobs/<int:booking_id>/parts", methods=["POST"])
@login_required
@role_required("mechanic")
def record_part_usage(booking_id):
    booking = _get_assigned_booking_or_403(booking_id)
    part_id = request.form.get("spare_part_id", type=int)
    quantity = request.form.get("quantity", type=int, default=1)

    if not part_id or not quantity or quantity <= 0:
        flash("Please select a valid spare part and positive quantity.", "danger")
        return redirect(url_for("mechanic.job_detail", booking_id=booking.id))

    try:
        # Atomic stock check & deduction inside database transaction
        part = db.session.query(SparePart).filter(SparePart.id == part_id).with_for_update().first()
        if not part:
            flash("Spare part not found.", "danger")
            return redirect(url_for("mechanic.job_detail", booking_id=booking.id))

        if part.stock_quantity < quantity:
            flash(f"Insufficient stock for {part.name} (available: {part.stock_quantity}).", "warning")
            return redirect(url_for("mechanic.job_detail", booking_id=booking.id))

        part.stock_quantity -= quantity
        usage = PartUsage(
            booking_id=booking.id,
            spare_part_id=part.id,
            recorded_by_id=current_user.id,
            quantity=quantity,
            unit_price_at_use=part.unit_price,
        )
        db.session.add(usage)
        db.session.flush()

        if booking.invoice:
            _ensure_or_update_invoice(booking)

        if part.is_low_stock:
            notify_admins(
                "Low Stock Alert",
                f"{part.name} ({part.part_number}) is down to {part.stock_quantity} units.",
                "warning",
                "/admin/inventory",
            )

        db.session.commit()
        flash(f"Recorded {quantity}x {part.name} for {booking.booking_code}.", "success")
    except Exception:
        db.session.rollback()
        flash("Database error while recording spare part usage.", "danger")

    return redirect(url_for("mechanic.job_detail", booking_id=booking.id))
