from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from models import db, User, Admin, Department, Doctor, Patient, Appointment, Treatment
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, timedelta
import random

app = Flask(__name__)
app.config['SECRET_KEY'] = 'hospital-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['TEMPLATES_AUTO_RELOAD'] = True

db.init_app(app)

# Health tips for doctors
HEALTH_TIPS = [
    "💧 Remember: Drink 8 glasses of water daily!",
    "🥗 Tip: Add more leafy greens to your diet.",
    "🚶 Daily reminder: 30 minutes of walking keeps you healthy!",
    "😴 Pro tip: 7-8 hours of sleep is essential for recovery.",
    "🧘 Take a deep breath! Stress management is key to health.",
    "🍎 An apple a day keeps the doctor away - even for doctors!",
    "☀️ Get some sunshine! Vitamin D is important for immunity.",
    "🧠 Keep your mind sharp - read something new today!",
]

# Decorators for role-based access
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def doctor_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'doctor':
            flash('Doctor access required', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def patient_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'patient':
            flash('Patient access required', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# Home Page
@app.route('/')
def index():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif role == 'doctor':
            return redirect(url_for('doctor_dashboard'))
        elif role == 'patient':
            return redirect(url_for('patient_dashboard'))
    return redirect(url_for('login'))


# Login Route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        user = User.query.filter_by(username=username, role=role).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            
            # Get user's name based on role
            if user.role == 'admin':
                admin = Admin.query.filter_by(user_id=user.id).first()
                session['name'] = admin.name if admin else 'Admin'
            elif user.role == 'doctor':
                doctor = Doctor.query.filter_by(user_id=user.id).first()
                session['name'] = doctor.name if doctor else 'Doctor'
            elif user.role == 'patient':
                patient = Patient.query.filter_by(user_id=user.id).first()
                session['name'] = patient.name if patient else 'Patient'
            
            flash(f'🎉 Login successful. Welcome {session["name"]}!', 'success')
            
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            else:
                return redirect(url_for('patient_dashboard'))
        else:
            flash('❌ Invalid username, password or role', 'error')
    
    return render_template('login.html')


# Register Route (Only for Patients)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name')
        age = request.form.get('age')
        gender = request.form.get('gender')
        contact = request.form.get('contact')
        address = request.form.get('address')
        blood_group = request.form.get('blood_group')
        
        # Check if user exists
        if User.query.filter_by(username=username).first():
            flash('❌ Username already exists', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('❌ Email already registered', 'error')
            return redirect(url_for('register'))
        
        # Create user
        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password),
            role='patient'
        )
        db.session.add(user)
        db.session.flush()
        
        # Create patient profile
        patient = Patient(
            user_id=user.id,
            name=name,
            age=age,
            gender=gender,
            contact=contact,
            address=address,
            blood_group=blood_group
        )
        db.session.add(patient)
        db.session.commit()
        
        flash('✅ Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')


# Logout Route
@app.route('/logout')
def logout():
    session.clear()
    flash('👋 Logged out successfully', 'success')
    return redirect(url_for('login'))


# ==================== ADMIN ROUTES ====================

# Admin Dashboard
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    total_doctors = Doctor.query.filter_by(is_active=True).count()
    total_patients = Patient.query.filter_by(is_active=True).count()
    total_appointments = Appointment.query.count()
    
    # Upcoming appointments
    today = datetime.now().date()
    upcoming = Appointment.query.filter(
        Appointment.appointment_date >= today,
        Appointment.status == 'Booked'
    ).count()
    
    return render_template('admin/dashboard.html',
                         total_doctors=total_doctors,
                         total_patients=total_patients,
                         total_appointments=total_appointments,
                         upcoming_appointments=upcoming)


# Admin - Manage Doctors
@app.route('/admin/doctors')
@admin_required
def admin_doctors():
    search = request.args.get('search', '').strip()
    
    if search:
        doctors = Doctor.query.join(Department).filter(
            db.or_(
                Doctor.name.contains(search),
                Department.name.contains(search)
            )
        ).all()
    else:
        doctors = Doctor.query.all()
    
    return render_template('admin/doctors.html', doctors=doctors)


# Admin - Add Doctor
@app.route('/admin/doctor/add', methods=['GET', 'POST'])
@admin_required
def admin_add_doctor():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name')
        specialization_id = request.form.get('specialization')
        contact = request.form.get('contact')
        qualification = request.form.get('qualification')
        experience = request.form.get('experience')
        working_hours = request.form.get('working_hours')
        available_days = request.form.get('available_days')
        
        # Check if username or email exists
        if User.query.filter_by(username=username).first():
            flash('❌ Username already exists', 'error')
            return redirect(url_for('admin_add_doctor'))
        
        if User.query.filter_by(email=email).first():
            flash('❌ Email already exists', 'error')
            return redirect(url_for('admin_add_doctor'))
        
        # Create user account for doctor
        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password),
            role='doctor'
        )
        db.session.add(user)
        db.session.flush()
        
        # Create doctor profile
        doctor = Doctor(
            user_id=user.id,
            name=name,
            specialization_id=specialization_id,
            contact=contact,
            qualification=qualification,
            experience=experience,
            working_hours=working_hours,
            available_days=available_days
        )
        db.session.add(doctor)
        db.session.commit()
        
        flash(f'🎉 Woohoo! Dr. {name} just joined the team!', 'success')
        return redirect(url_for('admin_doctors'))
    
    departments = Department.query.all()
    return render_template('admin/add_doctor.html', departments=departments)


