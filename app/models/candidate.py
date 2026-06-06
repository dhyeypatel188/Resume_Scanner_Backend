from sqlalchemy import Column, Integer, String, Float, JSON
from app.db.database import Base

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    role = Column(String, index=True, nullable=True)
    experience_years = Column(Float, default=0.0)
    education = Column(String, nullable=True)
    
    # Store parsed JSON arrays as strings or use SQLAlchemy JSON
    # If using SQLite for dev, JSON type works in modern SQLAlchemy
    skills = Column(JSON, default=list)
    certifications = Column(JSON, default=list)
    
    # Resume file path reference
    file_path = Column(String)
    
    # Text extracted from the resume
    raw_text = Column(String)
