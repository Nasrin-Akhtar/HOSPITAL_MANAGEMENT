from flask import current_app as app
from flask import request, redirect, render_template, url_for, session, make_response
from application.model.models import Admin, Doctor, Patient, Department, Appointment, Treatment, AppointmentStatus, DoctorAvailability
from application.model.database import get_db
from datetime import datetime , timezone, timedelta
import random###
import secrets ##
from sqlalchemy import or_, asc, desc
from sqlalchemy.sql.expression import func
import logging
import os
from sqlalchemy.exc import IllegalStateChangeError

db = get_db()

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
    return redirect(url_for('login_patient'))

  

@app.route('/login/admin' , methods = ['POST','GET'])
def admin_login():
    try:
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

        return render_template('doctor_dashboard.html', appointments=appointments, availabilities=availabilities, days=days, range_type=range_type)
    except Exception:
        logging.exception('Error loading doctor dashboard')
        return render_template('doctor_dashboard.html', error='Error loading dashboard')


@app.route('/doctor/appointment/<int:appointment_id>/status', methods=['POST'])
@doctor_required
def update_appointment_status(appointment_id):
    try:
        status = request.form.get('status')
        # Use explicit transaction context so commit/rollback are managed safely
        with db.begin():
            appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
            if not appointment:
                return "Appointment not found", 404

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

        return redirect(request.referrer or url_for('doctor_dashboard'))
    except Exception:
        # If commit was already in progress, rollback() can raise IllegalStateChangeError — handle gracefully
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
                created_at=datetime.utcnow()
            )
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
            is_av = request.form.get('is_available', 'true') == 'true'

            if not date_str:
                return redirect(url_for('doctor_availability'))

            date_obj = datetime.fromisoformat(date_str).date()
            # upsert availability
            existing = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id == doc_id, DoctorAvailability.date == date_obj).first()
            if existing:
                # start_time/end_time come from an <input type="time"> (HH:MM)
                existing.start_time = datetime.strptime(start_time, "%H:%M").time() if start_time else None
                existing.end_time = datetime.strptime(end_time, "%H:%M").time() if end_time else None
                existing.is_available = is_av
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
            db.commit()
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
            
            if not all([first_name, last_name, email, phone, specialization, registration_no, department_id, password]):
                return render_template('add_doctor.html', 
                                     departments=db.query(Department).all(),
                                     error='Please fill all fields')
            
            existing = db.query(Doctor).filter(or_(Doctor.email == email, Doctor.phone == phone, Doctor.registration_no == registration_no)).first()
            if existing:
                return render_template('add_doctor.html',
                                     departments=db.query(Department).all(),
                                     error='Doctor with that email, phone, or registration number already exists')
            
            new_doctor = Doctor(
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                password=password,
                specialization=specialization,
                registration_no=registration_no,
                department_id=int(department_id),
                created_at=datetime.utcnow()
            )
            db.add(new_doctor)
            db.commit()
            return redirect(url_for('admin_page', message_type='success', message='Doctor added successfully'))
        
        except Exception as e:
            db.rollback()
            logging.exception('Error adding doctor')
            return render_template('add_doctor.html',
                                 departments=db.query(Department).all(),
                                 error='Internal error')
    
    departments = db.query(Department).all()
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
    
    try:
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
                                Doctor.specialization.ilike(f'%{doctor_query}%'),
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
                         role=session.get('role'))

@app.route('/admin/doctor/<int:doctor_id>/remove', methods=['POST'])
def remove_doctor(doctor_id):
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        return "Doctor not found", 404
    db.delete(doctor)
    db.commit()
    return redirect(request.referrer or url_for('admin_page'))


@app.route('/patient/dashboard', methods=['GET','POST'])
@patient_required
def patient_dashboard():
    """Patient landing page: search doctors, view upcoming/past appointments, book/reschedule/cancel."""
    patient_id = session.get('user_id')
    doctor_results = []
    doctor_query = ''
    # appointments: upcoming and past
    upcoming = []
    past = []

    try:
        # handle doctor search from patient page
        if request.method == 'POST' and request.form.get('query') and 'doctor_search' in request.form:
            doctor_query = request.form.get('query','').strip()
            if doctor_query:
                doctor_results = db.query(Doctor).filter(
                    or_(
                        Doctor.first_name.ilike(f'%{doctor_query}%'),
                        Doctor.last_name.ilike(f'%{doctor_query}%'),
                        Doctor.specialization.ilike(f'%{doctor_query}%')
                    )
                ).all()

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

        return render_template('patient_dashboard.html', doctor_results=doctor_results, doctor_query=doctor_query, upcoming=upcoming, past=past)
    except Exception:
        logging.exception('Error loading patient dashboard')
        return render_template('patient_dashboard.html', error='Internal error')


@app.route('/patient/doctor/<int:doctor_id>/book', methods=['GET','POST'])
@patient_required
def patient_book_doctor(doctor_id):
    patient_id = session.get('user_id')
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        return "Doctor not found", 404

    if request.method == 'POST':
        date_str = request.form.get('date')
        time_str = request.form.get('time')
        reason = request.form.get('reason')
        if not date_str or not time_str:
            return render_template('patient_book.html', doctor=doctor, error='Please provide date and time')

        date_obj = datetime.fromisoformat(date_str).date()
        # time_str format expected 'HH:MM' from input[type=time]
        time_obj = datetime.strptime(time_str, "%H:%M").time()

        # check availability for that date
        av = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id==doctor_id, DoctorAvailability.date==date_obj).first()
        if not av or not av.is_available:
            return render_template('patient_book.html', doctor=doctor, error='Doctor not available on selected date')
        if av.start_time and av.end_time and not (av.start_time <= time_obj <= av.end_time):
            return render_template('patient_book.html', doctor=doctor, error='Selected time outside doctor availability')

        # ensure no conflicting appointment for doctor at same date/time
        conflict = db.query(Appointment).filter(Appointment.doctor_id==doctor_id, Appointment.appointment_date==date_obj, Appointment.appointment_time==time_obj, Appointment.status != AppointmentStatus.CANCELLED).first()
        if conflict:
            return render_template('patient_book.html', doctor=doctor, error='Time slot already booked')

        new_appt = Appointment(patient_id=patient_id, doctor_id=doctor_id, appointment_date=date_obj, appointment_time=time_obj, reason=reason)
        db.add(new_appt)
        db.commit()
        return redirect(url_for('patient_dashboard'))

    # GET: show next 14 days availability summary
    today = datetime.now().date()
    days = [today + timedelta(days=i) for i in range(14)]
    avail_list = db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id==doctor_id, DoctorAvailability.date>=today, DoctorAvailability.date<=today+timedelta(days=13)).all()
    avail_map = {a.date: a for a in avail_list}
    return render_template('patient_book.html', doctor=doctor, days=days, availabilities=avail_map)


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
    return render_template('patient_reschedule.html', appointment=appt, days=days, availabilities=avail_map)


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


