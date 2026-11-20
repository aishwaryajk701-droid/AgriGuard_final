from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Field(Base):
    __tablename__ = "fields"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    location_name = Column(String(255), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    boundary_geojson = Column(Text, nullable=True)  # GeoJSON string for polygon coordinates
    area_hectares = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="fields")
    images = relationship("Image", back_populates="field", cascade="all, delete-orphan")
    analyses = relationship("FieldAnalysis", back_populates="field", cascade="all, delete-orphan")
    risk_profiles = relationship("FieldRisk", back_populates="field", cascade="all, delete-orphan")
    damage_assessments = relationship("DamageAssessment", back_populates="field", cascade="all, delete-orphan")
    damage_reports = relationship("FarmerDamageReport", back_populates="field", cascade="all, delete-orphan")
    evidence_items = relationship("DisasterEvidenceItem", back_populates="field", cascade="all, delete-orphan")
    alert_logs = relationship("DisasterAlertLog", back_populates="field", cascade="all, delete-orphan")
