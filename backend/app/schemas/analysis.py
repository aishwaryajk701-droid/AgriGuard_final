from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

class CropRecommendationOut(BaseModel):
    id: Optional[int] = None
    crop_name: str
    suitability_score: float
    is_recommended: bool
    reason: str
    required_soil_condition: Optional[str] = None
    water_requirement: Optional[str] = None
    recovery_compatibility: Optional[str] = None
    important_precautions: Optional[str] = None
    expected_growing_conditions: Optional[str] = None
    confidence_level: Optional[str] = "High"  # "High", "Moderate (Pedotransfer)", "Provisional / Low Telemetry"
    evaluation_basis: Optional[str] = "Measured / Modeled Telemetry"
    regional_suitability_status: Optional[str] = "Verified / Universal Restorative"

    class Config:
        from_attributes = True

class FertilizerRecommendationOut(BaseModel):
    id: Optional[int] = None
    title: str
    category: str
    why_needed: str
    soil_problem_addressed: str
    suggested_timing: str
    precautions: str

    class Config:
        from_attributes = True

class DiseaseRiskOut(BaseModel):
    id: Optional[int] = None
    disease_name: str
    pest_name: Optional[str] = None
    risk_level: str
    reason: str
    preventive_recommendation: str

    class Config:
        from_attributes = True

class SatelliteAnalysisRequest(BaseModel):
    field_id: int
    compare_historical: Optional[bool] = True
    days_back: Optional[int] = 30
    target_date: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None

class FieldAnalysisResponse(BaseModel):
    id: int
    user_id: int
    field_id: int
    image_id: Optional[int] = None
    analysis_type: str
    
    # Flood & Land Cover (Nullable for failed or unavailable measurements)
    flood_status: str
    flood_percentage: Optional[float] = None
    non_flooded_percentage: Optional[float] = None
    permanent_water_percentage: Optional[float] = None
    agricultural_land_percentage: Optional[float] = None
    built_up_percentage: Optional[float] = None

    # Genuine SAR Telemetry & Inundation Measurements
    analysis_status: Optional[str] = "SUCCESS"
    status_code: Optional[str] = None
    status_message: Optional[str] = None
    pixels_processed: Optional[int] = 0
    valid_analyzed_area_hectares: Optional[float] = None
    inundated_area_hectares: Optional[float] = None
    limitations: Optional[str] = None
    
    # Soil Chemical & Moisture Parameters
    soil_moisture: Optional[float] = None
    soil_ph: Optional[float] = None
    nitrogen: Optional[float] = None
    phosphorus: Optional[float] = None
    potassium: Optional[float] = None
    organic_matter: Optional[float] = None
    ec_salinity: Optional[float] = None
    
    # Soil Condition & Rationale
    soil_condition_category: str
    soil_condition_reasons: Optional[List[str]] = None
    
    # Recovery
    recovery_days_min: int
    recovery_days_max: int
    waiting_period_summary: Optional[str] = None
    pre_planting_checklist: Optional[List[str]] = None
    
    # Practical Guides
    drainage_recommendations: Optional[List[str]] = None
    fertility_restoration: Optional[List[str]] = None
    
    # Provenance & Transparency
    data_transparency: Dict[str, Any]
    satellite_metadata: Optional[Dict[str, Any]] = None
    before_flood_comparison: Optional[Dict[str, Any]] = None
    
    # Associated Recommendations
    recommended_crops: List[CropRecommendationOut] = []
    crops_to_avoid: List[CropRecommendationOut] = []
    fertilizers: List[FertilizerRecommendationOut] = []
    disease_risks: List[DiseaseRiskOut] = []
    
    # Complete analysis payload (cached JSON)
    analysis_payload: Optional[Dict[str, Any]] = None
    
    # Image Details
    image_url: Optional[str] = None
    
    created_at: datetime

    class Config:
        from_attributes = True


class LandAnalysisRequest(BaseModel):
    latitude: float
    longitude: float
    location_name: Optional[str] = None
    area_hectares: Optional[float] = 1.0
    boundary_geojson: Optional[Any] = None
    field_id: Optional[int] = None
    field_name: Optional[str] = None
    save_to_field: Optional[bool] = False
    is_building: Optional[bool] = False
    season: Optional[str] = None
    region_or_state: Optional[str] = None
    live_sar_flood_percentage: Optional[float] = None
    live_smap_soil_moisture_m3_m3: Optional[float] = None
    live_anomaly_triggers: Optional[Dict[str, Any]] = None
    resolved_soil_properties: Optional[Dict[str, Any]] = None


class NutrientItem(BaseModel):
    name: str
    symbol: str
    value: Optional[float] = None
    unit: str
    percentage: Optional[float] = None
    rating: str  # "Low", "Moderate", "Optimal", "High", "Critical"
    interpretation: str
    data_source: str


class LandAnalysisResponse(BaseModel):
    soil_data_available: bool = True
    message: Optional[str] = None
    latitude: float
    longitude: float
    location_name: str
    area_hectares: float
    boundary_geojson: Optional[Any] = None
    soil_condition_category: str
    soil_condition_reasons: List[str] = []
    
    # Land & Structure Classification
    is_building: bool = False
    land_category: str = "Agricultural Farmland / Open Soil"
    building_type: Optional[str] = None
    can_cultivate: bool = True
    warning_message: Optional[str] = None
    
    # Major chemical/nutrient components with values & percentages
    nutrients: Dict[str, NutrientItem]
    
    # Crop Recommendations
    recommended_crops: List[CropRecommendationOut] = []
    crops_to_avoid: List[CropRecommendationOut] = []
    fertilizers: List[FertilizerRecommendationOut] = []
    disease_risks: List[DiseaseRiskOut] = []
    catalog_scope_disclosure: Optional[str] = (
        "Specialized Post-Flood & Restorative Cropping Catalog (10 Crops). "
        "Not a comprehensive all-India crop catalog. Major regional staples (Wheat, Cotton, Sugarcane) are not modeled."
    )
    evaluation_metadata: Optional[Dict[str, Any]] = None
    
    recovery_days_min: int = 0
    recovery_days_max: int = 0
    waiting_period_summary: Optional[str] = None
    data_transparency: Dict[str, Any] = {}
    
    analysis_id: Optional[int] = None
    field_id: Optional[int] = None
    created_at: Optional[datetime] = None
