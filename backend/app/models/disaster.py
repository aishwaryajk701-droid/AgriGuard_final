from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class DisasterEvent(Base):
    __tablename__ = "disaster_events"

    id = Column(Integer, primary_key=True, index=True)
    disaster_type = Column(String(50), nullable=False, index=True)  # Flood, Earthquake, Volcano, Extreme Rainfall, Landslide, Drought
    title = Column(String(255), nullable=False)
    severity = Column(String(50), nullable=False)  # LOW, MODERATE, HIGH, SEVERE
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location_name = Column(String(255), nullable=False)
    magnitude = Column(Float, nullable=True)  # Richter magnitude for earthquakes
    depth_km = Column(Float, nullable=True)    # Depth in km for earthquakes
    alert_status = Column(String(50), default="ACTIVE") # ACTIVE, WATCH, ADVISORY, PAST, HISTORICAL_BASELINE
    source = Column(String(100), nullable=False)  # USGS, IMD, Sentinel-2 STAC, etc.
    source_url = Column(String(255), nullable=True)
    event_id = Column(String(100), nullable=True)
    event_date = Column(String(50), nullable=True)
    is_official = Column(Boolean, default=False)
    is_historical_reference = Column(Boolean, default=False)
    is_demo = Column(Boolean, default=False)
    affected_radius_km = Column(Float, default=25.0)
    summary = Column(Text, nullable=False)
    recommended_actions = Column(Text, nullable=True)  # JSON array string
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

class FieldRisk(Base):
    __tablename__ = "field_risks"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True)
    flood_risk_score = Column(Float, default=15.0)       # 0-100%
    earthquake_exposure_score = Column(Float, default=10.0) # 0-100%
    volcanic_exposure_score = Column(Float, default=2.0)    # 0-100%
    extreme_rainfall_score = Column(Float, default=20.0)    # 0-100%
    drought_risk_score = Column(Float, default=10.0)        # 0-100%
    overall_risk_category = Column(String(50), default="LOW") # LOW, MODERATE, HIGH, SEVERE
    recovery_score = Column(Float, default=85.0)        # 0-100 (Field Recovery Score)
    assessment_type = Column(String(100), default="AI Risk Assessment")
    last_updated = Column(DateTime, default=datetime.utcnow)

    # Relationships
    field = relationship("Field", back_populates="risk_profiles")

class DamageAssessment(Base):
    __tablename__ = "damage_assessments"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True)
    disaster_event_id = Column(Integer, ForeignKey("disaster_events.id", ondelete="SET NULL"), nullable=True)
    disaster_type = Column(String(50), nullable=False) # Flood, Earthquake, Volcano, etc.
    affected_area_percentage = Column(Float, default=0.0)
    crop_damage_level = Column(String(50), default="LOW") # NONE, LOW, MODERATE, HIGH, SEVERE
    crop_damage_percentage = Column(Float, default=0.0)
    soil_damage_level = Column(String(50), default="MILD") # MILD, MODERATE, SEVERE
    waterlogging_status = Column(String(50), default="NONE") # NONE, DETECTED, SEVERE
    vegetation_loss_percentage = Column(Float, default=0.0)
    infrastructure_damage_json = Column(Text, nullable=True) # JSON details of irrigation, borewells, roads, etc.
    recovery_score = Column(Float, default=70.0) # 0-100
    estimated_recovery_days = Column(Integer, default=14)
    recovery_plan_json = Column(Text, nullable=True) # 4 Phase AI Recovery Plan
    is_demo_data = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    field = relationship("Field", back_populates="damage_assessments")
    disaster_event = relationship("DisasterEvent", backref="assessments")

class FarmerDamageReport(Base):
    __tablename__ = "farmer_damage_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True)
    application_reference = Column(String(100), unique=True, index=True, nullable=True)
    disaster_type = Column(String(50), nullable=False)
    damage_categories_json = Column(Text, nullable=False) # JSON array of selected categories
    description = Column(Text, nullable=False)
    photo_url = Column(String(500), nullable=True)
    status = Column(String(50), default="PENDING") # PENDING, APPROVED, REJECTED
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    admin_notes = Column(Text, nullable=True)
    audit_history_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", foreign_keys=[user_id], backref="damage_reports")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    field = relationship("Field", back_populates="damage_reports")

