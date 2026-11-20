from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

class IndividualSeed(BaseModel):
    id: int
    verdict: str  # "CONFORMING", "ANOMALY", "REAL", or "FAKE"
    is_genuine: Optional[bool] = None
    defect_type: str
    confidence: float
    aspect_ratio: float
    solidity: float
    circularity: float
    bounding_box: List[int]  # [x, y, w, h]
    color: str  # "green" or "red"

class ReferenceGuide(BaseModel):
    crop: str
    real_title: str
    real_description: str
    real_hallmarks: List[str]
    fake_title: str
    fake_description: str
    fake_warning_signs: List[str]

class SeedAnalysisResponse(BaseModel):
    id: int
    user_id: int
    image_id: int
    seed_crop_type: str
    
    authenticity_status: str
    verdict: Optional[str] = "INCONCLUSIVE"
    is_genuine: Optional[bool] = None
    confidence_score: Optional[float] = None
    physical_purity_score: float
    viability_index: float

    # Image suitability & non-seed pre-screening metadata
    image_suitability: Optional[str] = None
    is_valid_seed_image: Optional[bool] = None
    is_rejected: Optional[bool] = None
    is_mixed_image: Optional[bool] = None
    unrelated_objects_count: Optional[int] = 0
    rejection_reason: Optional[str] = None
    
    # Per-seed breakdown
    real_seeds_count: Optional[int] = 0
    fake_seeds_count: Optional[int] = 0
    total_seeds_count: Optional[int] = 0
    individual_seeds: Optional[List[IndividualSeed]] = []
    
    # Annotated Visual Imagery
    annotated_image_url: Optional[str] = None
    annotated_image_base64: Optional[str] = None
    
    # Official Reference Guide Comparison
    reference_comparison: Optional[ReferenceGuide] = None
    
    # Specific Symptoms, Fake Components (e.g. Plastic/Dye), and Nutritional Profile (Proteins/Carbohydrates)
    symptoms_detected: Optional[List[str]] = []
    fake_components: Optional[Dict[str, Any]] = None
    nutritional_profile: Optional[Dict[str, Any]] = None
    
    defects_detected: List[str]
    morphological_features: Dict[str, Any]
    recommendations: str
    disclaimer: str
    
    # Model & Laboratory Distinction Metadata
    model_prediction: Optional[str] = None
    model_confidence_score: Optional[float] = None
    optical_seed_count: Optional[int] = None
    estimated_physical_purity_percent: Optional[float] = None
    is_laboratory_certified: Optional[bool] = False
    laboratory_certification_disclaimer: Optional[str] = None

    physical_condition_assessment: Optional[Dict[str, Any]] = None
    quality_assessment: Optional[Dict[str, Any]] = None
    authenticity_model: Optional[Dict[str, Any]] = None
    diagnostic_rationale: Optional[str] = None

    image_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
