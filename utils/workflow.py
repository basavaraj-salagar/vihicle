import uuid
from flask import current_app
from extensions import db
from models import (
    Booking,
    ServiceUpdate,
    ServiceActivityLog,
    Invoice,
    SERVICE_STATUSES,
    ALL_BOOKING_STATUSES,
)


def validate_workflow_transition(current_status: str, target_status: str) -> tuple[bool, str]:
    """Validate that a workflow transition is legal and does not go backwards or alter terminal states."""
    if target_status not in ALL_BOOKING_STATUSES:
        return False, "Invalid workflow status selected."

    if current_status in ("Delivered", "Cancelled"):
        return False, f"Booking is already {current_status} and cannot be modified."

    if target_status == "Cancelled":
        return True, ""

    if current_status in SERVICE_STATUSES and target_status in SERVICE_STATUSES:
        cur_idx = SERVICE_STATUSES.index(current_status)
        tgt_idx = SERVICE_STATUSES.index(target_status)
        if tgt_idx < cur_idx:
            return False, f"Cannot move workflow backwards from '{current_status}' to '{target_status}'."
        if tgt_idx == cur_idx:
            return False, f"Booking is already at '{current_status}'."

    return True, ""


def ensure_invoice_for_booking(booking: Booking) -> Invoice:
    """Create or recalculate invoice when booking reaches Ready for Delivery / Delivered."""
    parts_cost = round(sum(pu.subtotal for pu in booking.part_usages), 2)
    invoice = booking.invoice
    if not invoice:
        invoice = Invoice(
            invoice_number=f"INV-{booking.booking_date.year}-{uuid.uuid4().hex[:5].upper()}",
            booking_id=booking.id,
            labour_charges=booking.service.base_price,
            parts_cost=parts_cost,
            additional_charges=0.0,
            discount=0.0,
            tax_rate=current_app.config.get("DEFAULT_TAX_RATE", 18.0),
            payment_status="Unpaid",
        )
        db.session.add(invoice)
    else:
        invoice.parts_cost = parts_cost
    invoice.recalculate()
    return invoice


def record_workflow_activity(
    booking: Booking,
    previous_status: str,
    new_status: str,
    description: str,
    actor_user=None,
    update_booking_status: bool = True,
) -> bool:
    """
    Persist a workflow change to SQLite (`bookings`, `service_activity_log`, `service_updates`),
    preventing duplicate consecutive identical entries. Returns True if a new log was added.
    """
    clean_desc = (description or f"Status changed to {new_status}.").strip()

    # Prevent duplicate consecutive identical activity log entries
    last_log = (
        ServiceActivityLog.query.filter_by(booking_id=booking.id)
        .order_by(ServiceActivityLog.id.desc())
        .first()
    )
    if (
        last_log
        and last_log.previous_status == (previous_status or "")
        and last_log.new_status == new_status
        and last_log.activity_description == clean_desc
    ):
        return False

    if update_booking_status:
        booking.status = new_status

    actor_id = actor_user.id if actor_user else None
    actor_name = actor_user.full_name if actor_user else "System"
    actor_role = actor_user.role if actor_user else "system"

    log_entry = ServiceActivityLog(
        booking_id=booking.id,
        previous_status=previous_status or "",
        new_status=new_status,
        activity_description=clean_desc,
        updated_by_id=actor_id,
        updated_by_name=actor_name,
        updated_by_role=actor_role,
    )
    db.session.add(log_entry)

    # Keep ServiceUpdate synchronized for backward compatibility
    db.session.add(
        ServiceUpdate(
            booking_id=booking.id,
            updated_by_id=actor_id,
            status=new_status,
            notes=clean_desc,
        )
    )

    if new_status in ("Ready for Delivery", "Delivered"):
        ensure_invoice_for_booking(booking)

    return True


def get_stage_timestamps(booking: Booking) -> dict[str, str]:
    """Return formatted completion timestamps for each workflow stage from SQLite logs."""
    timestamps: dict[str, str] = {}
    for log in booking.activity_logs:
        if log.new_status in SERVICE_STATUSES and log.new_status not in timestamps:
            timestamps[log.new_status] = log.created_at.strftime("%d %b %Y, %H:%M")
    # Fallback to ServiceUpdate for older bookings created before service_activity_log existed
    for upd in booking.updates:
        if upd.status in SERVICE_STATUSES and upd.status not in timestamps:
            timestamps[upd.status] = upd.created_at.strftime("%d %b %Y, %H:%M")
    return timestamps


def get_combined_activity_logs(booking: Booking) -> list[dict]:
    """Return unified chronological activity log entries without losing legacy ServiceUpdate history."""
    logs = [
        {
            "id": log.id,
            "previous_status": log.previous_status,
            "new_status": log.new_status,
            "description": log.activity_description,
            "updated_by": f"{log.updated_by_name} ({log.updated_by_role.title()})",
            "timestamp": log.created_at.strftime("%d %b %Y, %H:%M"),
            "_sort_ts": log.created_at,
        }
        for log in booking.activity_logs
    ]
    seen_pairs = {(l["new_status"], l["description"]) for l in logs}
    for upd in booking.updates:
        if (upd.status, upd.notes) not in seen_pairs:
            logs.append(
                {
                    "id": upd.id,
                    "previous_status": "",
                    "new_status": upd.status,
                    "description": upd.notes,
                    "updated_by": upd.updated_by.full_name if upd.updated_by else "System",
                    "timestamp": upd.created_at.strftime("%d %b %Y, %H:%M"),
                    "_sort_ts": upd.created_at,
                }
            )
    logs.sort(key=lambda x: x["_sort_ts"])
    return logs