class GovernmentScheme(Base):
    __tablename__ = "government_schemes"

    id = Column(Integer, primary_key=True, index=True)
    scheme_code = Column(String(50), unique=True, nullable=False, index=True) # PMFBY, SDRF, NDRF, SOIL_HEALTH_CARD, KCC, PM_KISAN, PMKSY, PMSBY, AP_YSR_FREE_INSURANCE, etc.
    scheme_name = Column(String(255), nullable=False)
    scope = Column(String(50), nullable=True, default="CENTRAL") # CENTRAL, STATE, UT
    state = Column(String(100), nullable=True, default="All India (Central Scheme)")
    category = Column(String(100), nullable=False) # Crop Insurance, Disaster Relief, Soil Testing, Credit, Irrigation, Accident
    description = Column(Text, nullable=False)
    why_relevant = Column(Text, nullable=False)
    eligibility_notes = Column(Text, nullable=False)
    claim_guidance = Column(Text, nullable=False)
    required_evidence_json = Column(Text, nullable=False) # JSON array of docs required
    official_portal_url = Column(String(500), nullable=False)
    disclaimer = Column(Text, nullable=False)
    helpline = Column(String(100), nullable=True)
    applicable_anomalies_json = Column(Text, nullable=True) # JSON array of natural anomalies
    applicable_states_json = Column(Text, nullable=True) # JSON array of applicable states
    eligible_land_types_json = Column(Text, nullable=True) # JSON array of landholder criteria
    eligible_crops_json = Column(Text, nullable=True) # JSON array of eligible crops
    verified_source = Column(String(500), nullable=True)
    source_status = Column(String(100), nullable=True, default="VERIFIED_OFFICIAL_PORTAL")

class DisasterEvidenceItem(Base):
    __tablename__ = "disaster_evidence_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True)
    disaster_type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    evidence_type = Column(String(50), nullable=False) # satellite_before, satellite_during, satellite_current, farmer_photo, lab_report
    file_url = Column(String(500), nullable=False)
    notes = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User", backref="evidence_items")
    field = relationship("Field", back_populates="evidence_items")

class DisasterAlertLog(Base):
    __tablename__ = "disaster_alert_logs"

    id = Column(Integer, primary_key=True, index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    disaster_type = Column(String(50), nullable=False)
    risk_level = Column(String(50), nullable=False)
    affected_area_ha = Column(Float, nullable=True)
    affected_percentage = Column(Float, nullable=True)
    source = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False)  # SENT, FAILED, PENDING
    recipient_email = Column(String(255), nullable=False)
    email_subject = Column(String(255), nullable=False)
    message_body = Column(Text, nullable=False)
    error_message = Column(Text, nullable=True)
    triggered_by = Column(String(50), default="SYSTEM")  # SYSTEM, ADMIN
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    field = relationship("Field", back_populates="alert_logs")
    user = relationship("User", backref="disaster_alert_logs")

class SchemeApplication(Base):
    __tablename__ = "scheme_applications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="SET NULL"), nullable=True, index=True)
    scheme_code = Column(String(50), nullable=False, index=True)
    scheme_name = Column(String(255), nullable=False)
    application_reference = Column(String(100), unique=True, index=True, nullable=False)
    applicant_name = Column(String(255), nullable=False)
    applicant_email = Column(String(255), nullable=False)
    applicant_phone = Column(String(50), nullable=True)
    disaster_type = Column(String(50), nullable=True)
    claim_amount_inr = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    documents_json = Column(Text, default="[]")
    status = Column(String(50), default="SUBMITTED")  # SUBMITTED, UNDER_REVIEW, DOCUMENTS_REQUESTED, APPROVED, REJECTED
    admin_notes = Column(Text, nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", foreign_keys=[user_id], backref="scheme_applications")
    field = relationship("Field", foreign_keys=[field_id], backref="scheme_applications")
    reviewer = relationship("User", foreign_keys=[reviewer_id])

class EarthquakeEvent(Base):
    __tablename__ = "earthquake_events"
    id = Column(Integer, primary_key=True, index=True)
    magnitude = Column(Float, nullable=False)
    depth = Column(Float, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    timestamp = Column(DateTime, nullable=False)
    impact_radius_km = Column(Float, default=50.0)