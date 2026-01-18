from flask import current_app as app
from flask import request, redirect, render_template, url_for, session, make_response, g, flash
from application.model.models import Admin, Doctor, Patient, Department, Appointment, Treatment, AppointmentStatus, DoctorAvailability
from application.model.database import get_db as get_new_db
from datetime import datetime , timezone, timedelta
import random###
import secrets ##
from sqlalchemy import or_, asc, desc
from sqlalchemy.sql.expression import func
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import OrderedDict

import logging
import os
from sqlalchemy.exc import IllegalStateChangeError

def get_db():
    """Get or create a database session for this request."""
    if 'db' not in g:
        g.db = get_new_db()
    return g.db

# Alias for backward compatibility
db = type('DBProxy', (), {'__getattr__': lambda self, name: getattr(get_db(), name)})()

@app.teardown_appcontext
def teardown_db(error):
    """Close the database session at the end of each request."""
    db_session = g.pop('db', None)
    if db_session is not None:
        try:
            if error:
                db_session.rollback()
            db_session.close()
        except Exception:
            logging.exception('Error closing db session')

@app.before_request
def session_expiration_check():
    session.permanent = True

    now = datetime.now(timezone.utc)

    if 'last_active' in session:
        last_active_str = session['last_active']
        try:
            last_active = datetime.fromisoformat(str(last_active_str))
        except ValueError:
            session.clear()
            return redirect(url_for('login_patient'))
        
        if (now-last_active).total_seconds()>60*30:
            session.clear()
            return redirect(url_for('login_patient'))
    session['last_active'] = now.isoformat()

@app.route('/')
def home():
    if 'user_id' not in session:
        return render_template('home1.html', log_in = False)
    return render_template('home1.html' ,log_in = True, role = session['role'])

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username',None)
    session.pop('role', None)
    session.pop('last_active',None)
    # Clear auth cookie if present and redirect to home page
    resp = make_response(redirect(url_for('home')))
    resp.set_cookie('auth_token', '', expires=0)
    return resp

  
@app.route('/login/dummy',methods=['POST', 'GET'])
def dummy_login():
    return render_template("dummy_login.html")
@app.route('/login/admin' , methods = ['POST','GET'])
def admin_login():
    try:
        # Check if another role is already logged in
        if 'user_id' in session and session.get('role') != 'admin':
            current_role = session.get('role', 'user')
            return render_template("admin_login.html", 
                                 message=f"A {current_role} is currently logged in. Please logout first.",
                                 message_type="warning")
        
        message = message_type = ""
        if request.method == 'POST':
            email = request.form.get('email')
            username = request.form.get('username')
            password= request.form.get('password')

            user = db.query(Admin).filter(Admin.username==username).first()

            if user : 
                if user.password == password:
                    resp = make_response(redirect(url_for('admin_page')))
                    token = secrets.token_hex(16)
                    resp.set_cookie('auth_token', token, httponly=True, secure=True, samesite='Lax')  
                    session['user_id'] = user.id
                    session['username'] = user.username
                    session['role'] = "admin"
                    session['last_active'] = datetime.now(timezone.utc).isoformat()
                    session.permanent = True
                    return resp

                else :
                    return redirect(url_for('admin_login', message_type = "danger", message = "wrong password"))
            return redirect(url_for('admin_login', message_type = "warning", message = f"{email} doesn't exist"))
    except Exception as e:
        db.rollback()
        logging.error(f"Error while deleting lot: {e}")
    message = request.args.get('message')
    message_type = request.args.get('message_type', 'info')
    return render_template("admin_login.html", message=message, message_type=message_type)

@app.route('/login/doctor' , methods = ['POST', 'GET'])
def doctor_login():
    try:
        # Check if another role is already logged in
        if 'user_id' in session and session.get('role') != 'doctor':
            current_role = session.get('role', 'user')
            return render_template('doctor_login.html', 
                                 message=f"A {current_role} is currently logged in. Please logout first.",
                                 message_type="warning")
        
        message = message_type = ""
        if request.method =='POST':
            email = request.form.get("email")
            password = request.form.get("password")

            user = db.query(Doctor).filter(Doctor.email == email).first()

            if user:
                if user.password == password:
                    resp = make_response(redirect(url_for('doctor_dashboard')))
                    token = secrets.token_hex(16)
                    resp.set_cookie('auth_token', token, httponly = True, secure = True, samesite = 'Lax')
                    session['user_id']= user.id
                    session['useremail'] = user.email
                    session['role'] = "doctor"
                    session['last_active'] = datetime.now(timezone.utc).isoformat()
                    session.permanent = True
                    return resp
                
                else:
                    return redirect(url_for('doctor_login', message_type = "danger", message = "wrong password"))
            return redirect(url_for('doctor_login', mesage_type = 'warning', message = f"{email} doesn't exist"))
        
    except Exception as e:
        db.rollback()
        logging.error(f"Error while deleting lot: {e}")
        # logging.exception('Error in doctor_login')
    message = request.args.get('message')
    message_type = request.args.get('message_type', 'info')
    return render_template('doctor_login.html', message=message, message_type=message_type)


