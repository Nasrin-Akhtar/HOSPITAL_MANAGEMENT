import os 
from flask import Flask   
from _temp.config import LOG_FOLDER, SECRET_KEY
import logging 
from application.model.database import get_db, Base, engine
from application.model.models import Admin, Doctor, Patient, Department, Appointment, Treatment

from datetime import timedelta, datetime

Base.metadata.create_all(bind=engine)
db = get_db()

# ====================================
# creating admin for a new database 
# ====================================
existing_admin = db.query(Admin).filter(Admin.email =="admin1@gmail.com").first() 
if not existing_admin :
    new_user = Admin(
        username="Admin1",phone=7872817970, email="admin1@gmail.com",password="1234",
        created_at = datetime.now()
    )
    db.add(new_user)
    db.commit()

if not os.path.exists(LOG_FOLDER):
    os.makedirs(LOG_FOLDER)

log_file = os.path.join(LOG_FOLDER, 'app.log')
logging.basicConfig(
    filename = log_file, filemode = 'a', 
    format = '%(asctime)s - %(levelname)s - %(message)s',
    level = logging.INFO
)

app = None
def create_app() : 
    app = Flask(__name__, template_folder = 'templates') 
    app.secret_key = SECRET_KEY
    app.permanent_session_lifetime = timedelta(minutes=30)
    app.app_context().push()
    return app 

app = create_app()
from application.controller.controller import *


if __name__ == '__main__' : 
    app.run( debug = True)