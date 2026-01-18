# Hospital Management System
A project for IITM MAD-1

# HOSPITIUM – Hospital Management System

HOSPITIUM is a Flask-based web application designed to streamline hospital operations by connecting Admins, Doctors, and Patients on a single platform.
It enables efficient management of appointments, patient records, doctor availability, and treatment history with role-based access and dynamic updates.

---

## 🌟 Features
·	Admin and doctor login.
·	Patient registration and login.
·	Admin can add and remove doctor.
·	Admin can view appointments.
·	Admin can check doctor, patient, appointment counts, appointment status, patient age distribution.
·	Doctor can manage availability, complete or cancel appointment, add treatments.
·	Patient can update profile.
·	Patient can search for doctor, book appointment, cancel or reschedule appointments, view treatment details.


## 📁 Project Structure

```
├── application/
│   ├── models/
|   |   |──database.py
|   |   |──models.py          # SQLAlchemy models (DOCTOR, PATIENT, APPOINTMENT.....)
│   ├── controller/
|       |──controller.py           # Flask routes and views  
|── static/                 # plots and images
|── templates/              # HTML Templates
├── config.py               # Configuration variables
├── requirements.txt        # Python dependencies
└── main.py                  # Entry point to run the app
```

---

## 🚀 Getting Started

### Installation

```bash
git clone https://github.com/22f3002356/HOSPITAL_MANAGEMENT.git
cd HOSPITAL_MANAGEMENT
python -m venv venv
source  venv\Scripts\activate # On Windows use `venv\Scripts\activate`
pip install -r requirements.txt
```

### Run the App

```bash
python main.py
```

Visit `http://127.0.0.1:5000` in your browser.

---

## 🛠 Tech Stack

* **Backend:** Python, Flask, SQLAlchemy
* **Frontend:** Bootstrap 5, HTML5, CSS, Jinja2
* **Database:** SQLite 
* **Deployment:** Render 

---# HOSPITAL_MANAGEMENT