@app.route('/regester' , methods = ['GET', 'POST'])
def register_patient():
    try:
        if request.method == 'POST':
            first_name = request.form.get('first_name')
            last_name = request.form.get('last_name')
            email = request.form.get('email')
            phone = request.form.get('phone')
            age = request.form.get('age')
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')

            if not all([first_name, last_name, email, phone, age, password, confirm_password]):
                return render_template('patient_register.html', error='Please fill all fields')

            if password != confirm_password:
                return render_template('patient_register.html', error='Passwords do not match')

            existing = db.query(Patient).filter(or_(Patient.email == email, Patient.phone == phone)).first()
            if existing:
                return render_template('patient_register.html', error='User with that email or phone already exists')
            new_patient = Patient(first_name=first_name, last_name=last_name, email=email, phone=phone, password=password, age = int(age),created_at =datetime.utcnow())
            db.add(new_patient)
            db.commit()
            return redirect(url_for('login_patient', message_type='success', message='Registration successful. Please login.'))

    except Exception as e:
        db.rollback()
        logging.error(f"Error registering patient")
        return render_template('patient_register.html', error='Internal error')

    return render_template('patient_register.html')


@app.route('/login/patient', methods=['GET', 'POST'])
def login_patient():
    try:
        if 'user_id' in session and session['role'] == 'patient':
            return redirect(url_for('patient_dashboard'))
        
        # Check if another role is already logged in
        if 'user_id' in session and session.get('role') != 'patient':
            current_role = session.get('role', 'user')
            return render_template('patient_login.html', 
                                 message=f"A {current_role} is currently logged in. Please logout first.",
                                 message_type="warning")
        
        message = message_type = ""
        if request.method == 'POST':
            email = request.form.get('email')
            password = request.form.get('password')

            user = db.query(Patient).filter(Patient.email == email).first()


            if user:
                if user.password == password:
                    resp = make_response(redirect(url_for('patient_dashboard')))
                    token = secrets.token_hex(16)
                    resp.set_cookie('auth_token', token, httponly=True, secure=True, samesite='Lax')
                    session['user_id'] = user.id
                    session['useremail']= user.email
                    session['role'] = 'patient'
                    session['last_active'] = datetime.now(timezone.utc).isoformat()
                    session.permanent = True
                    return resp

            return render_template('patient_login.html', error='Invalid credentials')

    except Exception as e:
        db.rollback()
        logging.error(f"Error while deleting lot: {e}")

    message = request.args.get('message')
    message_type = request.args.get('message_type', 'info')
    return render_template('patient_login.html', message=message, message_type=message_type)


def admin_required(f):
    """Decorator to ensure user is logged in as admin."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function


def doctor_required(f):
    """Decorator to ensure user is logged in as doctor."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'doctor':
            return redirect(url_for('doctor_login'))
        return f(*args, **kwargs)
    return decorated_function