# Admin - Edit Doctor
@app.route('/admin/doctor/<int:doctor_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    
    if request.method == 'POST':
        doctor.name = request.form.get('name')
        doctor.specialization_id = request.form.get('specialization')
        doctor.contact = request.form.get('contact')
        doctor.qualification = request.form.get('qualification')
        doctor.experience = request.form.get('experience')
        doctor.working_hours = request.form.get('working_hours')
        doctor.available_days = request.form.get('available_days')
        
        db.session.commit()
        flash(f'✨ Dr. {doctor.name} updated successfully!', 'success')
        return redirect(url_for('admin_doctors'))
    
    departments = Department.query.all()
    return render_template('admin/edit_doctor.html', doctor=doctor, departments=departments)


# Admin - Toggle Doctor Status
@app.route('/admin/doctor/<int:doctor_id>/toggle', methods=['POST'])
@admin_required
def admin_toggle_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.is_active = not doctor.is_active
    db.session.commit()
    
    status = "activated" if doctor.is_active else "blacklisted"
    flash(f'🎯 Dr. {doctor.name} has been {status}!', 'success')
    return redirect(url_for('admin_doctors'))


# Admin - Search Patients
@app.route('/admin/patients/search', methods=['GET', 'POST'])
@admin_required
def admin_search_patients():
    patients = []
    search_query = ''
    
    if request.method == 'POST':
        search_query = request.form.get('search', '').strip()
        if search_query:
            patients = Patient.query.join(User).filter(
                db.or_(
                    Patient.name.contains(search_query),
                    Patient.contact.contains(search_query),
                    User.email.contains(search_query)
                )
            ).all()
    
    return render_template('admin/search_patients.html', patients=patients, search_query=search_query)
# Admin - View Patient Treatment History
@app.route('/admin/patient/<int:patient_id>/history')
@admin_required
def admin_patient_history(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    
    # Get all completed appointments with treatments
    appointments = Appointment.query.filter(
        Appointment.patient_id == patient_id,
        Appointment.status == 'Completed'
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('admin/patient_history.html', patient=patient, appointments=appointments)


# Admin - Toggle Patient Status
@app.route('/admin/patient/<int:patient_id>/toggle', methods=['POST'])
@admin_required
def admin_toggle_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    patient.is_active = not patient.is_active
    db.session.commit()
    
    status = "activated" if patient.is_active else "blacklisted"
    flash(f'🎯 {patient.name} has been {status}!', 'success')
    return redirect(url_for('admin_search_patients'))


# Admin - View All Appointments
@app.route('/admin/appointments')
@admin_required
def admin_appointments():
    today = datetime.now().date()
    
    upcoming = Appointment.query.filter(
        Appointment.appointment_date >= today,
        Appointment.status == 'Booked'
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).all()
    
    past = Appointment.query.filter(
        db.or_(
            Appointment.appointment_date < today,
            Appointment.status.in_(['Completed', 'Cancelled'])
        )
    ).order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc()).limit(50).all()
    
    return render_template('admin/appointments.html', upcoming=upcoming, past=past)


# ==================== DOCTOR ROUTES ====================

# Doctor Dashboard
@app.route('/doctor/dashboard')
@doctor_required
def doctor_dashboard():
    user_id = session.get('user_id')
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    if not doctor:
        flash('😔 Doctor profile not found', 'error')
        return redirect(url_for('logout'))
    
    # Get today's appointments
    today = datetime.now().date()
    today_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date == today,
        Appointment.status == 'Booked'
    ).all()
    
    # Total patients assigned
    total_patients = Appointment.query.filter_by(doctor_id=doctor.id).distinct(Appointment.patient_id).count()
    
    # Upcoming appointments
    upcoming = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date >= today,
        Appointment.status == 'Booked'
    ).count()
    
    # Random health tip
    health_tip = random.choice(HEALTH_TIPS)
    
    return render_template('doctor/dashboard.html',
                         doctor=doctor,
                         today_appointments=today_appointments,
                         total_patients=total_patients,
                         upcoming_appointments=upcoming,
                         health_tip=health_tip)


