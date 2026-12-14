import io
from datetime import date, timedelta
import pytest
from PIL import Image

from app import create_app
from config import TestingConfig
from extensions import db
from models import User, MechanicProfile, Vehicle, Service, Booking, SparePart, Invoice
from seed import seed_database
from utils.ai_damage import analyze_vehicle_damage


@pytest.fixture
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        seed_database()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password):
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_public_pages(client):
    for path in ["/", "/about", "/services", "/contact", "/login", "/register", "/forgot-password", "/auth/login", "/auth/register"]:
        resp = client.get(path)
        assert resp.status_code == 200


def test_phase2_registration_duplicate_email_and_role_tampering(client, app):
    # 1. Valid customer registration (even if attacker tampers role='admin' in payload)
    resp = client.post(
        "/register",
        data={
            "full_name": "Kiran Rao",
            "phone": "+91-9876543210",
            "email": "kiran.rao@example.com",
            "address": "12 MG Road, Bengaluru",
            "password": "Password123",
            "confirm_password": "Password123",
            "role": "admin",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "/customer/dashboard" in resp.location

    with app.app_context():
        user = User.query.filter_by(email="kiran.rao@example.com").first()
        assert user is not None
        assert user.role == "customer"
        assert user.is_active is True
        assert user.password_hash != "Password123"
        assert user.check_password("Password123") is True

    client.get("/logout")

    # 2. Duplicate email must be blocked cleanly
    dup_resp = client.post(
        "/register",
        data={
            "full_name": "Kiran Duplicate",
            "phone": "+91-9876543211",
            "email": "kiran.rao@example.com",
            "address": "Other Address",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert dup_resp.status_code == 200
    assert b"already exists" in dup_resp.data

    with app.app_context():
        assert User.query.filter_by(email="kiran.rao@example.com").count() == 1


def test_phase2_login_roles_logout_and_invalid_password(client, app):
    # Invalid password
    bad_resp = client.post(
        "/login",
        data={"email": "john.customer@apexauto.com", "password": "WrongPassword"},
        follow_redirects=True,
    )
    assert bad_resp.status_code == 200
    assert b"Invalid email or password" in bad_resp.data

    # Customer login redirects to /customer/dashboard
    cust_resp = client.post(
        "/login",
        data={"email": "john.customer@apexauto.com", "password": "Customer@123", "remember_me": "y"},
        follow_redirects=False,
    )
    assert cust_resp.status_code == 302
    assert "/customer/dashboard" in cust_resp.location
    assert client.get("/customer/dashboard").status_code == 200
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/mechanic/dashboard").status_code == 403

    # Logout clears session
    out_resp = client.get("/logout", follow_redirects=False)
    assert out_resp.status_code == 302
    assert client.get("/customer/dashboard").status_code == 302

    # Admin login redirects to /admin/dashboard and creates a new mechanic
    admin_resp = client.post(
        "/login",
        data={"email": "admin@apexauto.com", "password": "Admin@123"},
        follow_redirects=False,
    )
    assert admin_resp.status_code == 302
    assert "/admin/dashboard" in admin_resp.location
    dash_html = client.get("/admin/dashboard").data
    assert b"Total Customers" in dash_html
    assert b"Total Mechanics" in dash_html
    assert b"Total Bookings" in dash_html
    assert client.get("/customer/dashboard").status_code == 403
    assert client.get("/mechanic/dashboard").status_code == 403

    mech_create = client.post(
        "/admin/mechanics",
        data={
            "full_name": "Ravi Kumar",
            "email": "ravi.mechanic@apexauto.com",
            "phone": "+91-9988776655",
            "specialization": "EV & Hybrid Systems",
            "experience_years": "5",
            "password": "MechPass123",
        },
        follow_redirects=True,
    )
    assert mech_create.status_code == 200
    assert b"Ravi Kumar" in mech_create.data
    client.get("/logout")

    # Newly created Mechanic logs in and reaches /mechanic/dashboard
    mech_login = client.post(
        "/login",
        data={"email": "ravi.mechanic@apexauto.com", "password": "MechPass123"},
        follow_redirects=False,
    )
    assert mech_login.status_code == 302
    assert "/mechanic/dashboard" in mech_login.location
    mech_dash = client.get("/mechanic/dashboard").data
    assert b"Assigned Jobs" in mech_dash
    assert b"Pending Tasks" in mech_dash
    assert b"Completed Jobs" in mech_dash


def test_phase2_cli_create_admin(app):
    runner = app.test_cli_runner()
    result = runner.invoke(
        args=[
            "create-admin",
            "--name",
            "Super Admin",
            "--email",
            "cli.admin@apexauto.com",
            "--phone",
            "+91-9000012345",
            "--password",
            "CliAdmin@123",
        ]
    )
    assert result.exit_code == 0
    assert "Admin account created successfully" in result.output

    with app.app_context():
        created = User.query.filter_by(email="cli.admin@apexauto.com").first()
        assert created is not None
        assert created.role == "admin"
        assert created.password_hash != "CliAdmin@123"
        assert created.check_password("CliAdmin@123") is True


def test_rbac_protection(client):
    # Unauthenticated redirects to login
    assert client.get("/admin/dashboard").status_code == 302
    assert client.get("/mechanic/dashboard").status_code == 302
    assert client.get("/customer/dashboard").status_code == 302

    # Customer cannot access admin or mechanic
    login(client, "john.customer@apexauto.com", "Customer@123")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/mechanic/dashboard").status_code == 403
    assert client.get("/customer/dashboard").status_code == 200
    client.get("/auth/logout")

    # Mechanic cannot access admin or customer
    login(client, "alex.mechanic@apexauto.com", "Mechanic@123")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.get("/customer/dashboard").status_code == 403
    assert client.get("/mechanic/dashboard").status_code == 200


def test_booking_and_slot_conflict_prevention(client, app):
    login(client, "john.customer@apexauto.com", "Customer@123")
    with app.app_context():
        vehicle = Vehicle.query.filter_by(license_plate="APX-3301").first()
        service = Service.query.first()
        v_id, s_id = vehicle.id, service.id

    target_date = (date.today() + timedelta(days=5)).isoformat()
    # Slot capacity is 2 by default
    for _ in range(2):
        resp = client.post(
            "/customer/book",
            data={
                "vehicle_id": v_id,
                "service_id": s_id,
                "booking_date": target_date,
                "time_slot": "09:00 AM",
                "notes": "Routine check",
            },
            follow_redirects=True,
        )
        assert resp.status_code == 200
        assert b"submitted" in resp.data

    # 3rd booking on same date & slot must be rejected
    resp3 = client.post(
        "/customer/book",
        data={
            "vehicle_id": v_id,
            "service_id": s_id,
            "booking_date": target_date,
            "time_slot": "09:00 AM",
            "notes": "Conflict test",
        },
        follow_redirects=True,
    )
    assert b"fully booked" in resp3.data


def test_end_to_end_assign_mechanic_parts_invoice_pdf(client, app):
    # 1. Admin assigns BK-2026-1003 to Alex Rivera
    login(client, "admin@apexauto.com", "Admin@123")
    with app.app_context():
        b3 = Booking.query.filter_by(booking_code="BK-2026-1003").first()
        mp1 = MechanicProfile.query.first()
        part = SparePart.query.filter_by(part_number="SP-OIL-5W30").first()
        initial_stock = part.stock_quantity
        b3_id, mp1_id, part_id = b3.id, mp1.id, part.id

    resp = client.post(
        f"/admin/bookings/{b3_id}/assign",
        data={"mechanic_id": mp1_id, "notes": "Assigned in test"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Assigned" in resp.data
    client.get("/auth/logout")

    # 2. Mechanic records part usage & marks Ready for Delivery
    login(client, "alex.mechanic@apexauto.com", "Mechanic@123")
    resp = client.post(
        f"/mechanic/jobs/{b3_id}/parts",
        data={"spare_part_id": part_id, "quantity": 2},
        follow_redirects=True,
    )
    assert resp.status_code == 200

    with app.app_context():
        part_after = db.session.get(SparePart, part_id)
        assert part_after.stock_quantity == initial_stock - 2

    # Attempting to deduct more than available stock must be rejected
    resp_over = client.post(
        f"/mechanic/jobs/{b3_id}/parts",
        data={"spare_part_id": part_id, "quantity": 9999},
        follow_redirects=True,
    )
    assert b"Insufficient stock" in resp_over.data

    # Mark Ready for Delivery -> auto-generates Invoice
    resp_status = client.post(
        f"/mechanic/jobs/{b3_id}/status",
        data={"status": "Ready for Delivery", "notes": "All checks passed"},
        follow_redirects=True,
    )
    assert resp_status.status_code == 200
    client.get("/auth/logout")

    # 3. Customer downloads PDF invoice & runs Demo Pay
    login(client, "john.customer@apexauto.com", "Customer@123")
    with app.app_context():
        inv = Invoice.query.filter_by(booking_id=b3_id).first()
        assert inv is not None
        assert inv.parts_cost > 0
        inv_id = inv.id

    pdf_resp = client.get(f"/customer/invoices/{inv_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data.startswith(b"%PDF")

    pay_resp = client.post(f"/customer/invoices/{inv_id}/demo-pay", follow_redirects=True)
    assert pay_resp.status_code == 200
    assert b"Demo Paid" in pay_resp.data


def test_ai_damage_unconfigured_does_not_fabricate(app):
    with app.app_context():
        app.config["GEMINI_API_KEY"] = ""
        res = analyze_vehicle_damage("damage/nonexistent.jpg")
        assert res["connected"] is False
        assert res["status"] == "not_configured"
        assert res["detections"] == []


def test_all_role_pages_render_200(client):
    # Admin pages
    login(client, "admin@apexauto.com", "Admin@123")
    for path in [
        "/admin/dashboard",
        "/admin/bookings",
        "/admin/services",
        "/admin/mechanics",
        "/admin/inventory",
        "/admin/invoices",
        "/admin/customers",
        "/admin/reviews",
    ]:
        assert client.get(path).status_code == 200, f"Failed on {path}"
    client.get("/auth/logout")

    # Mechanic pages
    login(client, "alex.mechanic@apexauto.com", "Mechanic@123")
    for path in ["/mechanic/dashboard", "/mechanic/jobs/1"]:
        assert client.get(path).status_code == 200, f"Failed on {path}"
    client.get("/auth/logout")

    # Customer pages
    login(client, "john.customer@apexauto.com", "Customer@123")
    for path in [
        "/customer/dashboard",
        "/customer/vehicles",
        "/customer/book",
        "/customer/bookings",
        "/customer/bookings/1",
        "/customer/invoices",
        "/customer/reminders",
        "/customer/profile",
    ]:
        assert client.get(path).status_code == 200, f"Failed on {path}"


def test_login_page_does_not_expose_passwords_and_active_services_logic(client):
    login_html = client.get("/auth/login").data.decode()
    assert "Admin@123" not in login_html
    assert "Mechanic@123" not in login_html
    assert "Customer@123" not in login_html

    # John has BK-2026-1001 (Delivered) and BK-2026-1003 (Booking Requested) -> 0 ongoing active repairs
    login(client, "john.customer@apexauto.com", "Customer@123")
    dash_html = client.get("/customer/dashboard").data.decode()
    assert "Active Services" in dash_html
    assert '<div class="fs-2 fw-bold text-white">0</div>' in dash_html

    # Full vehicle detail editing (GET + POST)
    edit_page = client.get("/customer/vehicles/1/edit")
    assert edit_page.status_code == 200
    assert b"Save Vehicle Details" in edit_page.data
    upd = client.post(
        "/customer/vehicles/1/edit",
        data={
            "make": "BMW",
            "model": "330i M Sport LCI",
            "year": "2023",
            "license_plate": "APX-3301",
            "color": "Sapphire Black",
            "fuel_type": "Petrol",
            "mileage": "31500",
        },
        follow_redirects=True,
    )
    assert upd.status_code == 200
    assert b"330i M Sport LCI" in upd.data
    assert b"31,500 km" in upd.data

    # Booking editing (BK-2026-1003 is Booking Requested -> editable; BK-2026-1001 is Delivered -> blocked)
    edit_bk_page = client.get("/customer/bookings/3/edit")
    assert edit_bk_page.status_code == 200
    assert b"Edit Service Booking" in edit_bk_page.data
    new_date = (date.today() + timedelta(days=4)).isoformat()
    bk_upd = client.post(
        "/customer/bookings/3/edit",
        data={
            "vehicle_id": 1,
            "service_id": 2,
            "booking_date": new_date,
            "time_slot": "03:30 PM",
            "notes": "Updated notes from track bookings",
        },
        follow_redirects=True,
    )
    assert bk_upd.status_code == 200
    assert b"Updated notes from track bookings" in bk_upd.data
    assert b"03:30 PM" in bk_upd.data

    delivered_edit = client.get("/customer/bookings/1/edit", follow_redirects=True)
    assert b"Only requested or confirmed bookings can be edited" in delivered_edit.data


def test_help_page_and_status_guard(client, app):
    help_resp = client.get("/help")
    assert help_resp.status_code == 200
    assert "How to Register" in help_resp.data.decode("utf-8")

    # Mechanic cannot move booking status backwards (BK-2026-1002 is Service In Progress)
    login(client, "priya.mechanic@apexauto.com", "Mechanic@123")
    back_resp = client.post(
        "/mechanic/jobs/2/status",
        data={"status": "Inspection", "notes": "Trying backwards"},
        follow_redirects=True,
    )
    assert b"Cannot move repair status backwards" in back_resp.data


def test_8_step_workflow_tracking_live_sync_reschedule_cancel(client, app):
    from models import Booking, ServiceActivityLog, SERVICE_STATUSES

    # 1. Customer creates a new booking
    login(client, "john.customer@apexauto.com", "Customer@123")
    target_date = (date.today() + timedelta(days=6)).isoformat()
    create_resp = client.post(
        "/customer/book",
        data={
            "vehicle_id": 1,
            "service_id": 1,
            "booking_date": target_date,
            "time_slot": "10:30 AM",
            "notes": "8-step workflow test",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert b"12% Complete" in create_resp.data

    with app.app_context():
        bk = Booking.query.filter_by(notes="8-step workflow test").first()
        assert bk is not None
        bk_id = bk.id
        assert bk.status == "Booking Requested"
        assert ServiceActivityLog.query.filter_by(booking_id=bk_id).count() == 1

    # Reschedule preserves booking ID & logs activity
    resched_date = (date.today() + timedelta(days=7)).isoformat()
    resched_resp = client.post(
        f"/customer/bookings/{bk_id}/reschedule",
        data={"booking_date": resched_date, "time_slot": "12:00 PM"},
        follow_redirects=True,
    )
    assert resched_resp.status_code == 200
    assert b"12:00 PM" in resched_resp.data
    client.get("/auth/logout")

    # 2. Admin opens booking detail and advances through all remaining 7 stages
    login(client, "admin@apexauto.com", "Admin@123")
    assert client.get(f"/admin/bookings/{bk_id}").status_code == 200

    for st in SERVICE_STATUSES[1:]:
        upd = client.post(
            f"/admin/bookings/{bk_id}/status",
            data={"status": st, "notes": f"Completed {st}"},
            follow_redirects=True,
        )
        assert upd.status_code == 200

    # Invalid backwards transition is rejected
    bad_upd = client.post(
        f"/admin/bookings/{bk_id}/status",
        data={"status": "Inspection", "notes": "Invalid"},
        follow_redirects=True,
    )
    assert b"already Delivered" in bad_upd.data
    client.get("/auth/logout")

    # 3. Customer sees 100% Complete, all logs, and live status-json endpoint
    login(client, "john.customer@apexauto.com", "Customer@123")
    track_html = client.get(f"/customer/bookings/{bk_id}").data.decode("utf-8")
    assert "100% Complete" in track_html
    assert "Completed Delivered" in track_html
    status_json = client.get(f"/customer/bookings/{bk_id}/status-json").get_json()
    assert status_json["status"] == "Delivered"
    assert status_json["progress_percent"] == 100
    assert status_json["logs_count"] >= 9

    # 4. Cancel test on BK-2026-1003 preserves history
    cancel_resp = client.post("/customer/bookings/3/cancel", follow_redirects=True)
    assert cancel_resp.status_code == 200
    assert b"Cancelled" in cancel_resp.data
    with app.app_context():
        logs_3 = ServiceActivityLog.query.filter_by(booking_id=3).all()
        assert any(l.new_status == "Cancelled" for l in logs_3)