def patient_required(f):
    """Decorator to ensure user is logged in as patient."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'patient':
            return redirect(url_for('login_patient'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/doctor/dashboard')
@doctor_required
def doctor_dashboard():
    try:
        doc_id = session.get('user_id')
        if not doc_id:
            return redirect(url_for('doctor_login'))

        # Get doctor details
        doctor = db.query(Doctor).filter(Doctor.id == doc_id).first()

        # date range: 'day' or 'week'
        range_type = request.args.get('range', 'day')
        today = datetime.now().date()
        if range_type == 'week':
            end_date = today + timedelta(days=6)
            appointments = db.query(Appointment).filter(
                Appointment.doctor_id == doc_id,
                Appointment.appointment_date >= today,
                Appointment.appointment_date <= end_date
            ).order_by(asc(Appointment.appointment_date), asc(Appointment.appointment_time)).all()
        else:
            appointments = db.query(Appointment).filter(
                Appointment.doctor_id == doc_id,
                Appointment.appointment_date == today
            ).order_by(asc(Appointment.appointment_time)).all()

        # load next 7 days availability
        avail_start = today
        avail_end = today + timedelta(days=6)
        avail_list = db.query(DoctorAvailability).filter(
            DoctorAvailability.doctor_id == doc_id,
            DoctorAvailability.date >= avail_start,
            DoctorAvailability.date <= avail_end
        ).all()

        days = [today + timedelta(days=i) for i in range(7)]
        availabilities = {a.date: a for a in avail_list}

        return render_template('doctor_dashboard.html', doctor=doctor, appointments=appointments, availabilities=availabilities, days=days, range_type=range_type)
    except Exception:
        logging.exception('Error loading doctor dashboard')
        return render_template('doctor_dashboard.html', error='Error loading dashboard')


@app.route('/doctor/appointment/<int:appointment_id>/status', methods=['POST'])
@doctor_required
def update_appointment_status(appointment_id):
    try:
        status = request.form.get('status')
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if not appointment:
            return "Appointment not found", 404

        # Check if trying to mark a future appointment as completed (check both date and time)
        if status == 'Completed':
            now = datetime.now()
            appointment_datetime = datetime.combine(appointment.appointment_date, appointment.appointment_time)
            if appointment_datetime > now:
                flash('Cannot mark future appointments as completed. Please wait until the appointment time has passed.', 'error')
                return redirect(request.referrer or url_for('doctor_dashboard'))

        if status == 'Completed':
            appointment.status = AppointmentStatus.COMPLETED
            appointment.completed_at = datetime.utcnow()
        elif status == 'Cancelled':
            appointment.status = AppointmentStatus.CANCELLED
            appointment.cancelled_at = datetime.utcnow()
        else:
            # no state change requested
            return redirect(request.referrer or url_for('doctor_dashboard'))

        db.add(appointment)
        db.commit()
        return redirect(request.referrer or url_for('doctor_dashboard'))
    except Exception:
        try:
            db.rollback()
        except IllegalStateChangeError:
            logging.warning('Rollback attempted during commit; state change error suppressed')
        except Exception:
            logging.exception('Rollback failed')
        logging.exception('Error updating appointment status')
        return redirect(request.referrer or url_for('doctor_dashboard'))


@app.route('/doctor/appointment/<int:appointment_id>/treatment', methods=['GET', 'POST'])
@doctor_required
def add_treatment(appointment_id):
    try:
        appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
        if not appointment:
            return "Appointment not found", 404

        # Check if treatment already exists
        if appointment.treatments:
            # flash('Treatment already exists for this appointment', 'error')
            return redirect(url_for('doctor_dashboard'))

        if request.method == 'POST':
            diagnosis = request.form.get('diagnosis')
            prescription = request.form.get('prescription')
            follow_up = request.form.get('follow_up')

            if not diagnosis:
                return render_template('doctor_treatment_form.html', appointment=appointment, error='Diagnosis is required')

            treatment = Treatment(
                appointment_id=appointment.id,
                patient_id=appointment.patient_id,
                doctor_id=appointment.doctor_id,
                diagnosis=diagnosis,
                prescription=prescription,
                follow_up_notes=follow_up,
                created_at=datetime.utcnow())
            db.add(treatment)
            # optionally mark appointment completed when treatment added
            appointment.status = AppointmentStatus.COMPLETED
            appointment.completed_at = datetime.utcnow()
            db.add(appointment)
            db.commit()
            return redirect(url_for('doctor_dashboard'))

        return render_template('doctor_treatment_form.html', appointment=appointment)
    except Exception:
        db.rollback()
        logging.exception('Error adding treatment')
        return render_template('doctor_treatment_form.html', appointment=appointment, error='Internal error')


@app.route('/doctor/patient/<int:patient_id>/history')
@doctor_required
def patient_history(patient_id):
    try:
        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            return "Patient not found", 404

        # load appointments and treatments
        appointments = db.query(Appointment).filter(Appointment.patient_id == patient_id).order_by(desc(Appointment.appointment_date), desc(Appointment.appointment_time)).all()
        treatments = db.query(Treatment).filter(Treatment.patient_id == patient_id).order_by(desc(Treatment.created_at)).all()

        return render_template('patient_history.html', patient=patient, appointments=appointments, treatments=treatments)
    except Exception:
        logging.exception('Error loading patient history')
        return render_template('patient_history.html', error='Internal error')


@app.route('/doctor/availability', methods=['GET', 'POST'])
@doctor_required
def doctor_availability():
    try:
        doc_id = session.get('user_id')
        today = datetime.now().date()
        days = [today + timedelta(days=i) for i in range(7)]

        if request.method == 'POST':
            # Expect form fields: date, start_time, end_time, is_available
            date_str = request.form.get('date')
            start_time = request.form.get('start_time')
            end_time = request.form.get('end_time')
            # Get last value (checkbox overrides hidden field if checked)
            is_available_values = request.form.getlist('is_available')
            is_av = is_available_values[-1] == 'true' if is_available_values else False

            if not date_str:
                return redirect(url_for('doctor_availability'))

            # Validate start_time < end_time
            if start_time and end_time:
                start_time_obj = datetime.strptime(start_time, "%H:%M").time()
                end_time_obj = datetime.strptime(end_time, "%H:%M").time()
                if start_time_obj >= end_time_obj:
                    flash('Start time must be less than end time', 'error')
                    availabilities = {a.date: a for a in db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id == doc_id, DoctorAvailability.date >= today, DoctorAvailability.date <= today + timedelta(days=6)).all()}
                    return render_template('doctor_availability.html', days=days, availabilities=availabilities)

            date_obj = datetime.fromisoformat(date_str).date()
            
            # Check if there are existing booked appointments on this date
            affected_appointments = db.query(Appointment).filter(
                Appointment.doctor_id == doc_id,
                Appointment.appointment_date == date_obj,
                Appointment.status == AppointmentStatus.BOOKED
            ).all()
            
            # upsert availability
            existing = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id == doc_id, DoctorAvailability.date == date_obj).first()
            
            availability_changed = False
            if existing:
                # Check if times are actually changing
                old_start = existing.start_time
                old_end = existing.end_time
                old_available = existing.is_available
                
                # start_time/end_time come from an <input type="time"> (HH:MM)
                existing.start_time = datetime.strptime(start_time, "%H:%M").time() if start_time else None
                existing.end_time = datetime.strptime(end_time, "%H:%M").time() if end_time else None
                existing.is_available = is_av
                
                if old_start != existing.start_time or old_end != existing.end_time or old_available != existing.is_available:
                    availability_changed = True
                
                db.add(existing)
            else:
                new_av = DoctorAvailability(
                    doctor_id=doc_id,
                    date=date_obj,
                    start_time=datetime.strptime(start_time, "%H:%M").time() if start_time else None,
                    end_time=datetime.strptime(end_time, "%H:%M").time() if end_time else None,
                    is_available=is_av
                )
                db.add(new_av)
                availability_changed = True
            
            # If doctor marks unavailable, cancel all booked appointments for that date
            cancelled_count = 0
            if not is_av and affected_appointments:
                for appt in affected_appointments:
                    appt.status = AppointmentStatus.CANCELLED
                    appt.cancelled_at = datetime.utcnow()
                    db.add(appt)
                    cancelled_count += 1
                flash(f'All {cancelled_count} booked appointments for this date have been cancelled.', 'success')

            db.commit()

            # Notify affected patients if availability changed (other than full cancellation)
            if availability_changed and is_av and affected_appointments:
                doctor = db.query(Doctor).filter(Doctor.id == doc_id).first()
                for appt in affected_appointments:
                    patient = appt.patient
                    if patient:
                        notification_msg = f"Doctor {doctor.first_name} {doctor.last_name}'s availability has changed for your appointment on {date_obj.strftime('%Y-%m-%d')}. Please check the details."
                        logging.info(f"Notification for patient {patient.id}: {notification_msg}")
                flash(f'{len(affected_appointments)} patient(s) with appointments on this date will be notified', 'success')

            return redirect(url_for('doctor_availability'))

        availabilities = {a.date: a for a in db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id == doc_id, DoctorAvailability.date >= today, DoctorAvailability.date <= today + timedelta(days=6)).all()}
        return render_template('doctor_availability.html', days=days, availabilities=availabilities)
    except Exception:
        db.rollback()
        logging.exception('Error managing availability')
        return render_template('doctor_availability.html', error='Internal error')


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Admin dashboard with statistics and quick actions."""
    try:
        total_doctors = db.query(Doctor).count()
        total_patients = db.query(Patient).count()
        total_appointments = db.query(Appointment).count()

        # Upcoming appointments (greater than today)
        today = datetime.now().date()
        upcoming_appointments = db.query(Appointment).filter(
            Appointment.appointment_date >= today
        ).count()

        # Prepare plots (saved under static/plots)
        plots_dir = os.path.join(app.root_path, 'static', 'plots')
        try:
            os.makedirs(plots_dir, exist_ok=True)
        except Exception:
            logging.exception('Could not create plots directory')

        # Generate appointments by day for last 14 days
        try:
            days = [today - timedelta(days=i) for i in range(13, -1, -1)]
            day_labels = [d.strftime('%Y-%m-%d') for d in days]
            counts = OrderedDict((lbl, 0) for lbl in day_labels)

            appts = db.query(Appointment).filter(Appointment.appointment_date >= days[0]).all()
            for a in appts:
                key = a.appointment_date.strftime('%Y-%m-%d')
                if key in counts:
                    counts[key] += 1

            # Plot line chart
            try:
                plt.clf()
                plt.plot(list(counts.keys()), list(counts.values()), marker='o')
                plt.xticks(rotation=45)
                plt.title('Appointments (Last 14 Days)')
                plt.ylabel('Number of Appointments')
                plt.tight_layout()
                plt.grid(axis ='y', alpha = 0.3)
                plt.savefig(os.path.join(plots_dir, 'appointments_by_day.png'))
                plt.close()
            except Exception:
                logging.exception('Failed to generate appointments_by_day plot')

            # Patients age distribution
            try:
                ages = [p.age for p in db.query(Patient).all() if p.age is not None]
                buckets = ['0-13', '14-20', '21-30', '31-49', '50-69', '70+']
                bucket_counts = [0] * len(buckets)
                for age in ages:
                    if age <= 14:
                        bucket_counts[0] += 1
                    elif age <= 21:
                        bucket_counts[1] += 1
                    elif age <= 31:
                        bucket_counts[2] += 1
                    elif age <= 50:
                        bucket_counts[3] += 1
                    elif age <= 70:
                        bucket_counts[4] += 1
                    else:
                        bucket_counts[4] += 1

                plt.clf()
                plt.bar(buckets, bucket_counts, color=['#2b8cff', '#2ecc71', '#f1c40f', '#e67e22', '#e74c3c'])
                plt.title('Patients Age Distribution', fontsize= 14)
                plt.xlabel('Patient age bucket', fontsize = 12)
                plt.ylabel('count', fontsize=12)
                plt.tight_layout()
                plt.grid(axis= 'y', alpha = 0.3)
                plt.savefig(os.path.join(plots_dir, 'patients_age_distribution.png'))
                plt.close()
            except Exception:
                logging.exception('Failed to generate patients_age_distribution plot')

            # Overview pie: appointment status distribution
            try:
                status_counts = {AppointmentStatus.BOOKED.value: 0, AppointmentStatus.COMPLETED.value: 0, AppointmentStatus.CANCELLED.value: 0}
                for a in db.query(Appointment).all():
                    status_counts[a.status.value] = status_counts.get(a.status.value, 0) + 1

                plt.clf()
                plt.figure(figsize=(10, 8))
                labels = list(status_counts.keys())
                sizes = [status_counts[lbl] for lbl in labels]
                colors = ['#3498db', '#2ecc71', '#e74c3c']
                plt.pie(sizes, labels=labels, autopct='%1.1f%%', colors=colors, startangle=160, textprops={'fontsize': 16}, labeldistance=1.1)
                plt.title('Appointment Status Share', fontsize=22)
                plt.legend(labels, loc='best', fontsize=14)
                plt.tight_layout()
                plt.savefig(os.path.join(plots_dir, 'hospital_overview.png'))
                plt.close()
            except Exception:
                logging.exception('Failed to generate hospital_overview pie')

        except Exception:
            # matplotlib missing or other plotting error; skip plot generation
            logging.exception('Matplotlib not available or plotting failed')

        return render_template('admin_dashboard.html', 
                             total_doctors=total_doctors,
                             total_patients=total_patients,
                             total_appointments=total_appointments,
                             upcoming_appointments=upcoming_appointments)
    except Exception as e:
        logging.exception('Error loading admin dashboard')
        return render_template('admin_dashboard.html', error='Error loading dashboard data')