# Doctor - View Appointments
@app.route('/doctor/appointments')
@doctor_required
def doctor_appointments():
    user_id = session.get('user_id')
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    today = datetime.now().date()
    
    # All upcoming appointments for next 7 days
    end_date = today + timedelta(days=7)
    appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.appointment_date >= today,
        Appointment.appointment_date <= end_date,
        Appointment.status == 'Booked'
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).all()
    
    return render_template('doctor/appointments.html', doctor=doctor, appointments=appointments)
# Doctor - View My Patients
@app.route('/doctor/patients')
@doctor_required
def doctor_patients():
    user_id = session.get('user_id')
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    # Get all unique patients who have appointments with this doctor
    patients = db.session.query(Patient).join(Appointment).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().all()
    
    return render_template('doctor/patients.html', doctor=doctor, patients=patients)


# Doctor - Complete Appointment
@app.route('/doctor/appointment/<int:appointment_id>/complete', methods=['POST'])
@doctor_required
def doctor_complete_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    appointment.status = 'Completed'
    db.session.commit()
    
    flash(f'✅ Appointment with {appointment.patient.name} marked as completed!', 'success')
    return redirect(url_for('doctor_dashboard'))


# Doctor - Cancel Appointment
@app.route('/doctor/appointment/<int:appointment_id>/cancel', methods=['POST'])
@doctor_required
def doctor_cancel_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    appointment.status = 'Cancelled'
    db.session.commit()
    
    flash(f'❌ Appointment with {appointment.patient.name} has been cancelled.', 'success')
    return redirect(url_for('doctor_dashboard'))


# Doctor - Add Treatment
@app.route('/doctor/appointment/<int:appointment_id>/treatment', methods=['GET', 'POST'])
@doctor_required
def doctor_add_treatment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if request.method == 'POST':
        diagnosis = request.form.get('diagnosis')
        prescription = request.form.get('prescription')
        notes = request.form.get('notes')
        
        # Check if treatment already exists
        treatment = Treatment.query.filter_by(appointment_id=appointment_id).first()
        
        if treatment:
            # Update existing treatment
            treatment.diagnosis = diagnosis
            treatment.prescription = prescription
            treatment.notes = notes
        else:
            # Create new treatment
            treatment = Treatment(
                appointment_id=appointment_id,
                diagnosis=diagnosis,
                prescription=prescription,
                notes=notes
            )
            db.session.add(treatment)
        
        # Mark appointment as completed
        appointment.status = 'Completed'
        db.session.commit()
        
        flash(f'✨ Treatment details saved for {appointment.patient.name}!', 'success')
        return redirect(url_for('doctor_dashboard'))
    
    return render_template('doctor/add_treatment.html', appointment=appointment)


