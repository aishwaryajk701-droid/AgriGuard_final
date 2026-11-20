from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, field_validator

class FieldBase(BaseModel):
    name: str
    location_name: str
    latitude: float
    longitude: float
    boundary_geojson: Optional[Any] = None
    area_hectares: Optional[float] = 1.0

    @field_validator("latitude")
    def validate_lat(cls, v: float) -> float:
        if not (-90.0 <= v <= 90.0):
            raise ValueError("Latitude must be between -90 and 90")
        return v

    @field_validator("longitude")
    def validate_lon(cls, v: float) -> float:
        if not (-180.0 <= v <= 180.0):
            raise ValueError("Longitude must be between -180 and 180")
        return v

class FieldCreate(FieldBase):
    pass

class FieldUpdate(BaseModel):
    name: Optional[str] = None
    location_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    boundary_geojson: Optional[Any] = None
    area_hectares: Optional[float] = None

class FieldResponse(FieldBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    latest_analysis_status: Optional[str] = None
    latest_flood_status: Optional[str] = None

    class Config:
        from_attributes = True