@app.route('/admin/doctor/add', methods=['GET', 'POST'])
@admin_required
def add_doctor():
    # Try to load departments up-front so we don't make DB calls inside exception handlers
    try:
        departments = db.query(Department).all()
    except Exception:
        logging.exception('Could not load departments')
        departments = []

    if request.method == 'POST':
        try:
            first_name = request.form.get('first_name')
            last_name = request.form.get('last_name')
            email = request.form.get('email')
            phone = request.form.get('phone')
            specialization = request.form.get('specialization')
            registration_no = request.form.get('registration_no')
            department_id = request.form.get('department_id')
            password = request.form.get('password')
            fees = request.form.get('fees')
            
            
            if not all([first_name, last_name, email, phone, specialization, registration_no, department_id, password, fees]):
                return render_template('add_doctor.html', 
                                     departments=departments,
                                     error='Please fill all fields')
            
            existing = db.query(Doctor).filter(or_(Doctor.email == email, Doctor.phone == phone, Doctor.registration_no == registration_no)).first()
            if existing:
                return render_template('add_doctor.html',
                                     departments=departments,
                                     error='Doctor with that email, phone, or registration number already exists')
            
            new_doctor = Doctor(
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                password=password,
                fees= int(fees),
                specialization=specialization,
                registration_no=registration_no,
                department_id=int(department_id),
                created_at=datetime.utcnow()
            )
            db.add(new_doctor)
            db.commit()
            return redirect(url_for('admin_page', message_type='success', message='Doctor added successfully'))
        
        except Exception as e:
            # Safe rollback: commit may already be in progress which makes rollback illegal
            try:
                db.rollback()
            except IllegalStateChangeError:
                logging.warning('Rollback attempted during commit; state change error suppressed')
            except Exception:
                logging.exception('Rollback failed')
            logging.exception('Error adding doctor')
            return render_template('add_doctor.html',
                                 departments=departments,
                                 error='Internal error')

    return render_template('add_doctor.html', departments=departments)


