from sqlalchemy import Column, Integer, String, Float, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class CropRecommendation(Base):
    __tablename__ = "crop_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("field_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = Column(String(100), nullable=False)
    suitability_score = Column(Float, nullable=False)  # 0 to 100
    is_recommended = Column(Boolean, default=True)  # True = Recommended, False = Crops to Avoid
    reason = Column(Text, nullable=False)
    required_soil_condition = Column(Text, nullable=True)
    water_requirement = Column(String(100), nullable=True)
    recovery_compatibility = Column(Text, nullable=True)
    important_precautions = Column(Text, nullable=True)

    analysis = relationship("FieldAnalysis", back_populates="crop_recommendations")


class FertilizerRecommendation(Base):
    __tablename__ = "fertilizer_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("field_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(100), nullable=False)  # Fertilizer, Organic Manure, Compost, Soil Amendment
    why_needed = Column(Text, nullable=False)
    soil_problem_addressed = Column(Text, nullable=False)
    suggested_timing = Column(String(200), nullable=False)
    precautions = Column(Text, nullable=False)

    analysis = relationship("FieldAnalysis", back_populates="fertilizer_recommendations")


class DiseaseRisk(Base):
    __tablename__ = "disease_risks"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("field_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    disease_name = Column(String(200), nullable=False)
    pest_name = Column(String(200), nullable=True)
    risk_level = Column(String(50), nullable=False)  # Low, Medium, High, Severe
    reason = Column(Text, nullable=False)
    preventive_recommendation = Column(Text, nullable=False)

    analysis = relationship("FieldAnalysis", back_populates="disease_risks")
