from datetime import date, timedelta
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
    PartUsage,
    Invoice,
    Payment,
    Review,
    Notification,
    ServiceReminder,
    GalleryVehicle,
)


def seed_gallery_vehicles():
    """Seed public GALLERY_VEHICLES table if empty (kept separate from customer vehicles)."""
    if GalleryVehicle.query.first() is not None:
        return
    entries = [
        GalleryVehicle(brand="BMW", model="330i M Sport", vehicle_type="car", category="Sedan", image_path="images/hero-car.png", fuel_type="Petrol", description="Executive sports sedan with TwinPower Turbo performance.", specifications="1998 cc | 8-Speed Automatic"),
        GalleryVehicle(brand="Mercedes-Benz", model="C 200 AMG Line", vehicle_type="car", category="Sedan", image_path="images/hero-car.png", fuel_type="Hybrid", description="Luxury sedan with 48V mild-hybrid assistance.", specifications="1496 cc | 9G-TRONIC Automatic"),
        GalleryVehicle(brand="Audi", model="Q5 Quattro", vehicle_type="car", category="SUV", image_path="images/hero-car.png", fuel_type="Petrol", description="Mid-size SUV with Quattro all-wheel-drive.", specifications="1984 cc | 7-Speed S tronic"),
        GalleryVehicle(brand="Toyota", model="Fortuner Legender", vehicle_type="car", category="SUV", image_path="images/hero-car.png", fuel_type="Diesel", description="Body-on-frame touring SUV built for durability.", specifications="2755 cc | 6-Speed Automatic"),
        GalleryVehicle(brand="Royal Enfield", model="Classic 350", vehicle_type="bike", category="Cruiser", image_path="images/workshop.png", fuel_type="Petrol", description="Classic single-cylinder J-series cruiser.", specifications="349 cc | 5-Speed Manual"),
        GalleryVehicle(brand="KTM", model="390 Duke", vehicle_type="bike", category="Street Naked", image_path="images/workshop.png", fuel_type="Petrol", description="Agile streetfighter with liquid-cooled LC4c engine.", specifications="398.6 cc | 6-Speed Manual"),
    ]
    db.session.add_all(entries)
    db.session.commit()