@app.route('/admin/page', methods= ['GET','POST'])
@admin_required
def admin_page():
    doctor_results = []
    doctor_query = ""
    patient_results = []
    patient_query = ""
    appointments = []
    show_appointments = False
    all_doctors = []
    
    try:
        # Load all doctors for the slider
        all_doctors = db.query(Doctor).all()
        
        # Handle doctor/patient searches and appointment views
        if request.method == 'POST':
            # View all appointments button
            if 'view_appointments' in request.form:
                show_appointments = True
                appointments = db.query(Appointment).join(Patient).join(Doctor).order_by(desc(Appointment.appointment_date), desc(Appointment.appointment_time)).all()

            # Determine which search form was submitted by checking the button name
            if request.form.get('query'):
                # Doctor search
                if 'doctor_search' in request.form:
                    doctor_query = request.form.get('query', '').strip()
                    if doctor_query:
                        doctor_results = db.query(Doctor).filter(
                            or_(
                                Doctor.first_name.ilike(f'%{doctor_query}%'),
                                Doctor.last_name.ilike(f'%{doctor_query}%'),
                                # allow searching by department name as well as specialization
                                Doctor.specialization.ilike(f'%{doctor_query}%'),
                                Doctor.department.has(Department.name.ilike(f'%{doctor_query}%')),
                                Doctor.registration_no.ilike(f'%{doctor_query}%'),
                                Doctor.email.ilike(f'%{doctor_query}%'),
                                Doctor.id == (int(doctor_query) if doctor_query.isdigit() else -1)
                            )
                        ).all()

                        # If doctors found, also load their appointments
                        if doctor_results:
                            show_appointments = True
                            doctor_ids = [d.id for d in doctor_results]
                            appointments = db.query(Appointment).filter(Appointment.doctor_id.in_(doctor_ids)).order_by(desc(Appointment.appointment_date), desc(Appointment.appointment_time)).all()

                # Patient search
                elif 'patient_search' in request.form:
                    patient_query = request.form.get('query', '').strip()
                    if patient_query:
                        patient_results = db.query(Patient).filter(
                            or_(
                                Patient.first_name.ilike(f'%{patient_query}%'),
                                Patient.last_name.ilike(f'%{patient_query}%'),
                                Patient.email.ilike(f'%{patient_query}%'),
                                Patient.phone.ilike(f'%{patient_query}%'),
                                Patient.id == (int(patient_query) if patient_query.isdigit() else -1)
                            )
                        ).all()

                        # If patients found, also load their appointments
                        if patient_results:
                            show_appointments = True
                            patient_ids = [p.id for p in patient_results]
                            appointments = db.query(Appointment).filter(Appointment.patient_id.in_(patient_ids)).order_by(desc(Appointment.appointment_date), desc(Appointment.appointment_time)).all()
    except Exception as e:
        logging.exception('Error in admin_page search')
    
    return render_template('admin_page.html',
                         doctor_results=doctor_results,
                         doctor_query=doctor_query,
                         results=patient_results,
                         query=patient_query,
                         appointments=appointments,
                         show_appointments=show_appointments,
                         all_doctors=all_doctors,
                         role=session.get('role'))

