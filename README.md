# Hospital Management System
A project for IITM MAD-1

# HOSPITIUM – Hospital Management System

HOSPITIUM is a Flask-based web application designed to streamline hospital operations by connecting Admins, Doctors, and Patients on a single platform.
It enables efficient management of appointments, patient records, doctor availability, and treatment history with role-based access and dynamic updates.

---

## 🌟 Features
WILL ADD

## 📁 Project Structure

```
├── app/
│   ├── templates/          # HTML templates (Jinja2)
│   ├── static/             # Static files (CSS, JS, Images)
│   ├── models.py           # SQLAlchemy models (DOCTOR, PATIENT, APPOINTMENT)
│   ├── routes.py           # Flask routes and views
│   ├── forms.py            # WTForms 
│   └── __init__.py         # App factory
├── config.py               # Configuration variables
├── requirements.txt        # Python dependencies
└── main.py                  # Entry point to run the app
```

---

## 🚀 Getting Started

### Installation

```bash
git clone https://github.com/yourusername/HOSPITAL_MANAGEMENT.git
cd HOSPITAL_MANAGEMENT
python -m venv venv
source venv/bin/activate  # On Windows use `venv\Scripts\activate`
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
* **Frontend:** Bootstrap 5, HTML5, Jinja2
* **Database:** SQLite 
* **Deployment:** Render 

---

## 📸 Screenshots

| Reservation View                         | Historical Bookings                         |
| ---------------------------------------- | ------------------------------------------- |
| ![UI1](static/screenshots/card_view.png) | ![UI2](static/screenshots/history_view.png) |

---
