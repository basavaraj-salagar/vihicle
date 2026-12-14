# 🚗 ApexAuto – Vehicle Service Management System

### Smart, Modern & Digital Vehicle Service Management Platform

ApexAuto is a web-based Vehicle Service Management System designed to simplify vehicle servicing, online service booking, customer management, service tracking, billing, and workshop operations.

The platform provides a centralized digital solution where customers can book vehicle services and monitor service progress, while administrators and mechanics can manage bookings, update service activities, and maintain workshop operations.

---

## 📌 Table of Contents

1. About the Project
2. Project Objectives
3. Key Features
4. User Roles
5. Complete Workflow
6. Technology Stack
7. Project Architecture
8. Database Design
9. Project Folder Structure
10. Installation and Setup
11. Running the Application
12. Application Modules
13. Security Features
14. Testing
15. Future Enhancements
16. Advantages
17. Limitations
18. Author
19. License

---

## 1. About the Project

ApexAuto is a Python Flask-based web application developed to digitize and automate traditional vehicle service center operations.

In traditional vehicle service centers, customers often face difficulties in booking appointments, receiving service updates, tracking repair progress, and accessing service records.

ApexAuto addresses these challenges by providing an easy-to-use web application that connects customers, administrators, and mechanics through a centralized platform.

Customers can register, add their vehicles, book services, view booking details, and track service progress.

Administrators can manage customers, vehicles, bookings, services, mechanics, inventory, and billing.

Mechanics can access assigned service tasks and update repair progress.

The system aims to improve transparency, efficiency, accessibility, and customer satisfaction.

---

## 2. Project Objectives

- Develop a digital vehicle service booking platform.
- Reduce manual work in vehicle service centers.
- Provide easy online appointment booking.
- Allow customers to track vehicle service progress.
- Maintain centralized customer and vehicle records.
- Simplify workshop and mechanic management.
- Maintain service activity history.
- Manage service billing and payment records.
- Improve communication between customers and service staff.
- Provide a responsive and user-friendly interface.

---

## 3. Key Features

### 👤 Customer Management

- Customer registration and login.
- Secure authentication.
- Customer profile management.
- Personal information management.
- View booking history.
- Manage registered vehicles.

### 🚘 Vehicle Management

- Add new vehicles.
- Store vehicle information.
- Manage multiple vehicles.
- View registered vehicle details.
- Associate vehicles with customer bookings.

### 📅 Online Service Booking

- Book vehicle servicing online.
- Select available services.
- Choose preferred booking date and time.
- View booking details.
- Track booking status.
- Reschedule appointments.
- Cancel bookings.

### 🔧 Service Management

- Manage vehicle service categories.
- View available services.
- Maintain service information.
- Manage service requests.
- Assign service tasks where supported.

### 📊 Vehicle Service Workflow Tracking

Customers can monitor their vehicle service progress through a booking tracking system.

Expected workflow stages:

1. Booking Requested
2. Booking Confirmed
3. Vehicle Received
4. Inspection
5. Service In Progress
6. Quality Check
7. Ready for Delivery
8. Delivered

The tracking system is designed to provide service status visibility and activity history.

### 📋 Service Activity Log

- Maintain booking activity history.
- Record service status changes.
- Display previous and current statuses.
- Maintain activity dates and timestamps.
- Improve transparency between customers and service staff.

### 🛠️ Mechanic Management

- Manage mechanic information.
- View assigned service tasks.
- Access relevant vehicle information.
- Update service progress according to permissions.

### 💰 Billing Management

- Manage service billing records.
- View service charges.
- Maintain customer billing information.
- Generate or display bills where implemented.
- Maintain payment information where supported.

### 📦 Inventory Management

- Maintain spare parts information.
- Manage inventory records.
- Track available stock.
- Support workshop inventory management.

### 🖼️ Gallery Management

- Display vehicle service and workshop images.
- Manage gallery content where authorized.
- Present workshop information to customers.

### 📱 Responsive User Interface

- Modern dashboard design.
- Easy navigation.
- Responsive layout.
- Customer-friendly interface.
- Admin management interface.
- Mechanic interface.

---

## 4. User Roles

### 1. Customer

Customers can:

- Register and log in.
- Manage their profile.
- Register vehicles.
- Book vehicle services.
- View booking history.
- Track service progress.
- Reschedule appointments.
- Cancel bookings.
- View service information and billing records.