@app.route('/admin/doctor/<int:doctor_id>/remove', methods=['POST'])
def remove_doctor(doctor_id):
    try:
        doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
        if not doctor:
            return "Doctor not found", 404

        # Use transaction context to ensure commit/rollback handled by SQLAlchemy
        db.delete(doctor)
        db.commit()
        return redirect(request.referrer or url_for('admin_page'))

    except Exception:
        # Safe rollback: commit may already be in progress which makes rollback illegal
        try:
            db.rollback()
        except IllegalStateChangeError:
            logging.warning('Rollback attempted during commit; state change error suppressed')
        except Exception:
            logging.exception('Rollback failed')
        logging.exception('Error removing doctor')
        # Pre-load departments to avoid DB calls inside error path if needed
        try:
            departments = db.query(Department).all()
        except Exception:
            departments = []
        return render_template('admin_page.html', departments=departments, error='Internal error')


@app.route('/patient/dashboard', methods=['GET','POST'])
@patient_required
def patient_dashboard():
    """Patient landing page: search doctors, view upcoming/past appointments, book/reschedule/cancel."""
    patient_id = session.get('user_id')
    doctor_results = []
    doctor_query = ''
    selected_department = None
    departments = []
    # appointments: upcoming and past
    upcoming = []
    past = []

    try:
        # Load all departments for buttons
        departments = db.query(Department).all()

        # handle doctor search from patient page
        if request.method == 'POST' and request.form.get('query') and 'doctor_search' in request.form:
            doctor_query = request.form.get('query','').strip()
            if doctor_query:
                doctor_results = db.query(Doctor).filter(
                    or_(
                        Doctor.first_name.ilike(f'%{doctor_query}%'),
                        Doctor.last_name.ilike(f'%{doctor_query}%'),
                        # search by department name as well as specialization
                        Doctor.specialization.ilike(f'%{doctor_query}%'),
                        Doctor.department.has(Department.name.ilike(f'%{doctor_query}%'))
                    )
                ).all()
        
        # Handle department filter
        if request.method == 'POST' and 'department_id' in request.form:
            department_id = request.form.get('department_id')
            if department_id:
                selected_department = int(department_id)
                doctor_results = db.query(Doctor).filter(Doctor.department_id == selected_department).all()
        
        # Handle GET request with department parameter
        if request.method == 'GET' and request.args.get('department_id'):
            department_id = request.args.get('department_id')
            if department_id:
                selected_department = int(department_id)
                doctor_results = db.query(Doctor).filter(Doctor.department_id == selected_department).all()

        # load appointments for patient
        today = datetime.now().date()
        # Upcoming: future or today appointments which are still booked
        upcoming = db.query(Appointment).filter(
            Appointment.patient_id == patient_id,
            Appointment.appointment_date >= today,
            Appointment.status == AppointmentStatus.BOOKED
        ).order_by(asc(Appointment.appointment_date), asc(Appointment.appointment_time)).all()

        # Past: any appointment before today OR appointments marked COMPLETED (even if date == today)
        past = db.query(Appointment).filter(
            Appointment.patient_id == patient_id,
            or_(
                Appointment.appointment_date < today,
                Appointment.status == AppointmentStatus.COMPLETED
            )
        ).order_by(desc(Appointment.appointment_date), desc(Appointment.appointment_time)).all()

        return render_template('patient_dashboard.html', doctor_results=doctor_results, doctor_query=doctor_query, upcoming=upcoming, past=past, departments=departments, selected_department=selected_department)
    except Exception:
        logging.exception('Error loading patient dashboard')
        return render_template('patient_dashboard.html', error='Internal error', departments=[], selected_department=None)


