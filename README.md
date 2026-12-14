# ApexAuto — Vehicle Service Management System

A full-stack Python Flask web application for managing automotive service centers with a dark automotive UI, role-based portals (**Admin**, **Customer**, **Mechanic**), 8-stage live service tracking, atomic spare-parts inventory management, ReportLab PDF invoice generation, and optional Gemini Vision AI vehicle damage pre-screening.

---

## ಕನ್ನಡ ವಿವರಣೆ (Kannada Guide for Beginners)

**ApexAuto** ಒಂದು ವಾಹನ ಸೇವಾ ನಿರ್ವಹಣಾ ವೆಬ್ ಅಪ್ಲಿಕೇಶನ್ ಆಗಿದೆ (Vehicle Service Management System). ಇದರಲ್ಲಿ ಮೂರು ಮುಖ್ಯ ಬಳಕೆದಾರರ ಪಾತ್ರಗಳಿವೆ (User Roles):

1. **Admin (ನಿರ್ವಾಹಕರು):** ಗ್ರಾಹಕರು (Customers), ಮೆಕ್ಯಾನಿಕ್‌ಗಳು (Mechanics), ಬುಕಿಂಗ್‌ಗಳು, ಮತ್ತು ಸೇವಾ ವಿಭಾಗಗಳನ್ನು ನಿರ್ವಹಿಸಬಹುದು.
2. **Customer (ಗ್ರಾಹಕರು):** ಖಾತೆ ರಚಿಸಬಹುದು (`/register`), ಲಾಗಿನ್ ಆಗಬಹುದು (`/login`), ತಮ್ಮ ವಾಹನಗಳನ್ನು ಸೇರಿಸಬಹುದು, ಮತ್ತು ಸರ್ವಿಸ್ ಬುಕ್ ಮಾಡಬಹುದು.
3. **Mechanic (ಮೆಕ್ಯಾನಿಕ್):** ತಮಗೆ ನಿಯೋಜಿಸಲಾದ ವಾಹನಗಳ ಕೆಲಸಗಳನ್ನು ನೋಡಬಹುದು ಮತ್ತು ಸೇವೆಯ ಸ್ಥಿತಿಯನ್ನು (Service Progress) ನವೀಕರಿಸಬಹುದು.

### ಪ್ರಮುಖ ಸುರಕ್ಷತಾ ನಿಯಮಗಳು (Security in Phase 2)
- ಸಾರ್ವಜನಿಕ ನೋಂದಣಿ (`/register`) ಮೂಲಕ ಕೇವಲ **Customer** ಖಾತೆಯನ್ನು ಮಾತ್ರ ರಚಿಸಬಹುದು. ಯಾರೂ ಸ್ವತಃ Admin ಅಥವಾ Mechanic ಆಗಲು ಸಾಧ್ಯವಿಲ್ಲ.
- ಪಾಸ್‌ವರ್ಡ್‌ಗಳನ್ನು ನೇರವಾಗಿ ಸೇವ್ ಮಾಡುವುದಿಲ್ಲ; `generate_password_hash` ಬಳಸಿ ಸುರಕ್ಷಿತವಾಗಿ ಎನ್‌ಕ್ರಿಪ್ಟ್ (Hash) ಮಾಡಲಾಗುತ್ತದೆ.
- ಮೊದಲ Admin ಖಾತೆಯನ್ನು `flask create-admin` ಕಮಾಂಡ್ ಮೂಲಕ ಸುರಕ್ಷಿತವಾಗಿ ರಚಿಸಬಹುದು.
- Mechanic ಖಾತೆಗಳನ್ನು Admin ಮಾತ್ರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್‌ನಿಂದ (`/admin/mechanics`) ರಚಿಸಬಹುದು.
- ಪ್ರತಿಯೊಂದು ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ (`/admin/dashboard`, `/customer/dashboard`, `/mechanic/dashboard`) ಬ್ಯಾಕೆಂಡ್‌ನಲ್ಲಿ `@login_required` ಮತ್ತು `@role_required(...)` ಮೂಲಕ ರಕ್ಷಿಸಲ್ಪಟ್ಟಿದೆ.

---

## Technology Stack
- **Backend**: Python 3.12, Flask 3.1, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Werkzeug, ReportLab, PyMySQL
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5.3, Chart.js 4.4, Font Awesome 6.5, Google Fonts (Poppins & Inter)
- **Database**: SQLite (default in `instance/vehicle_service.db`) with MySQL migration support via `DATABASE_URL`

---

## Project Structure & Beginner-Friendly File Explanations

