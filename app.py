from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'placement_portal_secret_key_2024'
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

def get_db():
    conn = sqlite3.connect('placement.db')
    conn.row_factory = sqlite3.Row
    return conn

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            email TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS company (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            hr_contact TEXT NOT NULL,
            website TEXT,
            description TEXT,
            approval_status TEXT DEFAULT 'Pending',
            is_blacklisted INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            roll_number TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL,
            cgpa REAL DEFAULT 0.0,
            phone TEXT,
            skills TEXT,
            resume_filename TEXT,
            is_blacklisted INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS placement_drive (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            job_title TEXT NOT NULL,
            job_description TEXT NOT NULL,
            eligibility_criteria TEXT NOT NULL,
            package TEXT,
            location TEXT,
            application_deadline TEXT NOT NULL,
            drive_status TEXT DEFAULT 'Pending',
            created_at TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES company(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS application (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            drive_id INTEGER NOT NULL,
            application_date TEXT NOT NULL,
            status TEXT DEFAULT 'Applied',
            remarks TEXT,
            FOREIGN KEY (student_id) REFERENCES student(id),
            FOREIGN KEY (drive_id) REFERENCES placement_drive(id),
            UNIQUE(student_id, drive_id)
        )
    ''')

    cursor.execute("SELECT COUNT(*) FROM admin")
    count = cursor.fetchone()[0]
    if count == 0:
        cursor.execute(
            "INSERT INTO admin (username, password, email) VALUES (?, ?, ?)",
            ('admin', 'admin123', 'admin@placement.com')
        )

    conn.commit()
    conn.close()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db()
        admin = conn.execute(
            "SELECT * FROM admin WHERE username = ? AND password = ?",
            (username, password)
        ).fetchone()
        conn.close()
        if admin:
            session['admin_id'] = admin['id']
            session['role'] = 'admin'
            flash('Welcome, Admin!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials.', 'danger')
    return render_template('admin/login.html')


@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    total_students = conn.execute("SELECT COUNT(*) FROM student").fetchone()[0]
    total_companies = conn.execute("SELECT COUNT(*) FROM company WHERE approval_status = 'Approved'").fetchone()[0]
    total_drives = conn.execute("SELECT COUNT(*) FROM placement_drive").fetchone()[0]
    total_applications = conn.execute("SELECT COUNT(*) FROM application").fetchone()[0]
    pending_companies = conn.execute("SELECT COUNT(*) FROM company WHERE approval_status = 'Pending'").fetchone()[0]
    pending_drives = conn.execute("SELECT COUNT(*) FROM placement_drive WHERE drive_status = 'Pending'").fetchone()[0]
    conn.close()
    return render_template('admin/dashboard.html',
                           total_students=total_students,
                           total_companies=total_companies,
                           total_drives=total_drives,
                           total_applications=total_applications,
                           pending_companies=pending_companies,
                           pending_drives=pending_drives)


@app.route('/admin/companies')
def admin_companies():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    search = request.args.get('search', '')
    conn = get_db()
    if search:
        companies = conn.execute(
            "SELECT * FROM company WHERE company_name LIKE ? OR id LIKE ?",
            ('%' + search + '%', '%' + search + '%')
        ).fetchall()
    else:
        companies = conn.execute("SELECT * FROM company").fetchall()
    conn.close()
    return render_template('admin/companies.html', companies=companies, search=search)


@app.route('/admin/company/approve/<int:company_id>')
def approve_company(company_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    conn.execute("UPDATE company SET approval_status = 'Approved' WHERE id = ?", (company_id,))
    conn.commit()
    conn.close()
    flash('Company approved successfully.', 'success')
    return redirect(url_for('admin_companies'))


@app.route('/admin/company/reject/<int:company_id>')
def reject_company(company_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    conn.execute("UPDATE company SET approval_status = 'Rejected' WHERE id = ?", (company_id,))
    conn.commit()
    conn.close()
    flash('Company rejected.', 'warning')
    return redirect(url_for('admin_companies'))


@app.route('/admin/company/blacklist/<int:company_id>')
def blacklist_company(company_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    company = conn.execute("SELECT is_blacklisted FROM company WHERE id = ?", (company_id,)).fetchone()
    new_status = 0 if company['is_blacklisted'] == 1 else 1
    conn.execute("UPDATE company SET is_blacklisted = ? WHERE id = ?", (new_status, company_id))
    conn.commit()
    conn.close()
    if new_status == 1:
        flash('Company blacklisted.', 'danger')
    else:
        flash('Company removed from blacklist.', 'success')
    return redirect(url_for('admin_companies'))


@app.route('/admin/company/delete/<int:company_id>')
def delete_company(company_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    conn.execute("DELETE FROM application WHERE drive_id IN (SELECT id FROM placement_drive WHERE company_id = ?)", (company_id,))
    conn.execute("DELETE FROM placement_drive WHERE company_id = ?", (company_id,))
    conn.execute("DELETE FROM company WHERE id = ?", (company_id,))
    conn.commit()
    conn.close()
    flash('Company deleted successfully.', 'success')
    return redirect(url_for('admin_companies'))


@app.route('/admin/students')
def admin_students():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    search = request.args.get('search', '')
    conn = get_db()
    if search:
        students = conn.execute(
            "SELECT * FROM student WHERE name LIKE ? OR id LIKE ? OR phone LIKE ?",
            ('%' + search + '%', '%' + search + '%', '%' + search + '%')
        ).fetchall()
    else:
        students = conn.execute("SELECT * FROM student").fetchall()
    conn.close()
    return render_template('admin/students.html', students=students, search=search)


@app.route('/admin/student/blacklist/<int:student_id>')
def blacklist_student(student_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    student = conn.execute("SELECT is_blacklisted FROM student WHERE id = ?", (student_id,)).fetchone()
    new_status = 0 if student['is_blacklisted'] == 1 else 1
    conn.execute("UPDATE student SET is_blacklisted = ? WHERE id = ?", (new_status, student_id))
    conn.commit()
    conn.close()
    if new_status == 1:
        flash('Student blacklisted.', 'danger')
    else:
        flash('Student removed from blacklist.', 'success')
    return redirect(url_for('admin_students'))


@app.route('/admin/student/delete/<int:student_id>')
def delete_student(student_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    conn.execute("DELETE FROM application WHERE student_id = ?", (student_id,))
    conn.execute("DELETE FROM student WHERE id = ?", (student_id,))
    conn.commit()
    conn.close()
    flash('Student deleted successfully.', 'success')
    return redirect(url_for('admin_students'))


@app.route('/admin/drives')
def admin_drives():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    drives = conn.execute(
        "SELECT pd.*, c.company_name FROM placement_drive pd JOIN company c ON pd.company_id = c.id"
    ).fetchall()
    conn.close()
    return render_template('admin/drives.html', drives=drives)


@app.route('/admin/drive/approve/<int:drive_id>')
def approve_drive(drive_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    conn.execute("UPDATE placement_drive SET drive_status = 'Approved' WHERE id = ?", (drive_id,))
    conn.commit()
    conn.close()
    flash('Placement drive approved.', 'success')
    return redirect(url_for('admin_drives'))


@app.route('/admin/drive/reject/<int:drive_id>')
def reject_drive(drive_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    conn.execute("UPDATE placement_drive SET drive_status = 'Rejected' WHERE id = ?", (drive_id,))
    conn.commit()
    conn.close()
    flash('Placement drive rejected.', 'warning')
    return redirect(url_for('admin_drives'))


@app.route('/admin/applications')
def admin_applications():
    if session.get('role') != 'admin':
        return redirect(url_for('admin_login'))
    conn = get_db()
    applications = conn.execute(
        '''SELECT a.*, s.name as student_name, s.roll_number, s.department,
           pd.job_title, c.company_name
           FROM application a
           JOIN student s ON a.student_id = s.id
           JOIN placement_drive pd ON a.drive_id = pd.id
           JOIN company c ON pd.company_id = c.id
           ORDER BY a.application_date DESC'''
    ).fetchall()
    conn.close()
    return render_template('admin/applications.html', applications=applications)


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))


@app.route('/company/register', methods=['GET', 'POST'])
def company_register():
    if request.method == 'POST':
        company_name = request.form['company_name']
        email = request.form['email']
        password = request.form['password']
        hr_contact = request.form['hr_contact']
        website = request.form['website']
        description = request.form['description']
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        conn = get_db()
        existing = conn.execute("SELECT id FROM company WHERE email = ?", (email,)).fetchone()
        if existing:
            conn.close()
            flash('Email already registered.', 'danger')
            return render_template('company/register.html')

        conn.execute(
            '''INSERT INTO company (company_name, email, password, hr_contact, website, description, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (company_name, email, password, hr_contact, website, description, created_at)
        )
        conn.commit()
        conn.close()
        flash('Registration successful! Please wait for admin approval.', 'success')
        return redirect(url_for('company_login'))
    return render_template('company/register.html')


@app.route('/company/login', methods=['GET', 'POST'])
def company_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db()
        company = conn.execute(
            "SELECT * FROM company WHERE email = ? AND password = ?",
            (email, password)
        ).fetchone()
        conn.close()
        if not company:
            flash('Invalid credentials.', 'danger')
        elif company['is_blacklisted'] == 1:
            flash('Your account has been blacklisted. Contact admin.', 'danger')
        elif company['approval_status'] != 'Approved':
            flash('Your account is not yet approved by admin.', 'warning')
        else:
            session['company_id'] = company['id']
            session['role'] = 'company'
            session['company_name'] = company['company_name']
            flash('Welcome, ' + company['company_name'] + '!', 'success')
            return redirect(url_for('company_dashboard'))
    return render_template('company/login.html')


@app.route('/company/dashboard')
def company_dashboard():
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    company_id = session['company_id']
    conn = get_db()
    company = conn.execute("SELECT * FROM company WHERE id = ?", (company_id,)).fetchone()
    drives = conn.execute(
        "SELECT * FROM placement_drive WHERE company_id = ?", (company_id,)
    ).fetchall()
    drive_list = []
    for drive in drives:
        applicant_count = conn.execute(
            "SELECT COUNT(*) FROM application WHERE drive_id = ?", (drive['id'],)
        ).fetchone()[0]
        drive_list.append({'drive': drive, 'applicant_count': applicant_count})
    conn.close()
    return render_template('company/dashboard.html', company=company, drive_list=drive_list)


@app.route('/company/drive/create', methods=['GET', 'POST'])
def create_drive():
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    if request.method == 'POST':
        company_id = session['company_id']
        job_title = request.form['job_title']
        job_description = request.form['job_description']
        eligibility_criteria = request.form['eligibility_criteria']
        package = request.form['package']
        location = request.form['location']
        application_deadline = request.form['application_deadline']
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        conn = get_db()
        conn.execute(
            '''INSERT INTO placement_drive (company_id, job_title, job_description, eligibility_criteria,
               package, location, application_deadline, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (company_id, job_title, job_description, eligibility_criteria,
             package, location, application_deadline, created_at)
        )
        conn.commit()
        conn.close()
        flash('Placement drive created! Waiting for admin approval.', 'success')
        return redirect(url_for('company_dashboard'))
    return render_template('company/create_drive.html')


@app.route('/company/drive/edit/<int:drive_id>', methods=['GET', 'POST'])
def edit_drive(drive_id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    conn = get_db()
    drive = conn.execute(
        "SELECT * FROM placement_drive WHERE id = ? AND company_id = ?",
        (drive_id, session['company_id'])
    ).fetchone()
    if not drive:
        conn.close()
        flash('Drive not found.', 'danger')
        return redirect(url_for('company_dashboard'))
    if request.method == 'POST':
        job_title = request.form['job_title']
        job_description = request.form['job_description']
        eligibility_criteria = request.form['eligibility_criteria']
        package = request.form['package']
        location = request.form['location']
        application_deadline = request.form['application_deadline']
        conn.execute(
            '''UPDATE placement_drive SET job_title=?, job_description=?, eligibility_criteria=?,
               package=?, location=?, application_deadline=? WHERE id=?''',
            (job_title, job_description, eligibility_criteria, package, location, application_deadline, drive_id)
        )
        conn.commit()
        conn.close()
        flash('Drive updated successfully.', 'success')
        return redirect(url_for('company_dashboard'))
    conn.close()
    return render_template('company/edit_drive.html', drive=drive)


@app.route('/company/drive/delete/<int:drive_id>')
def delete_drive(drive_id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    conn = get_db()
    conn.execute(
        "DELETE FROM placement_drive WHERE id = ? AND company_id = ?",
        (drive_id, session['company_id'])
    )
    conn.commit()
    conn.close()
    flash('Drive deleted.', 'success')
    return redirect(url_for('company_dashboard'))


@app.route('/company/drive/close/<int:drive_id>')
def close_drive(drive_id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    conn = get_db()
    conn.execute(
        "UPDATE placement_drive SET drive_status = 'Closed' WHERE id = ? AND company_id = ?",
        (drive_id, session['company_id'])
    )
    conn.commit()
    conn.close()
    flash('Drive closed.', 'info')
    return redirect(url_for('company_dashboard'))


@app.route('/company/drive/<int:drive_id>/applications')
def drive_applications(drive_id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    conn = get_db()
    drive = conn.execute(
        "SELECT * FROM placement_drive WHERE id = ? AND company_id = ?",
        (drive_id, session['company_id'])
    ).fetchone()
    if not drive:
        conn.close()
        flash('Drive not found.', 'danger')
        return redirect(url_for('company_dashboard'))
    applications = conn.execute(
        '''SELECT a.*, s.name, s.roll_number, s.department, s.cgpa, s.phone, s.skills, s.resume_filename
           FROM application a
           JOIN student s ON a.student_id = s.id
           WHERE a.drive_id = ?''',
        (drive_id,)
    ).fetchall()
    conn.close()
    return render_template('company/applications.html', drive=drive, applications=applications)


@app.route('/company/application/update/<int:app_id>', methods=['POST'])
def update_application_status(app_id):
    if session.get('role') != 'company':
        return redirect(url_for('company_login'))
    new_status = request.form['status']
    remarks = request.form.get('remarks', '')
    conn = get_db()
    app_record = conn.execute(
        '''SELECT a.drive_id FROM application a
           JOIN placement_drive pd ON a.drive_id = pd.id
           WHERE a.id = ? AND pd.company_id = ?''',
        (app_id, session['company_id'])
    ).fetchone()
    if app_record:
        conn.execute(
            "UPDATE application SET status = ?, remarks = ? WHERE id = ?",
            (new_status, remarks, app_id)
        )
        conn.commit()
        flash('Application status updated.', 'success')
        drive_id = app_record['drive_id']
        conn.close()
        return redirect(url_for('drive_applications', drive_id=drive_id))
    conn.close()
    flash('Update failed.', 'danger')
    return redirect(url_for('company_dashboard'))


@app.route('/company/logout')
def company_logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))


@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        roll_number = request.form['roll_number']
        department = request.form['department']
        cgpa = request.form['cgpa']
        phone = request.form['phone']
        skills = request.form['skills']
        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        conn = get_db()
        existing_email = conn.execute("SELECT id FROM student WHERE email = ?", (email,)).fetchone()
        existing_roll = conn.execute("SELECT id FROM student WHERE roll_number = ?", (roll_number,)).fetchone()

        if existing_email:
            conn.close()
            flash('Email already registered.', 'danger')
            return render_template('student/register.html')
        if existing_roll:
            conn.close()
            flash('Roll number already registered.', 'danger')
            return render_template('student/register.html')

        conn.execute(
            '''INSERT INTO student (name, email, password, roll_number, department, cgpa, phone, skills, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (name, email, password, roll_number, department, float(cgpa), phone, skills, created_at)
        )
        conn.commit()
        conn.close()
        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('student_login'))
    return render_template('student/register.html')


@app.route('/student/login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        conn = get_db()
        student = conn.execute(
            "SELECT * FROM student WHERE email = ? AND password = ?",
            (email, password)
        ).fetchone()
        conn.close()
        if not student:
            flash('Invalid credentials.', 'danger')
        elif student['is_blacklisted'] == 1:
            flash('Your account has been blacklisted. Contact admin.', 'danger')
        else:
            session['student_id'] = student['id']
            session['role'] = 'student'
            session['student_name'] = student['name']
            flash('Welcome, ' + student['name'] + '!', 'success')
            return redirect(url_for('student_dashboard'))
    return render_template('student/login.html')


@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student_id = session['student_id']
    conn = get_db()
    student = conn.execute("SELECT * FROM student WHERE id = ?", (student_id,)).fetchone()
    approved_drives = conn.execute(
        '''SELECT pd.*, c.company_name FROM placement_drive pd
           JOIN company c ON pd.company_id = c.id
           WHERE pd.drive_status = 'Approved'
           AND pd.id NOT IN (SELECT drive_id FROM application WHERE student_id = ?)''',
        (student_id,)
    ).fetchall()
    my_applications = conn.execute(
        '''SELECT a.*, pd.job_title, c.company_name
           FROM application a
           JOIN placement_drive pd ON a.drive_id = pd.id
           JOIN company c ON pd.company_id = c.id
           WHERE a.student_id = ?
           ORDER BY a.application_date DESC''',
        (student_id,)
    ).fetchall()
    conn.close()
    return render_template('student/dashboard.html',
                           student=student,
                           approved_drives=approved_drives,
                           my_applications=my_applications)


@app.route('/student/apply/<int:drive_id>')
def apply_drive(drive_id):
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student_id = session['student_id']
    conn = get_db()
    existing = conn.execute(
        "SELECT id FROM application WHERE student_id = ? AND drive_id = ?",
        (student_id, drive_id)
    ).fetchone()
    if existing:
        conn.close()
        flash('You have already applied for this drive.', 'warning')
        return redirect(url_for('student_dashboard'))
    drive = conn.execute(
        "SELECT * FROM placement_drive WHERE id = ? AND drive_status = 'Approved'",
        (drive_id,)
    ).fetchone()
    if not drive:
        conn.close()
        flash('Drive not available.', 'danger')
        return redirect(url_for('student_dashboard'))
    application_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn.execute(
        "INSERT INTO application (student_id, drive_id, application_date) VALUES (?, ?, ?)",
        (student_id, drive_id, application_date)
    )
    conn.commit()
    conn.close()
    flash('Application submitted successfully!', 'success')
    return redirect(url_for('student_dashboard'))


@app.route('/student/profile', methods=['GET', 'POST'])
def student_profile():
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student_id = session['student_id']
    conn = get_db()
    student = conn.execute("SELECT * FROM student WHERE id = ?", (student_id,)).fetchone()
    if request.method == 'POST':
        name = request.form['name']
        department = request.form['department']
        cgpa = request.form['cgpa']
        phone = request.form['phone']
        skills = request.form['skills']
        resume_filename = student['resume_filename']

        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(str(student_id) + '_' + file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                resume_filename = filename

        conn.execute(
            '''UPDATE student SET name=?, department=?, cgpa=?, phone=?, skills=?, resume_filename=?
               WHERE id=?''',
            (name, department, float(cgpa), phone, skills, resume_filename, student_id)
        )
        conn.commit()
        session['student_name'] = name
        conn.close()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('student_profile'))
    conn.close()
    return render_template('student/profile.html', student=student)


@app.route('/student/history')
def student_history():
    if session.get('role') != 'student':
        return redirect(url_for('student_login'))
    student_id = session['student_id']
    conn = get_db()
    history = conn.execute(
        '''SELECT a.*, pd.job_title, pd.package, pd.location, c.company_name
           FROM application a
           JOIN placement_drive pd ON a.drive_id = pd.id
           JOIN company c ON pd.company_id = c.id
           WHERE a.student_id = ?
           ORDER BY a.application_date DESC''',
        (student_id,)
    ).fetchall()
    conn.close()
    return render_template('student/history.html', history=history)


@app.route('/student/logout')
def student_logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))


@app.route('/api/students')
def api_students():
    if session.get('role') != 'admin':
        return {'error': 'Unauthorized'}, 401
    conn = get_db()
    students = conn.execute("SELECT id, name, email, roll_number, department, cgpa FROM student").fetchall()
    conn.close()
    result = []
    for s in students:
        result.append({
            'id': s['id'],
            'name': s['name'],
            'email': s['email'],
            'roll_number': s['roll_number'],
            'department': s['department'],
            'cgpa': s['cgpa']
        })
    return {'students': result}


@app.route('/api/drives')
def api_drives():
    conn = get_db()
    drives = conn.execute(
        '''SELECT pd.id, pd.job_title, pd.package, pd.location, pd.application_deadline,
           pd.drive_status, c.company_name
           FROM placement_drive pd
           JOIN company c ON pd.company_id = c.id
           WHERE pd.drive_status = 'Approved' '''
    ).fetchall()
    conn.close()
    result = []
    for d in drives:
        result.append({
            'id': d['id'],
            'job_title': d['job_title'],
            'company_name': d['company_name'],
            'package': d['package'],
            'location': d['location'],
            'deadline': d['application_deadline'],
            'status': d['drive_status']
        })
    return {'drives': result}


@app.route('/api/applications')
def api_applications():
    if session.get('role') != 'admin':
        return {'error': 'Unauthorized'}, 401
    conn = get_db()
    applications = conn.execute(
        '''SELECT a.id, a.status, a.application_date, s.name as student_name,
           pd.job_title, c.company_name
           FROM application a
           JOIN student s ON a.student_id = s.id
           JOIN placement_drive pd ON a.drive_id = pd.id
           JOIN company c ON pd.company_id = c.id'''
    ).fetchall()
    conn.close()
    result = []
    for a in applications:
        result.append({
            'id': a['id'],
            'student_name': a['student_name'],
            'job_title': a['job_title'],
            'company_name': a['company_name'],
            'status': a['status'],
            'application_date': a['application_date']
        })
    return {'applications': result}


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
