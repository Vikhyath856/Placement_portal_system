PLACEMENT PORTAL APPLICATION
==============================
Student: Vikhyath | Roll No: 23f1001472

SETUP INSTRUCTIONS
------------------

1. Make sure Python 3.8+ is installed.

2. Install dependencies:
   pip install -r requirements.txt

3. Run the application:
   python app.py

4. Open your browser and go to:
   http://127.0.0.1:5000

LOGIN CREDENTIALS
-----------------
Admin:
  Username: admin
  Password: admin123

Company:
  Register at /company/register
  (Requires admin approval before login)

Student:
  Register at /student/register
  (Can login immediately after registration)

FOLDER STRUCTURE
----------------
placement_portal/
    app.py                        <- Main Flask application
    requirements.txt              <- Python dependencies
    placement.db                  <- Auto-created SQLite database
    static/
        css/
            style.css             <- Custom styles
        uploads/                  <- Student resume uploads
    templates/
        base.html                 <- Base layout
        index.html                <- Home page
        admin/
            login.html
            base_admin.html
            dashboard.html
            companies.html
            students.html
            drives.html
            applications.html
        company/
            register.html
            login.html
            base_company.html
            dashboard.html
            create_drive.html
            edit_drive.html
            applications.html
        student/
            register.html
            login.html
            base_student.html
            dashboard.html
            profile.html
            history.html

API ENDPOINTS (Admin only)
--------------------------
GET /api/students      -> List all students (JSON)
GET /api/drives        -> List all approved drives (JSON)
GET /api/applications  -> List all applications (JSON)

FEATURES IMPLEMENTED
--------------------
- Role-based login: Admin, Company, Student
- Admin pre-seeded in database (no registration)
- Company registration with admin approval flow
- Student self-registration
- Admin dashboard with stats
- Admin: approve/reject companies and drives
- Admin: blacklist/unblacklist students and companies
- Admin: delete students and companies
- Admin: search students by name/ID/phone
- Admin: search companies by name
- Company: create, edit, close, delete placement drives
- Company: view applicants per drive
- Company: shortlist/select/reject applicants with remarks
- Student: view approved drives and apply
- Student: duplicate application prevention
- Student: view application status
- Student: edit profile and upload resume
- Student: view full placement history
- Blacklisted users cannot login
- Only approved companies can create drives
- Only approved drives visible to students
- 3 JSON API endpoints

TECH STACK
----------
- Backend: Flask (Python)
- Frontend: Jinja2 + HTML + Bootstrap 5
- Database: SQLite
- No JavaScript used for core features