def seed_database():
    """Populate the database with realistic initial data if empty."""
    seed_gallery_vehicles()
    if User.query.first() is not None:
        return

    # 1. Users
    admin = User(
        full_name="Marcus Vance",
        email="admin@apexauto.com",
        phone="+1-555-0100",
        address="742 Apex Motorway, Suite 100",
        role="admin",
    )
    admin.set_password("Admin@123")

    mech1_user = User(
        full_name="Alex Rivera",
        email="alex.mechanic@apexauto.com",
        phone="+1-555-0101",
        address="180 Bayview Garage, Bay 2",
        role="mechanic",
    )
    mech1_user.set_password("Mechanic@123")

    mech2_user = User(
        full_name="Priya Nair",
        email="priya.mechanic@apexauto.com",
        phone="+1-555-0102",
        address="180 Bayview Garage, Bay 4",
        role="mechanic",
    )
    mech2_user.set_password("Mechanic@123")

    cust1 = User(
        full_name="John Carter",
        email="john.customer@apexauto.com",
        phone="+1-555-0201",
        address="45 Oakridge Avenue",
        role="customer",
    )
    cust1.set_password("Customer@123")

    cust2 = User(
        full_name="Sarah Jenkins",
        email="sarah.customer@apexauto.com",
        phone="+1-555-0202",
        address="892 Westlake Blvd",
        role="customer",
    )
    cust2.set_password("Customer@123")

    db.session.add_all([admin, mech1_user, mech2_user, cust1, cust2])
    db.session.flush()

    # 2. Mechanic Profiles
    mp1 = MechanicProfile(
        user_id=mech1_user.id,
        specialization="Engine Diagnostics & Powertrain",
        experience_years=8,
        certification="ASE Master Technician",
        is_available=True,
        hourly_rate=55.0,
    )
    mp2 = MechanicProfile(
        user_id=mech2_user.id,
        specialization="Brakes, Suspension & HVAC",
        experience_years=6,
        certification="ASE A4/A5/A7 Certified",
        is_available=True,
        hourly_rate=50.0,
    )
    db.session.add_all([mp1, mp2])
    db.session.flush()

    # 3. 10 Required Service Categories
    services_data = [
        ("Complete General Service", "General servicing", "Comprehensive 40-point inspection, fluid top-ups, filter checks, and road test.", 129.00, 120, "fa-solid fa-screwdriver-wrench"),
        ("Engine Diagnostics & Repair", "Engine repair", "OBD-II computerized diagnostics, timing, gasket, and misfire troubleshooting.", 249.00, 180, "fa-solid fa-gears"),
        ("Synthetic Oil & Filter Change", "Oil change", "Full synthetic motor oil replacement with OEM-grade oil filter and drain inspection.", 69.00, 45, "fa-solid fa-oil-can"),
        ("Brake Pad & Rotor Service", "Brake repair", "Front/rear brake pad replacement, rotor resurfacing check, and brake fluid bleed.", 159.00, 90, "fa-solid fa-compact-disc"),
        ("Battery Health & Replacement", "Battery replacement", "Load testing, alternator voltage check, terminal cleaning, and battery swap.", 119.00, 45, "fa-solid fa-car-battery"),
        ("Performance Tyre Replacement", "Tyre replacement", "Precision tyre mounting, high-speed balancing, and valve stem replacement.", 189.00, 60, "fa-solid fa-circle-dot"),
        ("Automotive AC Recharge & Repair", "AC repair", "Refrigerant leak test, compressor check, cabin filter, and R134a/R1234yf recharge.", 139.00, 90, "fa-solid fa-snowflake"),
        ("Precision Detailing & Wash", "Car washing", "Foam cannon exterior wash, ceramic sealant, interior vacuum, and leather care.", 49.00, 60, "fa-solid fa-soap"),
        ("4-Wheel Laser Alignment", "Wheel alignment", "Laser-guided camber, caster, and toe calibration for optimal tyre wear.", 89.00, 60, "fa-solid fa-compass"),
        ("Pre-Purchase & Safety Inspection", "Vehicle inspection", "Full chassis, suspension, emissions, and safety systems diagnostic report.", 79.00, 60, "fa-solid fa-clipboard-check"),
    ]
    services = []
    for name, cat, desc, price, dur, icon in services_data:
        s = Service(
            name=name,
            category=cat,
            description=desc,
            base_price=price,
            estimated_duration_mins=dur,
            icon_class=icon,
            is_active=True,
        )
        services.append(s)
    db.session.add_all(services)
    db.session.flush()

    # 4. Vehicles
    v1 = Vehicle(
        user_id=cust1.id,
        make="BMW",
        model="330i M Sport",
        year=2022,
        license_plate="APX-3301",
        vin="WBA5R1C09NFH12345",
        color="Alpine White",
        fuel_type="Petrol",
        mileage=28400,
    )
    v2 = Vehicle(
        user_id=cust1.id,
        make="Toyota",
        model="RAV4 Hybrid",
        year=2021,
        license_plate="APX-7742",
        vin="JTMRWRFV5MD098765",
        color="Midnight Black",
        fuel_type="Hybrid",
        mileage=41200,
    )
    v3 = Vehicle(
        user_id=cust2.id,
        make="Audi",
        model="Q5 Quattro",
        year=2023,
        license_plate="APX-9055",
        vin="WA1BAAFY1P2054321",
        color="Daytona Grey",
        fuel_type="Petrol",
        mileage=16500,
    )
    db.session.add_all([v1, v2, v3])
    db.session.flush()

    # 5. Spare Parts Inventory
    parts = [
        SparePart(part_number="SP-OIL-5W30", name="Full Synthetic 5W-30 Oil (5L)", category="Fluids", unit_price=42.00, stock_quantity=28, min_stock_level=8, supplier="Castrol Pro"),
        SparePart(part_number="SP-FLT-102", name="OEM Spin-On Oil Filter", category="Filters", unit_price=14.50, stock_quantity=35, min_stock_level=10, supplier="Bosch Auto"),
        SparePart(part_number="SP-BRK-440", name="Ceramic Front Brake Pads (Set)", category="Brakes", unit_price=78.00, stock_quantity=12, min_stock_level=5, supplier="Brembo"),
        SparePart(part_number="SP-BAT-AGM", name="12V AGM Performance Battery", category="Electrical", unit_price=165.00, stock_quantity=3, min_stock_level=5, supplier="Optima"),
        SparePart(part_number="SP-AIR-210", name="HEPA Cabin Air Filter", category="Filters", unit_price=24.00, stock_quantity=4, min_stock_level=6, supplier="Mann-Filter"),
        SparePart(part_number="SP-SPK-990", name="Iridium Spark Plug (4-Pack)", category="Engine", unit_price=52.00, stock_quantity=16, min_stock_level=4, supplier="NGK"),
    ]
    db.session.add_all(parts)
    db.session.flush()

    today = date.today()

    # 6. Sample Bookings
    # Booking 1: Completed & Delivered (with Invoice, Demo Payment, Review)
    b1 = Booking(
        booking_code="BK-2026-1001",
        customer_id=cust1.id,
        vehicle_id=v1.id,
        service_id=services[2].id,  # Oil change
        booking_date=today - timedelta(days=12),
        time_slot="10:30 AM",
        status="Delivered",
        notes="Please check front wiper blades as well.",
    )
    # Booking 2: Service In Progress (assigned to Alex)
    b2 = Booking(
        booking_code="BK-2026-1002",
        customer_id=cust2.id,
        vehicle_id=v3.id,
        service_id=services[3].id,  # Brake repair
        booking_date=today,
        time_slot="02:00 PM",
        status="Service In Progress",
        notes="Slight squeak when braking at low speeds.",
    )
    # Booking 3: Booking Requested (awaiting admin confirmation & mechanic)
    b3 = Booking(
        booking_code="BK-2026-1003",
        customer_id=cust1.id,
        vehicle_id=v2.id,
        service_id=services[0].id,  # General servicing
        booking_date=today + timedelta(days=2),
        time_slot="09:00 AM",
        status="Booking Requested",
        notes="40,000 km scheduled maintenance.",
    )
    db.session.add_all([b1, b2, b3])
    db.session.flush()

    # Assignments
    db.session.add(MechanicAssignment(booking_id=b1.id, mechanic_id=mp1.id, assigned_by_id=admin.id, notes="Routine oil & filter"))
    db.session.add(MechanicAssignment(booking_id=b2.id, mechanic_id=mp2.id, assigned_by_id=admin.id, notes="Inspect front pads and rotors"))

    # Service Updates
    for st in ["Booking Requested", "Booking Confirmed", "Vehicle Received", "Inspection", "Service In Progress", "Quality Check", "Ready for Delivery", "Delivered"]:
        db.session.add(ServiceUpdate(booking_id=b1.id, updated_by_id=mech1_user.id, status=st, notes=f"Stage {st} completed."))

    for st in ["Booking Requested", "Booking Confirmed", "Vehicle Received", "Inspection", "Service In Progress"]:
        db.session.add(ServiceUpdate(booking_id=b2.id, updated_by_id=mech2_user.id, status=st, notes=f"Moved to {st}."))

    db.session.add(ServiceUpdate(booking_id=b3.id, updated_by_id=cust1.id, status="Booking Requested", notes="Customer submitted booking request."))

    # Part Usage for b1 & b2
    pu1 = PartUsage(booking_id=b1.id, spare_part_id=parts[0].id, recorded_by_id=mech1_user.id, quantity=1, unit_price_at_use=parts[0].unit_price)
    pu2 = PartUsage(booking_id=b1.id, spare_part_id=parts[1].id, recorded_by_id=mech1_user.id, quantity=1, unit_price_at_use=parts[1].unit_price)
    pu3 = PartUsage(booking_id=b2.id, spare_part_id=parts[2].id, recorded_by_id=mech2_user.id, quantity=1, unit_price_at_use=parts[2].unit_price)
    db.session.add_all([pu1, pu2, pu3])

    # Invoice for b1
    inv1 = Invoice(
        invoice_number="INV-2026-1001",
        booking_id=b1.id,
        labour_charges=services[2].base_price,
        parts_cost=parts[0].unit_price + parts[1].unit_price,
        additional_charges=0.0,
        tax_rate=18.0,
        payment_status="Demo Paid",
    )
    inv1.recalculate()
    db.session.add(inv1)
    db.session.flush()

    pay1 = Payment(
        invoice_id=inv1.id,
        amount=inv1.total_amount,
        payment_method="Demo Card",
        transaction_ref="DEMO-TXN-884120",
        is_demo=True,
        status="Demo Completed",
    )
    db.session.add(pay1)

    # Review for b1
    rev1 = Review(
        booking_id=b1.id,
        customer_id=cust1.id,
        rating=5,
        comment="Seamless drop-off, transparent live tracking, and my BMW drives like new.",
        is_approved=True,
        admin_response="Thank you John! Always a pleasure servicing your 330i.",
    )
    db.session.add(rev1)

    # Service Reminders
    rem1 = ServiceReminder(
        vehicle_id=v1.id,
        customer_id=cust1.id,
        service_type="Synthetic Oil & Filter Change",
        last_service_date=today - timedelta(days=12),
        next_service_date=today + timedelta(days=168),
        reminder_note="Recommended every 6 months or 8,000 km.",
    )
    rem2 = ServiceReminder(
        vehicle_id=v2.id,
        customer_id=cust1.id,
        service_type="4-Wheel Laser Alignment",
        last_service_date=today - timedelta(days=180),
        next_service_date=today + timedelta(days=7),
        reminder_note="Due soon for annual alignment check.",
    )
    db.session.add_all([rem1, rem2])

    # Notifications
    db.session.add(Notification(
        user_id=admin.id,
        title="Low Stock Alert",
        message="12V AGM Performance Battery (3 left) and HEPA Cabin Air Filter (4 left) are below minimum stock.",
        notif_type="warning",
        link_url="/admin/inventory",
    ))
    db.session.add(Notification(
        user_id=cust1.id,
        title="Upcoming Service Reminder",
        message="Your 2021 Toyota RAV4 Hybrid is due for 4-Wheel Laser Alignment in 7 days.",
        notif_type="info",
        link_url="/customer/reminders",
    ))

    db.session.commit()
