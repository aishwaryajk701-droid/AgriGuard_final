from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from app.schemas.field import FieldResponse
from app.schemas.analysis import CropRecommendationOut, FieldAnalysisResponse
from app.schemas.seed import SeedAnalysisResponse

class ActivityItem(BaseModel):
    id: int
    activity_type: str # "field_created", "satellite_analysis", "soil_analysis", "seed_analysis"
    title: str
    description: str
    timestamp: datetime
    field_id: Optional[int] = None
    field_name: Optional[str] = None
    image_url: Optional[str] = None
    status_badge: Optional[str] = None

class DashboardSummaryResponse(BaseModel):
    total_fields: int
    total_analyses: int
    total_seed_scans: int
    
    latest_field: Optional[FieldResponse] = None
    latest_analysis: Optional[FieldAnalysisResponse] = None
    
    # Quick highlights
    flood_status: Optional[str] = None
    flood_percentage: Optional[float] = None
    soil_condition: Optional[str] = None
    soil_recovery_status: Optional[str] = None
    recovery_days: Optional[str] = None
    
    latest_satellite_image_url: Optional[str] = None
    latest_soil_image_url: Optional[str] = None
    
    recommended_crops: List[CropRecommendationOut] = []
    latest_seed_analysis: Optional[SeedAnalysisResponse] = None
    
    recent_activities: List[ActivityItem] = []