# Doctor - View Patient History
@app.route('/doctor/patient/<int:patient_id>/history')
@doctor_required
def doctor_patient_history(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    
    # Get all completed appointments with treatments
    appointments = Appointment.query.filter(
        Appointment.patient_id == patient_id,
        Appointment.status == 'Completed'
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('doctor/patient_history.html', patient=patient, appointments=appointments)


# Doctor - Update Availability
@app.route('/doctor/availability', methods=['GET', 'POST'])
@doctor_required
def doctor_availability():
    user_id = session.get('user_id')
    doctor = Doctor.query.filter_by(user_id=user_id).first()
    
    if request.method == 'POST':
        working_hours = request.form.get('working_hours')
        available_days = ','.join(request.form.getlist('days'))
        
        doctor.working_hours = working_hours
        doctor.available_days = available_days
        
        db.session.commit()
        flash('✅ Your availability has been updated!', 'success')
        return redirect(url_for('doctor_dashboard'))
    
    # Parse available days for checkboxes
    available_days_list = doctor.available_days.split(',') if doctor.available_days else []
    
    return render_template('doctor/availability.html', doctor=doctor, available_days_list=available_days_list)


# ==================== PATIENT ROUTES ====================

# Patient Dashboard
@app.route('/patient/dashboard')
@patient_required
def patient_dashboard():
    user_id = session.get('user_id')
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    if not patient:
        flash('😔 Patient profile not found', 'error')
        return redirect(url_for('logout'))
    
    # Get all departments
    departments = Department.query.all()
    
    # Get upcoming appointments
    today = datetime.now().date()
    upcoming_appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.appointment_date >= today,
        Appointment.status == 'Booked'
    ).all()
    
    return render_template('patient/dashboard.html',
                         patient=patient,
                         departments=departments,
                         upcoming_appointments=upcoming_appointments)


# Patient - View Doctors by Department
@app.route('/patient/department/<int:dept_id>/doctors')
@patient_required
def patient_view_doctors(dept_id):
    department = Department.query.get_or_404(dept_id)
    doctors = Doctor.query.filter_by(specialization_id=dept_id, is_active=True).all()
    return render_template('patient/view_doctors.html', department=department, doctors=doctors)


# Patient - Book Appointment (Step 1: Select Date)
@app.route('/patient/book/<int:doctor_id>', methods=['GET', 'POST'])
@patient_required
def patient_book_appointment(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    
    if request.method == 'POST':
        # Store selected date in session for step 2
        selected_date = request.form.get('appointment_date')
        session['booking_doctor_id'] = doctor_id
        session['booking_date'] = selected_date
        return redirect(url_for('patient_book_time'))
    
    # Get next 7 days for booking
    today = datetime.now().date()
    available_dates = []
    for i in range(0, 8):
        date = today + timedelta(days=i)
        available_dates.append(date)
    
    return render_template('patient/book_appointment.html', doctor=doctor, available_dates=available_dates)


# Patient - Book Appointment (Step 2: Select Time)
@app.route('/patient/book/time', methods=['GET', 'POST'])
@patient_required
def patient_book_time():
    doctor_id = session.get('booking_doctor_id')
    selected_date = session.get('booking_date')
    
    if not doctor_id or not selected_date:
        flash('⚠️ Please select a doctor and date first', 'error')
        return redirect(url_for('patient_dashboard'))
    
    doctor = Doctor.query.get_or_404(doctor_id)
    
    if request.method == 'POST':
        selected_time = request.form.get('appointment_time')
        
        # ⭐ CONFLICT CHECK: Verify time slot is available BEFORE storing in session
        selected_date_obj = datetime.strptime(selected_date, '%Y-%m-%d').date()
        selected_time_obj = datetime.strptime(selected_time, '%H:%M').time()
        
        existing = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == selected_date_obj,
            Appointment.appointment_time == selected_time_obj,
            Appointment.status == 'Booked'
        ).first()
        if existing:
            flash('❌ This time slot was just booked by another patient! Please select another time.', 'error')
            return redirect(url_for('patient_book_time'))
        
        session['booking_time'] = selected_time
        return redirect(url_for('patient_book_confirm'))
    
    # Generate time slots (9 AM to 5 PM, hourly)
    time_slots = []
    for hour in range(9, 17):
        time_slots.append(f"{hour:02d}:00")
    
    # Check which slots are already booked
    selected_date_obj = datetime.strptime(selected_date, '%Y-%m-%d').date()
    booked_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == selected_date_obj,
        Appointment.status == 'Booked'
    ).all()
    
    booked_times = [apt.appointment_time.strftime('%H:%M') for apt in booked_appointments]
    return render_template('patient/book_time.html', doctor=doctor, selected_date=selected_date, time_slots=time_slots, booked_times=booked_times)


