from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class FieldAnalysis(Base):
    __tablename__ = "field_analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    field_id = Column(Integer, ForeignKey("fields.id", ondelete="CASCADE"), nullable=False, index=True)
    image_id = Column(Integer, ForeignKey("images.id", ondelete="SET NULL"), nullable=True)

    # Analysis Source: "satellite", "upload", "combined"
    analysis_type = Column(String(50), nullable=False)

    # Analysis Processing Status & Telemetry Metadata
    analysis_status = Column(String(50), nullable=True, default="SUCCESS")  # "SUCCESS", "PROCESSING_FAILED", "DATA_UNAVAILABLE"
    pixels_processed = Column(Integer, nullable=True, default=0)
    valid_analyzed_area_hectares = Column(Float, nullable=True)
    inundated_area_hectares = Column(Float, nullable=True)
    limitations = Column(Text, nullable=True)

    # Flood & Land Cover Parameters (Nullable to truthfully indicate failed or unavailable measurements)
    flood_status = Column(String(50), nullable=False)  # "None", "Mild Waterlogging", "Moderate Inundation", "Severe Flooding", "Completely Submerged", "Data Unavailable"
    flood_percentage = Column(Float, nullable=True, default=None)
    non_flooded_percentage = Column(Float, nullable=True, default=None)
    permanent_water_percentage = Column(Float, nullable=True, default=None)
    agricultural_land_percentage = Column(Float, nullable=True, default=None)
    built_up_percentage = Column(Float, nullable=True, default=None)

    # Soil Condition Parameters (with units)
    soil_moisture = Column(Float, nullable=True)  # Volumetric % or m³/m³
    soil_ph = Column(Float, nullable=True)        # pH scale 0-14
    nitrogen = Column(Float, nullable=True)       # cg/kg or kg/ha
    phosphorus = Column(Float, nullable=True)     # kg/ha
    potassium = Column(Float, nullable=True)      # kg/ha
    organic_matter = Column(Float, nullable=True) # %
    ec_salinity = Column(Float, nullable=True)    # dS/m (electrical conductivity)

    # Overall Soil Condition Classification
    # Healthy, Recovering, Moderately affected, Severely affected, Unsuitable for immediate cultivation
    soil_condition_category = Column(String(100), nullable=False)
    soil_condition_reasons = Column(Text, nullable=True)  # JSON array of reasons

    # Recovery / Waiting Period
    recovery_days_min = Column(Integer, default=0)
    recovery_days_max = Column(Integer, default=0)
    waiting_period_summary = Column(Text, nullable=True)
    pre_planting_checklist = Column(Text, nullable=True)  # JSON array

    # Drainage & Fertility Restoration
    drainage_recommendations = Column(Text, nullable=True)  # JSON array
    fertility_restoration = Column(Text, nullable=True)     # JSON array

    # Satellite & Data Transparency
    satellite_metadata_json = Column(Text, nullable=True)   # JSON: STAC item, platform, acquisition date, cloud cover
    before_flood_comparison_json = Column(Text, nullable=True) # JSON: historical comparison if available
    data_transparency_json = Column(Text, nullable=False)   # JSON dictionary specifying provenance of every field

    # Complete analysis payload (JSON column type) for caching full results
    analysis_payload = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    owner = relationship("User", back_populates="analyses")
    field = relationship("Field", back_populates="analyses")
    image = relationship("Image", back_populates="analyses")
    crop_recommendations = relationship("CropRecommendation", back_populates="analysis", cascade="all, delete-orphan")
    fertilizer_recommendations = relationship("FertilizerRecommendation", back_populates="analysis", cascade="all, delete-orphan")
    disease_risks = relationship("DiseaseRisk", back_populates="analysis", cascade="all, delete-orphan")


# Alias expected by task / external integrations
FieldAnalysisModel = FieldAnalysis
