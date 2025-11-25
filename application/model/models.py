from sqlalchemy import (
    Column, String, Integer, DateTime, ForeignKey, Numeric, Boolean, Text, Date, Time, Enum as SQLEnum
)
from sqlalchemy.orm import relationship
from datetime import datetime
from application.model.database import Base
import enum



class AppointmentStatus(enum.Enum):
    """Enum for appointment status"""
    BOOKED = "Booked"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


class Admin(Base):
    __tablename__ ='admins'

    id = Column(Integer, primary_key = True, autoincrement = True)
    username = Column(String(80), nullable = False, unique = True, index = True)
    password = Column(String(255), nullable =False)
    email = Column(String,nullable = False,unique =True, index=True )
    phone = Column(String, nullable =False)
    created_at = Column(DateTime, default = datetime.utcnow)

class Doctor(Base):
    __tablename__ = 'doctors'

    id = Column(Integer, primary_key = True, autoincrement =True )
    first_name = Column(String(60), nullable = False)
    last_name = Column(String(200), nullable = False)
    email = Column(String(255), nullable = False, unique = True, index = True)
    phone = Column(String(21), nullable = False, unique = True)
    password = Column(String(255), nullable = False)
    fees = Column(Integer, nullable= False)

    specialization = Column(String(120), nullable=False, index=True)
    registration_no = Column(String(64), nullable=False, unique=True)
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    department = relationship("Department", back_populates="doctors")
    appointments = relationship("Appointment", back_populates="doctors",cascade="all, delete-orphan")
    treatments = relationship("Treatment", back_populates="doctors",cascade="all, delete-orphan")
    # Availability entries for next days
    availabilities = relationship("DoctorAvailability", back_populates="doctor", cascade="all, delete-orphan")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key =  True, autoincrement = True)
    first_name = Column(String(80), nullable=False)
    last_name = Column(String(80), nullable=False)
    email = Column(String(120), nullable=False, unique=True, index=True)
    phone = Column(String(20), nullable=False, unique=True)
    password = Column(String(255), nullable=False)
    age = Column(Integer, nullable = False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = relationship("Appointment", back_populates="patient",cascade="all, delete-orphan")
    treatments = relationship("Treatment", back_populates="patient",cascade="all, delete-orphan")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(120), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    doctors = relationship("Doctor", back_populates="department")

   


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(Integer, ForeignKey('patients.id'), nullable=False)
    doctor_id = Column(Integer, ForeignKey('doctors.id'), nullable=False)
    appointment_date = Column(Date, nullable=False, index=True)
    appointment_time = Column(Time, nullable=False)
    status = Column(SQLEnum(AppointmentStatus), default=AppointmentStatus.BOOKED, nullable=False, index=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    cancelled_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="appointments")
    doctors= relationship("Doctor", back_populates="appointments")
    treatments= relationship("Treatment", back_populates="appointments",uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Appointment(id={self.id}, patient_id={self.patient_id}, doctor_id={self.doctor_id}, date={self.appointment_date}, status={self.status.value})>"


class Treatment(Base):
    __tablename__ = "treatments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    appointment_id = Column(Integer, ForeignKey('appointments.id'), nullable=False, unique=True)
    patient_id = Column(Integer, ForeignKey('patients.id'), nullable=False)
    doctor_id = Column(Integer, ForeignKey('doctors.id'), nullable=False)
    diagnosis = Column(Text, nullable=False)
    prescription = Column(Text, nullable=True)
    follow_up_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    appointments= relationship("Appointment", back_populates="treatments")
    patient = relationship("Patient", back_populates="treatments")
    doctors= relationship("Doctor", back_populates="treatments")

    def __repr__(self):
        return f"<Treatment(id={self.id}, appointment_id={self.appointment_id}, diagnosis={self.diagnosis[:50]}...)>"


class DoctorAvailability(Base):
    __tablename__ = "doctor_availabilities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    doctor_id = Column(Integer, ForeignKey('doctors.id'), nullable=False)
    date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=True)
    end_time = Column(Time, nullable=True)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    doctor = relationship("Doctor", back_populates="availabilities")

    
