# Patient - Book Appointment (Step 3: Confirm)
# Patient - Book Appointment (Step 3: Confirm)
@app.route('/patient/book/confirm', methods=['GET', 'POST'])
@patient_required
def patient_book_confirm():
    user_id = session.get('user_id')
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    doctor_id = session.get('booking_doctor_id')
    selected_date = session.get('booking_date')
    selected_time = session.get('booking_time')
    
    if not all([doctor_id, selected_date, selected_time]):
        flash('⚠️ Booking information incomplete', 'error')
        return redirect(url_for('patient_dashboard'))
    
    doctor = Doctor.query.get_or_404(doctor_id)
    
    if request.method == 'POST':
        reason = request.form.get('reason', '')
        
        # Convert date and time strings to proper objects
        appointment_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
        appointment_time = datetime.strptime(selected_time, '%H:%M').time()
        # ⭐⭐⭐ CRITICAL DOUBLE-BOOKING PREVENTION ⭐⭐⭐
        # Check ONE MORE TIME if slot is still available (race condition protection)
        existing_appointment = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == appointment_date,
            Appointment.appointment_time == appointment_time,
            Appointment.status == 'Booked'
        ).first()
        
        if existing_appointment:
            flash('❌ Sorry! This time slot was just booked by another patient. Please select a different time.', 'error')
            # Clear time selection but keep date and doctor
            session.pop('booking_time', None)
            return redirect(url_for('patient_book_time'))
        
        # Only create appointment if slot is CONFIRMED available
        try:
            appointment = Appointment(
                patient_id=patient.id,
                doctor_id=doctor_id,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
                reason=reason,
                status='Booked'
            )
            db.session.add(appointment)
            db.session.commit()
            
            # Clear booking session data
            session.pop('booking_doctor_id', None)
            session.pop('booking_date', None)
            session.pop('booking_time', None)
            
            flash(f'🎉 Appointment booked successfully with Dr. {doctor.name}!', 'success')
            return redirect(url_for('patient_appointments'))
        except Exception as e:
            db.session.rollback()
            flash('❌ Error booking appointment. Please try again.', 'error')
            print(f"Booking error: {e}")  # Debug log
            return redirect(url_for('patient_book_time'))
    
    return render_template('patient/book_confirm.html', doctor=doctor, selected_date=selected_date, selected_time=selected_time)

# Patient - View All Appointments
@app.route('/patient/appointments')
@patient_required
def patient_appointments():
    user_id = session.get('user_id')
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    today = datetime.now().date()
    
    # Get upcoming appointments
    upcoming = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.appointment_date >= today,
        Appointment.status == 'Booked'
    ).order_by(Appointment.appointment_date, Appointment.appointment_time).all()
    
    # Get past appointments
    past = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.status.in_(['Completed', 'Cancelled'])
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('patient/appointments.html', patient=patient, upcoming=upcoming, past=past)


# Patient - Cancel Appointment
@app.route('/patient/appointment/<int:appointment_id>/cancel', methods=['POST'])
@patient_required
def patient_cancel_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if appointment belongs to current patient
    user_id = session.get('user_id')
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    if appointment.patient_id != patient.id:
        flash('❌ Unauthorized action', 'error')
        return redirect(url_for('patient_dashboard'))
    
    appointment.status = 'Cancelled'
    db.session.commit()
    
    flash('✅ Appointment cancelled successfully', 'success')
    return redirect(url_for('patient_appointments'))


# Patient - Reschedule Appointment (goes back to booking flow)
@app.route('/patient/appointment/<int:appointment_id>/reschedule')
@patient_required
def patient_reschedule_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Check if appointment belongs to current patient
    user_id = session.get('user_id')
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    if appointment.patient_id != patient.id:
        flash('❌ Unauthorized action', 'error')
        return redirect(url_for('patient_dashboard'))
    
    # Cancel old appointment
    appointment.status = 'Cancelled'
    db.session.commit()
    
    # Redirect to booking with same doctor
    flash('📅 Select new date and time for your appointment', 'success')
    return redirect(url_for('patient_book_appointment', doctor_id=appointment.doctor_id))


# Patient - View Treatment History
@app.route('/patient/history')
@patient_required
def patient_history():
    user_id = session.get('user_id')
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    # Get all completed appointments with treatments
    appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.status == 'Completed'
    ).order_by(Appointment.appointment_date.desc()).all()
    
    return render_template('patient/history.html', patient=patient, appointments=appointments)


# Patient - Update Profile (Inline)
@app.route('/patient/profile/update', methods=['POST'])
@patient_required
def patient_update_profile():
    user_id = session.get('user_id')
    patient = Patient.query.filter_by(user_id=user_id).first()
    
    field = request.form.get('field')
    value = request.form.get('value')
    
    if field == 'name':
        patient.name = value
        session['name'] = value
    elif field == 'age':
        patient.age = value
    elif field == 'contact':
        patient.contact = value
    elif field == 'address':
        patient.address = value
    elif field == 'blood_group':
        patient.blood_group = value
    
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Profile updated!'})


if __name__ == '__main__':
    app.run(debug=True)