### 2. Administrator

Administrators can:

- Access the admin dashboard.
- Manage customers.
- Manage vehicles and bookings.
- Confirm service requests.
- Update service workflow.
- Manage mechanics.
- Manage service categories.
- Manage inventory.
- Manage billing records.
- Monitor workshop activities.

### 3. Mechanic

Mechanics can:

- Access their authorized dashboard.
- View assigned service tasks.
- View vehicle and service information.
- Update service progress.
- Maintain relevant service activities.

---

## 5. Complete Application Workflow

### Customer Workflow

1. Customer visits the ApexAuto website.
2. Customer creates an account or logs in.
3. Customer adds vehicle information.
4. Customer selects a required service.
5. Customer chooses a preferred appointment date and time.
6. Customer submits a service booking.
7. Customer views booking details.
8. Customer tracks service progress.
9. Customer views completed service information.

### Administrator Workflow

1. Administrator logs into the dashboard.
2. Administrator views customer bookings.
3. Administrator reviews booking information.
4. Administrator confirms the booking.
5. Administrator manages vehicle receiving and inspection.
6. Administrator monitors service progress.
7. Administrator manages quality checks.
8. Administrator updates delivery status.
9. Administrator maintains booking and activity records.

### Mechanic Workflow

1. Mechanic logs into the system.
2. Mechanic views assigned tasks.
3. Mechanic checks vehicle information.
4. Mechanic performs the assigned service.
5. Mechanic updates the relevant service progress.
6. Administrator monitors completion.

---

## 6. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML5 | Website structure |
| CSS3 | Website styling |
| JavaScript | Frontend interactions |
| Bootstrap (if used) | Responsive interface |
| Jinja2 | Dynamic HTML templates |
| SQLAlchemy (if used) | Database ORM |
| Git | Version control |
| GitHub | Source code hosting |

---

## 7. Project Architecture

ApexAuto follows a modular web application architecture.

### Frontend Layer
- HTML templates
- CSS stylesheets
- JavaScript functionality
- Responsive dashboards

### Backend Layer
- Flask application
- Authentication routes
- Customer routes
- Admin routes
- Mechanic routes
- Business logic
- Form validation

### Database Layer
- SQLite database
- User records
- Vehicle records
- Booking records
- Service records
- Billing records
- Inventory records
- Activity history

### Basic Architecture Diagram

```text
              CUSTOMER
                  |
                  v
          FRONTEND WEBSITE
          HTML / CSS / JS
                  |
                  v
             FLASK APP
                  |
          -----------------
          |       |       |
          v       v       v
       AUTH    CUSTOMER   ADMIN
       ROUTES   ROUTES   ROUTES
          |       |       |
          -----------------
                  |
                  v
           BUSINESS LOGIC
                  |
                  v
             SQLITE DB
                  |
          ----------------
          |      |       |
        USERS  VEHICLES BOOKINGS
                  |
                  v
          SERVICE MANAGEMENT
```

---

## 8. Database Design

The application uses SQLite for structured data storage.

Main database entities include:

| Table / Entity | Purpose |
|---|---|
| User | Customer, admin and mechanic information |
| Vehicle | Registered vehicle details |
| Booking | Customer service appointments |
| Service | Available service information |
| Billing | Service billing information |
| Inventory | Spare parts and stock details |
| Gallery | Workshop gallery information |
| Service Activity Log | Service progress history |

### Database Relationships

- One customer can register multiple vehicles.
- One customer can create multiple bookings.
- One vehicle can have multiple service bookings.
- Each booking is associated with a selected service.
- Booking activity records are associated with their respective bookings.
- Billing records are associated with service bookings where implemented.

The exact database schema depends on the models implemented in the application.

---

## 9. Project Folder Structure

```text
vehicle/
│
├── app.py
├── config.py
├── extensions.py
├── forms.py
├── seed.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── models/
│   ├── __init__.py
│   ├── user.py
│   ├── booking.py
│   ├── service.py
│   ├── billing.py
│   ├── inventory.py
│   └── gallery.py
│
├── routes/
│   ├── __init__.py
│   ├── auth.py
│   ├── main.py
│   ├── admin.py
│   ├── customer.py
│   └── mechanic.py
│
├── templates/
│   ├── admin/
│   ├── customer/
│   ├── mechanic/
│   └── ...
│
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── app.js
│   └── images/
│
└── instance/
    └── database files
```