@app.route('/patient/doctor/<int:doctor_id>/book', methods=['GET','POST'])
@patient_required
def patient_book_doctor(doctor_id):
    patient_id = session.get('user_id')
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        return "Doctor not found", 404
    # Precompute days/availability/slots so POST error paths can re-render the page with full context
    today = datetime.now().date()
    days = [today + timedelta(days=i) for i in range(14)]
    avail_list = db.query(DoctorAvailability).filter(
        DoctorAvailability.doctor_id==doctor_id,
        DoctorAvailability.date>=today,
        DoctorAvailability.date<=today+timedelta(days=13)
    ).all()
    avail_map = {a.date: a for a in avail_list}

    # Check if this page was opened for rescheduling an existing appointment (from args or form)
    reschedule_id = request.args.get('reschedule_id') or request.form.get('reschedule_id')
    exclude_id = None
    if reschedule_id:
        try:
            exclude_id = int(reschedule_id)
        except (ValueError, TypeError):
            exclude_id = None

    # Get all booked slots for this doctor in the next 14 days (exclude the appointment being rescheduled so its slot shows available)
    booked_query = db.query(Appointment.appointment_date, Appointment.appointment_time).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date >= today,
        Appointment.status == AppointmentStatus.BOOKED
    )
    if exclude_id:
        booked_query = booked_query.filter(Appointment.id != exclude_id)
    booked = booked_query.all()
    booked_slots = set((b.appointment_date, b.appointment_time) for b in booked)

    # Build slots_map with booked flag
    slots_map = {}
    for a in avail_list:
        slot_list = []
        try:
            if a.is_available and a.start_time and a.end_time:
                start_dt = datetime.combine(a.date, a.start_time)
                end_dt = datetime.combine(a.date, a.end_time)
                step = timedelta(minutes=30)
                t = start_dt
                while t <= end_dt:
                    slot_time = t.time()
                    is_booked = (a.date, slot_time) in booked_slots
                    slot_list.append({'time': slot_time.strftime('%H:%M'), 'booked': is_booked})
                    t += step
        except Exception:
            logging.exception('Error computing slots for availability %s', a)
        slots_map[a.date.isoformat()] = slot_list

    # allow optional reschedule flow: if reschedule_id is provided, we'll update that appointment instead of creating a new one
    if request.method == 'POST':
        date_str = request.form.get('date')
        time_str = request.form.get('time')
        reason = request.form.get('reason')
        reschedule_id = request.form.get('reschedule_id') or request.args.get('reschedule_id')
        if not date_str or not time_str:
            return render_template('patient_book.html', doctor=doctor, error='Please provide date and time', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=(date_str or (days[0].isoformat() if days else '')), reschedule_id=reschedule_id)

        date_obj = datetime.fromisoformat(date_str).date()
        # time_str format expected 'HH:MM'
        time_obj = datetime.strptime(time_str, "%H:%M").time()

        # check availability for that date
        av = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id==doctor_id, DoctorAvailability.date==date_obj).first()
        if not av or not av.is_available:
            return render_template('patient_book.html', doctor=doctor, error='Doctor not available on selected date', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=date_str, reschedule_id=reschedule_id)
        if av.start_time and av.end_time and not (av.start_time <= time_obj <= av.end_time):
            return render_template('patient_book.html', doctor=doctor, error='Selected time outside doctor availability', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=date_str, reschedule_id=reschedule_id)

        # If rescheduling, update existing appointment (ensure patient owns it)
        if reschedule_id:
            try:
                res_id = int(reschedule_id)
            except ValueError:
                res_id = None
        else:
            res_id = None

        if res_id:
            appt_to_update = db.query(Appointment).filter(Appointment.id==res_id, Appointment.patient_id==patient_id).first()
            if not appt_to_update:
                return render_template('patient_book.html', doctor=doctor, error='Original appointment not found', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=date_str, reschedule_id=reschedule_id)

            # Check if patient already has another appointment at the same time (excluding current one)
            patient_conflict = db.query(Appointment).filter(
                Appointment.patient_id==patient_id,
                Appointment.appointment_date==date_obj,
                Appointment.appointment_time==time_obj,
                Appointment.id!=appt_to_update.id,
                Appointment.status==AppointmentStatus.BOOKED
            ).first()
            if patient_conflict:
                return render_template('patient_book.html', doctor=doctor, error='You already have an appointment at this time with another doctor', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=date_str, reschedule_id=reschedule_id)

            # check conflict excluding the appointment being updated
            conflict = db.query(Appointment).filter(
                Appointment.doctor_id==doctor_id,
                Appointment.appointment_date==date_obj,
                Appointment.appointment_time==time_obj,
                Appointment.id!=appt_to_update.id,
                Appointment.status==AppointmentStatus.BOOKED
            ).first()
            if conflict:
                return render_template('patient_book.html', doctor=doctor, error='Time slot already booked', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=date_str, reschedule_id=reschedule_id)

            # update fields and save
            appt_to_update.appointment_date = date_obj
            appt_to_update.appointment_time = time_obj
            appt_to_update.reason = reason
            appt_to_update.updated_at = datetime.utcnow()
            appt_to_update.status = AppointmentStatus.BOOKED
            db.add(appt_to_update)
            db.commit()
            return redirect(url_for('patient_dashboard'))

        # standard new appointment flow
        # Block if patient has a BOOKED appointment that overlaps with the requested time window (30 min)
        requested_start = datetime.combine(date_obj, time_obj)
        requested_end = requested_start + timedelta(minutes=30)
        patient_conflict = db.query(Appointment).filter(
            Appointment.patient_id == patient_id,
            Appointment.appointment_date == date_obj,
            Appointment.status == AppointmentStatus.BOOKED
        ).all()
        for appt in patient_conflict:
            appt_start = datetime.combine(appt.appointment_date, appt.appointment_time)
            appt_end = appt_start + timedelta(minutes=30)
            # If windows overlap
            if (requested_start < appt_end and requested_end > appt_start):
                return render_template('patient_book.html', doctor=doctor, error='You already have an overlapping appointment with another doctor in this time window', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=date_str, reschedule_id=reschedule_id)

        # Also block if this doctor already has a BOOKED appointment at this time
        doctor_conflict = db.query(Appointment).filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == date_obj,
            Appointment.appointment_time == time_obj,
            Appointment.status == AppointmentStatus.BOOKED
        ).first()
        if doctor_conflict:
            return render_template('patient_book.html', doctor=doctor, error='Time slot already booked', days=days, availabilities=avail_map, slots_map=slots_map, selected_date=date_str, reschedule_id=reschedule_id)

        new_appt = Appointment(patient_id=patient_id, doctor_id=doctor_id, appointment_date=date_obj, appointment_time=time_obj, reason=reason, status=AppointmentStatus.BOOKED)
        db.add(new_appt)
        db.commit()
        return redirect(url_for('patient_dashboard'))

    # GET: show next 14 days availability summary
    today = datetime.now().date()
    days = [today + timedelta(days=i) for i in range(14)]
    avail_list = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id==doctor_id, DoctorAvailability.date>=today, DoctorAvailability.date<=today+timedelta(days=13)).all()
    avail_map = {a.date: a for a in avail_list}
    # Precompute 30-minute slots for each availability so template can be JS-free
    slots_map = {}
    # Check if this page was opened for rescheduling an existing appointment
    reschedule_id = request.args.get('reschedule_id')
    exclude_id = None
    if reschedule_id:
        try:
            exclude_id = int(reschedule_id)
        except ValueError:
            exclude_id = None

    # Get all booked slots for this doctor in the next 14 days (exclude the appointment being rescheduled so its slot shows available)
    booked_query = db.query(Appointment.appointment_date, Appointment.appointment_time).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date >= today,
        Appointment.status == AppointmentStatus.BOOKED
    )
    if exclude_id:
        booked_query = booked_query.filter(Appointment.id != exclude_id)
    booked = booked_query.all()
    booked_slots = set((b.appointment_date, b.appointment_time) for b in booked)

    for a in avail_list:
        slot_list = []
        try:
            if a.is_available and a.start_time and a.end_time:
                start_dt = datetime.combine(a.date, a.start_time)
                end_dt = datetime.combine(a.date, a.end_time)
                step = timedelta(minutes=30)
                t = start_dt
                while t <= end_dt:
                    slot_time = t.time()
                    is_booked = (a.date, slot_time) in booked_slots
                    slot_list.append({'time': slot_time.strftime('%H:%M'), 'booked': is_booked})
                    t += step
        except Exception:
            logging.exception('Error computing slots for availability %s', a)
        slots_map[a.date.isoformat()] = slot_list

    return render_template('patient_book.html', doctor=doctor, days=days, availabilities=avail_map, slots_map=slots_map)


