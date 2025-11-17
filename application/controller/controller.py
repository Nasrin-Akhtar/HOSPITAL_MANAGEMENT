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
            password= request.form.get('password')

            user = db.query(Admin).filter(Admin.email == email).first()

            if user : 
                if user.password == password:
                    resp = make_response(redirect(url_for('admin_dashboard')))
                    token = secrets.token_hex(16)
                    resp.set_cookie('auth_token', token, httponly=True, secure=True, samesite='Lax')  
                    session['user_id'] = user.id
                    session['username'] = user.username
                    session['role'] = "admin"
                    session['last_active'] = datetime.utcnow()
                    session.permanent = True
                    return resp

                else :
                    return redirect(url_for('admin_login', message_type = "danger", message = "wrong password"))
            return redirect(url_for('admin_login', message_type = "warning", message = f"{email} doesn't exist"))
    except Exception as e:
        db.rollback()
    message = request.args.get('message')
    message_type = request.args.get('message_type', 'info')
    return render_template("admin_login.html")#ssage = message, message_type = message_type)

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
                    session['last_active'] = datetime.utcnow()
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
                    session['last_active'] = datetime.utcnow()
                    session.permanent = True
                    return resp

            return render_template('patient_login.html', error='Invalid credentials')

    except Exception:
        db.rollback()
        logging.exception('Error during patient login')

    message = request.args.get('message')
    message_type = request.args.get('message_type', 'info')
    return render_template('patient_login.html', message=message, message_type=message_type)
    





