from flask import current_app as app
from flask import request, redirect, render_template, url_for, session, make_response
from application.model.models import Admin, Doctor, Patient, Department, Appointment, Treatment
from application.model.database import get_db
from datetime import datetime , timezone, timedelta
import random###
import secrets ##
from sqlalchemy import or_, asc, desc
from sqlalchemy.sql.expression import func
import logging
import os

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

            user = db.query('Doctor').filter(Doctor.email == email).first()

            if user:
                if user.password == password:
                    resp = make_response(redirect(url_for('doctor_dashbord')))
                    token = secrets.token_hex(16)
                    resp.set_cookie('auth_token', token, httponly = True, secure = True, samesite = 'Lax')
                    session['user_id']= user.id
                    session['username']= user.email
                    session['role'] = "doctor"
                    session['last_active'] = datetime.now(timezone.utc).isoformat()
                    session.permanent = True
                    return resp
                
                else:
                    return redirect(url_for('doctor_login', message_type = "danger", message = "wrong password"))
            return redirect(url_for('doctor_login', mesage_type = 'warning', message = f"{email} doesn't exist"))
        
    except Exception as e:
        db.rollback()
        logging.exception('Error in doctor_login')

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
                    session['username'] = f"{user.first_name} {user.last_name}"
                    session['role'] = 'patient'
                    session['last_active'] = datetime.now(timezone.utc).isoformat()
                    session.permanent = True
                    return resp

            return render_template('patient_login.html', error='Invalid credentials')

    except Exception:
        db.rollback()
        logging.exception('Error during patient login')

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


# @app.route('/admin/appointments')
# @admin_required
# def view_appointments():
#     """View all appointments with filter options."""
#     try:
#         status_filter = request.args.get('status')  # 'upcoming' or 'past'
#         today = datetime.now().date()

#         query = db.query(Appointment).join(Patient).join(Doctor)

#         if status_filter == 'upcoming':
#             query = query.filter(Appointment.appointment_date >= today)
#         elif status_filter == 'past':
#             query = query.filter(Appointment.appointment_date < today)

#         appointments = query.order_by(desc(Appointment.appointment_date)).all()

#         return render_template('view_appointments.html', 
#                              appointments=appointments,
#                              status_filter=status_filter)
#     except Exception as e:
#         logging.exception('Error loading appointments')
#         return render_template('view_appointments.html', 
#                              error='Error loading appointments')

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


