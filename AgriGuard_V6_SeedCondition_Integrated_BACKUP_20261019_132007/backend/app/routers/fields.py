from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.analysis import FieldAnalysis
from app.schemas.field import FieldCreate, FieldUpdate, FieldResponse
from app.services.auth_service import get_current_user, get_optional_current_user
from app.services.geo_utils import validate_field_polygon_area

router = APIRouter(prefix="/fields", tags=["Fields"])

@router.post("", response_model=FieldResponse, status_code=status.HTTP_201_CREATED)
def create_field(
    field_in: FieldCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Validate boundary polygon area consistency if provided
    if field_in.boundary_geojson:
        is_valid, poly_ha, err = validate_field_polygon_area(
            declared_ha=field_in.area_hectares,
            boundary_geojson=field_in.boundary_geojson
        )
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=err
            )

    field = Field(
        user_id=current_user.id,
        name=field_in.name,
        location_name=field_in.location_name,
        latitude=field_in.latitude,
        longitude=field_in.longitude,
        boundary_geojson=field_in.boundary_geojson,
        area_hectares=field_in.area_hectares or 1.0
    )
    db.add(field)
    db.commit()
    db.refresh(field)
    return FieldResponse.model_validate(field)

@router.get("", response_model=List[FieldResponse])
def get_user_fields(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    fields = db.query(Field).filter(Field.user_id == current_user.id).order_by(Field.created_at.desc()).all()
    
    # Enrich with latest analysis status
    results = []
    for f in fields:
        resp = FieldResponse.model_validate(f)
        latest_analysis = (
            db.query(FieldAnalysis)
            .filter(FieldAnalysis.field_id == f.id)
            .order_by(FieldAnalysis.created_at.desc())
            .first()
        )
        if latest_analysis:
            resp.latest_analysis_status = latest_analysis.soil_condition_category
            resp.latest_flood_status = latest_analysis.flood_status
        results.append(resp)
    return results

import re

BUILDING_CLASSES = {
    "building", "amenity", "office", "shop", "tourism", "historic",
    "healthcare", "commercial", "industrial", "craft", "club"
}

BUILDING_TYPES = {
    "house", "apartments", "residential", "detached", "semidetached_house", "terrace",
    "dormitory", "hotel", "motel", "commercial", "office", "industrial", "retail",
    "school", "hospital", "clinic", "college", "university", "kindergarten",
    "mall", "supermarket", "bank", "restaurant", "fast_food", "cafe",
    "place_of_worship", "temple", "church", "mosque", "civic", "warehouse",
    "government", "flats", "bungalow", "villa", "stadium", "sports_hall",
    "factory", "workshop", "kiosk", "convenience", "police", "post_office",
    "fire_station", "townhall", "community_centre", "museum", "theatre", "cinema"
}

BUILDING_ADDRESS_KEYS = {
    "house_number", "building", "house_name", "apartments", "flats",
    "hotel", "office", "shop", "school", "hospital", "commercial", "industrial"
}

BUILDING_KEYWORDS = [
    "building", "house", "apartment", "apartments", "flat", "flats", "tower", "towers",
    "residence", "residency", "villa", "bungalow", "mall", "plaza", "office",
    "hospital", "clinic", "school", "college", "university", "hotel", "lodge",
    "motel", "shop", "store", "showroom", "factory", "godown", "warehouse",
    "temple", "church", "mosque", "complex", "mansion", "bhavan", "nilayam", "court",
    "hostel", "hall"
]

AGRI_WORDS = [
    "farmland", "farm", "paddy", "basin", "alluvial", "loam", "crop", "crops",
    "orchard", "agriculture", "agricultural", "plantation", "field", "soil",
    "allotments", "meadow", "grassland", "arable", "vineyard"
]

def classify_osm_location(data: dict, hint: str = "") -> dict:
    cls = (data.get("class") or "").lower()
    typ = (data.get("type") or "").lower()
    addr_type = (data.get("addresstype") or "").lower()
    addr = data.get("address") or {}
    name = (data.get("name") or "").lower()
    display_name = (data.get("display_name") or "").lower()
    full_text = f"{hint} {name} {display_name}".lower()

    # Priority 1: Clear agricultural indicators
    if (
        any(re.search(r'\b' + re.escape(w) + r'\b', full_text) for w in AGRI_WORDS)
        or (cls == "landuse" and typ in ["farmland", "farm", "orchard", "allotments", "meadow", "plant_nursery", "vineyard"])
        or ("farmland" in addr or "farm" in addr or "allotments" in addr)
    ):
        return {
            "is_building": False,
            "land_category": "Agricultural Farmland / Open Soil",
            "building_type": None,
            "can_cultivate": True,
            "warning_message": None
        }

    # Priority 2: Building classes, types, address keys, and building keywords
    is_b = False
    b_desc = "Building Structure"

    if cls in BUILDING_CLASSES and typ not in ["park", "nature_reserve", "pitch", "garden"]:
        is_b = True
        b_desc = f"{cls.capitalize()} ({typ})"
    elif typ in BUILDING_TYPES:
        is_b = True
        b_desc = typ.capitalize()
    elif addr_type in {"building", "house", "amenity", "office", "shop", "tourism", "healthcare", "commercial", "industrial", "apartments"}:
        is_b = True
        b_desc = addr_type.capitalize()
    else:
        for k in BUILDING_ADDRESS_KEYS:
            if k in addr:
                is_b = True
                b_desc = f"{k.capitalize()}: {addr[k]}"
                break
        if not is_b:
            for bw in BUILDING_KEYWORDS:
                if re.search(r'\b' + re.escape(bw) + r'\b', full_text):
                    is_b = True
                    b_desc = f"Built structure ({bw})"
                    break

    if is_b:
        return {
            "is_building": True,
            "land_category": "Building / Built-up Structure",
            "building_type": b_desc,
            "can_cultivate": False,
            "warning_message": "This is a building / built-up structure. We cannot grow crops here. Please choose agricultural land or an open field only."
        }

    return {
        "is_building": False,
        "land_category": "Agricultural Farmland / Open Soil",
        "building_type": None,
        "can_cultivate": True,
        "warning_message": None
    }


@router.get("/detect-location")
def detect_location_from_coords(
    lat: float,
    lon: float,
    hint: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """
    Detect location, address, building/land classification, and agro-geographic details for given coordinates automatically.
    """
    import requests
    location_name = f"Farmland ({lat:.4f}°, {lon:.4f}°)"
    display_name = f"Coordinates {lat:.5f}, {lon:.5f}"
    classification = {
        "is_building": False,
        "land_category": "Agricultural Farmland / Open Soil",
        "building_type": None,
        "can_cultivate": True,
        "warning_message": None
    }
    
    try:
        url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}&zoom=18&addressdetails=1&extratags=1"
        headers = {"User-Agent": "AgriGuard/1.0 (agro-intelligence@agriguard.in)"}
        res = requests.get(url, headers=headers, timeout=5)
        if res.status_code == 200:
            data = res.json()
            display_name = data.get("display_name", display_name)
            addr = data.get("address", {})
            parts = []
            for k in ["building", "amenity", "village", "suburb", "town", "city", "county", "state_district", "state"]:
                if k in addr and addr[k] not in parts:
                    parts.append(addr[k])
            if parts:
                location_name = ", ".join(parts[:3])
            elif "name" in data and data["name"]:
                location_name = data["name"]
            
            classification = classify_osm_location(data, hint or "")
    except Exception:
        pass

    return {
        "latitude": lat,
        "longitude": lon,
        "location_name": location_name,
        "display_name": display_name,
        "land_category": classification["land_category"],
        "is_building": classification["is_building"],
        "building_type": classification["building_type"],
        "can_cultivate": classification["can_cultivate"],
        "warning_message": classification["warning_message"],
        "satellite_coverage": "Sentinel-2 Multi-Spectral Coverage Available"
    }

@router.get("/search-location")
def search_location(
    q: str,
    current_user: Optional[User] = Depends(get_optional_current_user)
):
    """
    Search for exact locations by address, town, village, district, or coordinates.
    Returns matched locations with latitude, longitude, and formatted name.
    """
    import requests
    query_str = q.strip()
    if not query_str:
        return []

    # Check if query is raw coordinates e.g. "16.5062, 80.6480"
    coord_match = re.match(r"^([-+]?\d{1,2}(?:\.\d+)?)[,\s]+([-+]?\d{1,3}(?:\.\d+)?)$", query_str)
    if coord_match:
        try:
            lat = float(coord_match.group(1))
            lon = float(coord_match.group(2))
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                return [{
                    "display_name": f"Coordinates ({lat:.5f}, {lon:.5f})",
                    "location_name": f"Plot at {lat:.4f}°, {lon:.4f}°",
                    "lat": lat,
                    "lon": lon,
                    "is_building": False,
                    "land_category": "Agricultural Farmland / Open Soil",
                    "can_cultivate": True,
                    "warning_message": None
                }]
        except Exception:
            pass

    # Search via Nominatim OpenStreetMap Geocoding API
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": query_str,
            "format": "json",
            "addressdetails": 1,
            "extratags": 1,
            "limit": 6
        }
        headers = {"User-Agent": "AgriGuard/1.0 (agro-intelligence@agriguard.in)"}
        res = requests.get(url, params=params, headers=headers, timeout=5)
        if res.status_code == 200:
            results = []
            for item in res.json():
                try:
                    lat = float(item["lat"])
                    lon = float(item["lon"])
                    display = item.get("display_name", "")
                    addr = item.get("address", {})
                    short_parts = []
                    for k in ["building", "amenity", "village", "suburb", "town", "city", "county", "state_district", "state"]:
                        if k in addr and addr[k] not in short_parts:
                            short_parts.append(addr[k])
                    short_name = ", ".join(short_parts[:3]) if short_parts else (item.get("name") or display.split(",")[0])
                    
                    classification = classify_osm_location(item, query_str)

                    results.append({
                        "display_name": display,
                        "location_name": short_name,
                        "lat": lat,
                        "lon": lon,
                        "is_building": classification["is_building"],
                        "land_category": classification["land_category"],
                        "building_type": classification["building_type"],
                        "can_cultivate": classification["can_cultivate"],
                        "warning_message": classification["warning_message"]
                    })
                except Exception:
                    continue
            return results
    except Exception:
        pass

    return []


@router.get("/{field_id}", response_model=FieldResponse)
def get_field_by_id(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")
    
    resp = FieldResponse.model_validate(field)
    latest_analysis = (
        db.query(FieldAnalysis)
        .filter(FieldAnalysis.field_id == field.id)
        .order_by(FieldAnalysis.created_at.desc())
        .first()
    )
    if latest_analysis:
        resp.latest_analysis_status = latest_analysis.soil_condition_category
        resp.latest_flood_status = latest_analysis.flood_status
    return resp

@router.put("/{field_id}", response_model=FieldResponse)
def update_field(
    field_id: int,
    field_update: FieldUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    update_data = field_update.model_dump(exclude_unset=True)
    target_boundary = update_data.get("boundary_geojson", field.boundary_geojson)
    target_area = update_data.get("area_hectares", field.area_hectares)
    if target_boundary:
        is_valid, poly_ha, err = validate_field_polygon_area(
            declared_ha=target_area,
            boundary_geojson=target_boundary
        )
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=err
            )

    for key, value in update_data.items():
        setattr(field, key, value)

    db.commit()
    db.refresh(field)
    return FieldResponse.model_validate(field)

@router.delete("/{field_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_field(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    db.delete(field)
    db.commit()
    return None
