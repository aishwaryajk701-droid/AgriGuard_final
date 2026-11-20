from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class SeedAnalysis(Base):
    __tablename__ = "seed_analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    image_id = Column(Integer, ForeignKey("images.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    seed_crop_type = Column(String(100), nullable=False) # Rice, Wheat, Maize, Soybean, Chickpea/Gram, Mustard, General
    
    # Authenticity Outcome:
    # "Authentic / Genuine", "Potentially Non-Genuine / Impure", "Severely Defective / Adulterated"
    authenticity_status = Column(String(100), nullable=False)
    confidence_score = Column(Float, nullable=False)  # 0 to 100%
    physical_purity_score = Column(Float, nullable=False)  # 0 to 100%
    viability_index = Column(Float, nullable=False)  # Estimated germination viability index %
    
    defects_detected = Column(Text, nullable=False)  # JSON array of detected defect strings
    detections = Column(Text, nullable=True)
    morphological_features = Column(Text, nullable=False) # JSON dictionary of morphological computer-vision metrics
    recommendations = Column(Text, nullable=False) # Practical agronomic advice
    disclaimer = Column(Text, nullable=False) # Required limitation transparency note
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    owner = relationship("User", back_populates="seed_analyses")
    image = relationship("Image", back_populates="seed_analysis")
