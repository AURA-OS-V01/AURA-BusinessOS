import os
from datetime import datetime
from sqlalchemy import create_engine, Column, String, Float, Integer, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import hashlib

DB_FILE = "aura_production.db"
engine = create_engine(f"sqlite:///{DB_FILE}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

class UserDBModel(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)

class BusinessDBModel(Base):
    __tablename__ = "businesses"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    name = Column(String)
    industry = Column(String)
    location = Column(String)
    revenue = Column(Float)
    expenses = Column(Float)
    runway = Column(Float)

class ChatHistoryDBModel(Base):
    __tablename__ = "chat_history"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    business_id = Column(String, index=True)
    role = Column(String)
    content = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)

class CRMLeadDBModel(Base):
    __tablename__ = "crm_leads"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    business_id = Column(String, index=True)
    name = Column(String)
    email = Column(String)
    status = Column(String)
    value = Column(Float)

class InventoryDBModel(Base):
    __tablename__ = "inventory"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    business_id = Column(String, index=True)
    item_name = Column(String)
    quantity = Column(Integer)
    unit_price = Column(Float)

class HREmployeeDBModel(Base):
    __tablename__ = "hr_employees"
    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    business_id = Column(String, index=True)
    name = Column(String)
    role = Column(String)
    salary = Column(Float)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