```text
vehicle/
├── app.py                  # Flask app factory, CLI commands (`create-admin`), DB init & error handlers
├── config.py               # Configuration & environment variables (SECRET_KEY, DATABASE_URL, uploads)
├── extensions.py           # Shared Flask extensions: SQLAlchemy (`db`), `LoginManager`, `CSRFProtect`
├── forms.py                # Flask-WTF forms (`LoginForm`, `RegisterForm`, `VehicleForm`, `BookingForm`, etc.)
├── seed.py                 # Realistic initial development data for quick local testing
├── requirements.txt        # Python package dependencies
├── .env.example            # Environment variable template
├── models/
│   ├── user.py             # `User` and `MechanicProfile` SQLAlchemy models + password hashing methods
│   ├── service.py          # `Vehicle`, `Service`, and `ServiceReminder` models
│   ├── booking.py          # `Booking`, `MechanicAssignment`, and `ServiceUpdate` models
│   ├── inventory.py        # `SparePart` and `PartUsage` models
│   └── billing.py          # `Invoice`, `Payment`, `Review`, and `Notification` models
├── routes/
│   ├── main.py             # Public pages (`/`, `/about`, `/services`, `/contact`)
│   ├── auth.py             # Auth routes (`/login`, `/register`, `/logout`, `/forgot-password`, plus `/auth/*` aliases)
│   ├── admin.py            # Admin portal (`/admin/dashboard`, mechanic creation, bookings, customers)
│   ├── customer.py         # Customer portal (`/customer/dashboard`, vehicles, bookings, invoices)
│   └── mechanic.py         # Mechanic portal (`/mechanic/dashboard`, assigned jobs, progress updates)
├── utils/
│   └── security.py         # `@role_required(...)` backend RBAC decorator & safe image upload helper
├── templates/
│   ├── base.html           # Public dark-navy Bootstrap 5 base layout
│   ├── dashboard_base.html # Authenticated portal layout with collapsible sidebar
│   ├── auth/
│   │   ├── login.html           # Dark automotive login page with vehicle backdrop, show/hide password, remember me
│   │   ├── register.html        # Customer-only registration page with inline validation & password toggles
│   │   └── forgot_password.html # Password recovery assistance page
│   ├── admin/dashboard.html     # Admin overview (Welcome banner, Total Customers, Mechanics, Bookings, Charts)
│   ├── customer/dashboard.html  # Customer overview (Welcome banner, My Vehicles, My Bookings, Book Service CTA)
│   └── mechanic/dashboard.html  # Mechanic overview (Welcome banner, Assigned Jobs, Pending Tasks, Completed Jobs)
├── static/
│   ├── css/style.css       # Dark navy (`#0B1120`) + orange (`#FF6B35`) automotive styling & `.auth-section` backdrop
│   ├── js/app.js           # Mobile sidebar toggle, form loading state, password visibility toggle
│   └── images/             # `hero-car.png` and `workshop.png`
├── instance/               # SQLite database directory (`vehicle_service.db`)
└── tests/
    └── test_system.py      # Automated pytest suite covering Phase 2 auth/RBAC + end-to-end workflows
```

---

## How the Important Python Code Works (Simple English)

1. **User Model & Password Hashing (`models/user.py`)**
   - `User` inherits from `UserMixin` (required by Flask-Login) and `db.Model` (SQLAlchemy table `users`).
   - Columns: `id`, `full_name`, `email` (unique & indexed), `phone`, `address`, `password_hash`, `role` (`admin`, `customer`, or `mechanic`), `is_active`, and `created_at`.
   - `set_password(password)` calls Werkzeug's `generate_password_hash()` so raw passwords are never stored in SQLite.
   - `check_password(password)` safely compares a login attempt against the stored hash.

2. **Backend Role Enforcement (`utils/security.py`)**
   - `@login_required` verifies the user has signed in (otherwise redirects to `/login`).
   - `@role_required("admin")`, `@role_required("customer")`, or `@role_required("mechanic")` checks `current_user.role` on the server. If a Customer manually visits `/admin/dashboard` or `/mechanic/dashboard`, Flask immediately returns HTTP `403 Access Denied`.

3. **Authentication & Customer-Only Registration (`routes/auth.py`, `forms.py`)**
   - `RegisterForm` validates required fields, valid email syntax, minimum 7 digits in phone number, minimum 6-character password, and matching `confirm_password`.
   - `register()` checks if the email already exists in SQLite and hardcodes `role="customer"`, ignoring any role manipulation attempts.
   - `login()` verifies email, password hash, and `is_active`, supports `Remember Me` via `login_user(user, remember=...)`, and redirects each user to their role dashboard.

4. **Secure Admin Creation via Flask CLI (`app.py`)**
   - `@app.cli.command("create-admin")` registers the `flask create-admin` command, prompting safely for name, email, phone, and hidden password confirmation to create an `admin` account directly in SQLite.

---

## Installation Commands

1. **Create and activate a virtual environment (recommended)**:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `source venv/bin/activate`)*

2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure environment (optional)**:
   Copy `.env.example` to `.env` and customize `SECRET_KEY`, `DATABASE_URL`, or `GEMINI_API_KEY`.

---

## Exact Commands to Create Admin & Run Locally

1. **Create an initial Admin account (Flask CLI)**:
   ```powershell
   python -m flask --app app create-admin
   ```
   *(Or pass options directly: `python -m flask --app app create-admin --name "Shop Admin" --email "owner@apexauto.com" --phone "+1-555-0190"`)*

2. **Run the Flask application**:
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser (Login: `http://127.0.0.1:5000/login`, Register: `http://127.0.0.1:5000/register`).
   On first launch, `instance/vehicle_service.db` is initialized and seeded automatically if empty.

---

## Demo Credentials (Development)
- **Admin**: `admin@apexauto.com` / `Admin@123`
- **Mechanic 1**: `alex.mechanic@apexauto.com` / `Mechanic@123`
- **Mechanic 2**: `priya.mechanic@apexauto.com` / `Mechanic@123`
- **Customer 1**: `john.customer@apexauto.com` / `Customer@123`
- **Customer 2**: `sarah.customer@apexauto.com` / `Customer@123`

---

## MySQL Migration
Set `DATABASE_URL` in `.env`:
```env
DATABASE_URL=mysql+pymysql://username:password@localhost:3306/vehicle_service_db
```
Ensure the target database exists in MySQL, then start `python app.py` to create all tables.

---

## AI Vehicle Damage Analysis
- Set `GEMINI_API_KEY` in `.env` to enable preliminary visual damage analysis using Google Gemini Vision (`gemini-2.5-flash` by default).
- If `GEMINI_API_KEY` is not set, no fake AI results are generated; uploaded photos are saved for manual mechanic inspection.

---

## Running Tests
```powershell
python -m pytest -v
```
