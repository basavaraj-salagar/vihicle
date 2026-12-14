import os
from flask import current_app
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_invoice_pdf(invoice) -> str:
    """Generate a professional PDF invoice and return its relative path inside uploads/."""
    invoice_dir = current_app.config["INVOICE_FOLDER"]
    os.makedirs(invoice_dir, exist_ok=True)
    filename = f"{invoice.invoice_number}.pdf"
    full_path = os.path.join(invoice_dir, filename)

    doc = SimpleDocTemplate(
        full_path,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ApexTitle",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=colors.HexColor("#0B1120"),
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "ApexSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#4A5568"),
    )
    section_style = ParagraphStyle(
        "ApexSection",
        parent=styles["Heading3"],
        fontSize=11,
        textColor=colors.HexColor("#FF6B35"),
        spaceBefore=8,
        spaceAfter=4,
    )

    booking = invoice.booking
    customer = booking.customer
    vehicle = booking.vehicle
    service = booking.service

    elements = []

    # Header banner
    header_data = [
        [
            Paragraph("<b>APEXAUTO</b> SERVICE CENTER", title_style),
            Paragraph(
                f"<b>INVOICE #{invoice.invoice_number}</b><br/>"
                f"Booking: {booking.booking_code}<br/>"
                f"Date: {invoice.created_at.strftime('%d %b %Y')}<br/>"
                f"Status: <b>{invoice.payment_status.upper()}</b>",
                ParagraphStyle("RightInfo", parent=sub_style, alignment=2),
            ),
        ]
    ]
    header_table = Table(header_data, colWidths=[105 * mm, 69 * mm])
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, 0), 2, colors.HexColor("#FF6B35")),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 10))

    # Customer & Vehicle Info
    info_data = [
        [
            Paragraph("<b>BILLED TO</b>", section_style),
            Paragraph("<b>VEHICLE DETAILS</b>", section_style),
        ],
        [
            Paragraph(
                f"{customer.full_name}<br/>"
                f"Email: {customer.email}<br/>"
                f"Phone: {customer.phone}<br/>"
                f"{customer.address or ''}",
                sub_style,
            ),
            Paragraph(
                f"{vehicle.year} {vehicle.make} {vehicle.model}<br/>"
                f"Plate: {vehicle.license_plate}<br/>"
                f"Fuel: {vehicle.fuel_type} | Mileage: {vehicle.mileage:,} km<br/>"
                f"Service Date: {booking.booking_date.strftime('%d %b %Y')} ({booking.time_slot})",
                sub_style,
            ),
        ],
    ]
    info_table = Table(info_data, colWidths=[87 * mm, 87 * mm])
    info_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F7FAFC")),
                ("BOX", (0, 1), (-1, 1), 0.5, colors.HexColor("#E2E8F0")),
                ("PADDING", (0, 1), (-1, 1), 8),
            ]
        )
    )
    elements.append(info_table)
    elements.append(Spacer(1, 12))

    # Line items
    elements.append(Paragraph("SERVICE & PARTS BREAKDOWN", section_style))
    items_data = [["Item Description", "Qty", "Unit Price", "Amount"]]
    items_data.append([f"Service Labour: {service.name} ({service.category})", "1", f"${invoice.labour_charges:,.2f}", f"${invoice.labour_charges:,.2f}"])

    for usage in booking.part_usages:
        items_data.append([
            f"Part: {usage.spare_part.name} ({usage.spare_part.part_number})",
            str(usage.quantity),
            f"${usage.unit_price_at_use:,.2f}",
            f"${usage.subtotal:,.2f}",
        ])

    if invoice.additional_charges > 0:
        items_data.append(["Additional Diagnostics / Consumables", "1", f"${invoice.additional_charges:,.2f}", f"${invoice.additional_charges:,.2f}"])

    subtotal = invoice.labour_charges + invoice.parts_cost + invoice.additional_charges
    items_data.append(["", "", "Subtotal", f"${subtotal:,.2f}"])
    items_data.append(["", "", f"Tax ({invoice.tax_rate:.1f}%)", f"${invoice.tax_amount:,.2f}"])
    items_data.append(["", "", "TOTAL AMOUNT", f"${invoice.total_amount:,.2f}"])

    items_table = Table(items_data, colWidths=[96 * mm, 18 * mm, 30 * mm, 30 * mm])
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101A2B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -4), 0.5, colors.HexColor("#CBD5E0")),
                ("LINEABOVE", (2, -3), (-1, -3), 0.8, colors.HexColor("#718096")),
                ("FONTNAME", (2, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (2, -1), (-1, -1), colors.HexColor("#FFF5F0")),
                ("TEXTCOLOR", (2, -1), (-1, -1), colors.HexColor("#FF6B35")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 16))

    note_text = (
        "Thank you for trusting ApexAuto Service Center. "
        "All parts and workmanship carry a 90-day / 3,000 km service warranty."
    )
    if invoice.payment_status == "Demo Paid":
        note_text += " [NOTE: Marked as DEMO PAID for development testing — not a real payment transaction.]"
    elements.append(Paragraph(note_text, sub_style))

    doc.build(elements)
    return f"invoices/{filename}"