*Note: This is a representative structure based on the project files. Additional files and folders may exist.*

---

## 10. Installation and Setup

Follow these steps to run ApexAuto locally.

### Prerequisites

Install the following:

- Python 3.10 or later (compatible with project dependencies)
- Git
- Visual Studio Code or Google Antigravity
- Web browser

### Step 1: Clone the Repository

```bash
git clone https://github.com/basavaraj-salagar/vihicle.git
```

### Step 2: Navigate to Project

```bash
cd vihicle
```

### Step 3: Create a Virtual Environment

Windows:

```bash
python -m venv venv
```

### Step 4: Activate Virtual Environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Configure Environment Variables

Create a `.env` file using `.env.example` as a reference.

Add the required application configuration and a secure secret key.

Do not upload your real `.env` file to GitHub.

### Step 7: Initialize Database

Follow the database initialization process defined in the application.

If the project provides a database seed script, run:

```bash
python seed.py
```

### Step 8: Run the Application

```bash
python app.py
```

### Step 9: Open in Browser

```text
http://127.0.0.1:5000/
```

The application should now be accessible locally.

---

## 11. Application Modules

| Module | Description |
|---|---|
| Authentication | User registration and login |
| Customer | Customer profile and dashboard |
| Vehicle | Vehicle registration and management |
| Booking | Online service appointments |
| Service | Service category management |
| Tracking | Booking and service progress |
| Activity Log | Booking activity history |
| Admin | Workshop administration |
| Mechanic | Mechanic task management |
| Billing | Service billing |
| Inventory | Spare parts management |
| Gallery | Workshop images |

---

## 12. Security Features

The application should use appropriate security practices, including:

- Password hashing.
- Login authentication.
- Role-based access control.
- Form validation.
- Session management.
- Protected administrative routes.
- Secure environment configuration.
- Input validation.
- Protection of customer information.

---

## 13. Testing

Important test cases include:

| Test Case | Expected Result |
|---|---|
| Customer registration | Account created successfully |
| Customer login | Authorized dashboard displayed |
| Vehicle registration | Vehicle information saved |
| Service booking | Booking record created |
| Booking confirmation | Booking status updated |
| Workflow tracking | Correct progress displayed |
| Activity history | Booking updates recorded |
| Rescheduling | Appointment details updated |
| Cancellation | Booking cancellation recorded |
| Admin login | Admin dashboard accessible |
| Mechanic login | Authorized mechanic dashboard displayed |
| Database persistence | Data remains after application restart |

---

## 14. Future Enhancements

The following features can be considered for future development:

- AI-based vehicle damage detection.
- AI-assisted vehicle condition assessment.
- Predictive vehicle maintenance.
- Automated service reminders.
- WhatsApp and email notifications.
- Online payment gateway integration.
- Live service progress notifications.
- Customer feedback and ratings.
- Advanced analytics dashboard.
- Mobile application.
- Service cost estimation.
- Vehicle service history reports.

---

## 15. Advantages

- Reduces manual paperwork.
- Makes service booking easier.
- Improves customer experience.
- Provides centralized information.
- Helps administrators manage workshop activities.
- Improves service tracking transparency.
- Maintains digital service records.
- Supports better workshop organization.
- Provides a user-friendly digital platform.

---

## 16. Limitations

- Requires a working computer and browser.
- Internet connectivity may be required for remote hosting.
- SQLite is suitable for small and medium application workloads but may need a different database for larger-scale concurrent operations.
- AI features require suitable models or external services if integrated.
- Notifications and online payments require additional integrations.

---

## 17. Author

**Project Name:** ApexAuto – Vehicle Service Management System

**Developer:** Basavaraj Salagar

**Project Type:** Web Development – Full Stack

**Backend:** Python Flask

**Database:** SQLite

**Frontend:** HTML, CSS, JavaScript

**GitHub Repository:**

https://github.com/basavaraj-salagar/vihicle

---

## 18. License

This project is developed for educational and project-development purposes.

Add an appropriate open-source license before permitting others to reuse or redistribute the source code.

---

## ⭐ Support

If you find this project useful, consider giving the repository a ⭐ Star on GitHub.

**ApexAuto – Making Vehicle Service Management Smarter, Simpler and More Efficient.** 🚗