@app.route('/patient/appointment/<int:appointment_id>/reschedule', methods=['GET','POST'])
@patient_required
def patient_reschedule(appointment_id):
    patient_id = session.get('user_id')
    appt = db.query(Appointment).filter(Appointment.id==appointment_id, Appointment.patient_id==patient_id).first()
    if not appt:
        return "Appointment not found", 404

    if request.method == 'POST':
        date_str = request.form.get('date')
        time_str = request.form.get('time')
        if not date_str or not time_str:
            return render_template('patient_reschedule.html', appointment=appt, error='Please provide date and time')

        date_obj = datetime.fromisoformat(date_str).date()
        # time_str format expected 'HH:MM' from input[type=time]
        time_obj = datetime.strptime(time_str, "%H:%M").time()

        # check availability
        av = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id==appt.doctor_id, DoctorAvailability.date==date_obj).first()
        if not av or not av.is_available:
            return render_template('patient_reschedule.html', appointment=appt, error='Doctor not available on selected date')
        if av.start_time and av.end_time and not (av.start_time <= time_obj <= av.end_time):
            return render_template('patient_reschedule.html', appointment=appt, error='Selected time outside doctor availability')

        conflict = db.query(Appointment).filter(Appointment.doctor_id==appt.doctor_id, Appointment.appointment_date==date_obj, Appointment.appointment_time==time_obj, Appointment.id!=appt.id, Appointment.status != AppointmentStatus.CANCELLED).first()
        if conflict:
            return render_template('patient_reschedule.html', appointment=appt, error='Time slot already booked')

        appt.appointment_date = date_obj
        appt.appointment_time = time_obj
        appt.updated_at = datetime.utcnow()
        db.add(appt)
        db.commit()
        return redirect(url_for('patient_dashboard'))

    # GET
    today = datetime.now().date()
    days = [today + timedelta(days=i) for i in range(14)]
    avail_list = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id==appt.doctor_id, DoctorAvailability.date>=today, DoctorAvailability.date<=today+timedelta(days=13)).all()
    avail_map = {a.date: a for a in avail_list}
    # compute slots map for reschedule page as well
    slots_map = {}
    for a in avail_list:
        slots = []
        try:
            if a.is_available and a.start_time and a.end_time:
                start_dt = datetime.combine(a.date, a.start_time)
                end_dt = datetime.combine(a.date, a.end_time)
                step = timedelta(minutes=30)
                t = start_dt
                while t <= end_dt:
                    slots.append(t.time().strftime('%H:%M'))
                    t += step
        except Exception:
            logging.exception('Error computing slots for availability %s', a)
        slots_map[a.date] = slots

    return render_template('patient_reschedule.html', appointment=appt, days=days, availabilities=avail_map, slots_map=slots_map)


@app.route('/patient/appointment/<int:appointment_id>/cancel', methods=['POST'])
@patient_required
def patient_cancel_appointment(appointment_id):
    patient_id = session.get('user_id')
    appt = db.query(Appointment).filter(Appointment.id==appointment_id, Appointment.patient_id==patient_id).first()
    if not appt:
        return "Appointment not found", 404
    appt.status = AppointmentStatus.CANCELLED
    appt.cancelled_at = datetime.utcnow()
    db.add(appt)
    db.commit()
    return redirect(url_for('patient_dashboard'))


@app.route('/patient/profile', methods=['GET','POST'])
@patient_required
def patient_profile():
    patient_id = session.get('user_id')
    patient = db.query(Patient).filter(Patient.id==patient_id).first()
    if not patient:
        return "Patient not found", 404

    if request.method == 'POST':
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        age = request.form.get('age')

        logging.debug(f"patient_profile POST data: first_name={first_name}, last_name={last_name}, email={email}, phone={phone}, age={age}")

        if not all([first_name, last_name, email, phone, age]):
            return render_template('patient_profile.html', patient=patient, error='Please fill all fields')

        # basic uniqueness checks
        existing = db.query(Patient).filter(Patient.email==email, Patient.id!=patient_id).first()
        if existing:
            return render_template('patient_profile.html', patient=patient, error='Email already in use')

        patient.first_name = first_name
        patient.last_name = last_name
        patient.email = email
        patient.phone = phone
        patient.age = int(age)
        db.add(patient)
        db.commit()
        logging.info(f"Patient {patient_id} profile updated")
        return redirect(url_for('patient_profile'))

    return render_template('patient_profile.html', patient=patient)


