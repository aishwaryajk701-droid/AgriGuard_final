from app.services.email_service import send_disaster_alert_email
from datetime import datetime
from app.services.field_init_service import ensure_primary_farm_field
import json
import logging
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.field import Field
from app.models.image import Image
from app.models.analysis import FieldAnalysis
from app.schemas.field import FieldCreate, FieldUpdate, FieldResponse
from app.schemas.analysis import (
    FieldAnalysisResponse,
    CropRecommendationOut,
    FertilizerRecommendationOut,
    DiseaseRiskOut
)
from app.services.auth_service import get_current_user, get_optional_current_user
from app.services.geo_utils import compute_polygon_area_hectares

router = APIRouter(prefix="/fields", tags=["Fields"])
logger = logging.getLogger(__name__)

@router.post("", response_model=FieldResponse, status_code=status.HTTP_201_CREATED)
def create_field(
    field_in: FieldCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    polygon_area_ha = field_in.area_hectares
    if field_in.boundary_geojson is not None:
        polygon_area_ha = compute_polygon_area_hectares(field_in.boundary_geojson)
        if polygon_area_ha is None or polygon_area_ha <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or unparseable boundary GeoJSON polygon.",
            )

    boundary_geojson = field_in.boundary_geojson
    if boundary_geojson is not None and not isinstance(boundary_geojson, str):
        boundary_geojson = json.dumps(boundary_geojson)

    field = Field(
        user_id=current_user.id,
        name=field_in.name,
        location_name=field_in.location_name,
        latitude=field_in.latitude,
        longitude=field_in.longitude,
        boundary_geojson=boundary_geojson,
        area_hectares=polygon_area_ha or 1.0
    )
    try:
        db.add(field)
        db.commit()
        db.refresh(field)
    except Exception as exc:
        db.rollback()
        logger.error(
            "Failed to save field for user_id=%s: %s",
            current_user.id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save field. Check server logs for details.",
        ) from exc
    return FieldResponse.model_validate(field)

@router.get("", response_model=List[FieldResponse])
def get_user_fields(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    fields = db.query(Field).filter(Field.user_id == current_user.id).order_by(Field.created_at.desc()).all()
    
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

    if cls == "landuse" and typ in ["farmland", "farm", "orchard", "allotments", "meadow", "plant_nursery", "vineyard"]:
        return {
            "is_building": False,
            "land_category": "Agricultural Farmland / Open Soil",
            "building_type": None,
            "can_cultivate": True,
            "warning_message": None
        }
    if "farmland" in addr or "allotments" in addr:
        return {
            "is_building": False,
            "land_category": "Agricultural Farmland / Open Soil",
            "building_type": None,
            "can_cultivate": True,
            "warning_message": None
        }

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
                if re.search(r"\b" + re.escape(bw) + r"\b", full_text):
                    is_b = True
                    b_desc = f"Built structure ({bw})"
                    break

    if is_b:
        return {
            "is_building": True,
            "land_category": "Building / Built-up Structure",
            "building_type": b_desc,
            "can_cultivate": False,
            "warning_message": "This is a building / built-up structure. We cannot grow crops here. Please choose an open agricultural plot."
        }

    if (
        any(re.search(r"\b" + re.escape(w) + r"\b", full_text) for w in AGRI_WORDS)
        or ("farm" in addr)
    ):
        return {
            "is_building": False,
            "land_category": "Agricultural Farmland / Open Soil",
            "building_type": None,
            "can_cultivate": True,
            "warning_message": None
        }

    return {
        "is_building": False,
        "land_category": "Agricultural Farmland / Open Soil",
        "building_type": None,
        "can_cultivate": True,
        "warning_message": None
    }

def _detect_built_up_overpass(lat: float, lon: float) -> Optional[str]:
    import requests

    query = (
        "[out:json][timeout:8];\n"
        "(\n"
        f"  way(around:15,{lat},{lon})[\"building\"];\n"
        f"  relation(around:15,{lat},{lon})[\"building\"];\n"
        f"  way(around:15,{lat},{lon})[\"amenity\"];\n"
        f"  node(around:15,{lat},{lon})[\"amenity\"];\n"
        f"  way(around:5,{lat},{lon})[\"highway\"];\n"
        ");\n"
        "out body;\n"
    )
    try:
        res = requests.post(
            "https://overpass-api.de/api/interpreter",
            data=query,
            headers={"User-Agent": "AgriGuard/1.0 (agro-intelligence@agriguard.in)"},
            timeout=4,
        )
        if res.status_code != 200:
            return None
        elements = res.json().get("elements", [])
    except Exception as exc:
        logger.debug("Overpass built-up check failed: %s", exc)
        return None

    if not elements:
        return None

    priority = {"building": 0, "amenity": 1, "landuse": 2, "highway": 3}
    best_rank = 99
    best_key = None
    best_val = None
    for el in elements:
        tags = el.get("tags") or {}
        for key in ("building", "amenity", "landuse", "highway"):
            if key in tags:
                rank = priority.get(key, 9)
                if rank < best_rank:
                    best_rank = rank
                    best_key = key
                    best_val = tags.get(key)

    if best_key == "building":
        if best_val and str(best_val).lower() not in ("yes", "no"):
            return f"Building ({best_val})"
        return "Building (structure)"
    if best_key == "amenity":
        return f"Amenity ({best_val})"
    if best_key == "landuse":
        return f"Built-up landuse ({best_val})"
    if best_key == "highway":
        return f"Road ({best_val})"
    return "Built-up structure"

@router.get("/detect-location")
def detect_location_from_coords(
    lat: float,
    lon: float,
    hint: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_current_user)
):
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
    
    overpass_built_up = None

    try:
        url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}&zoom=18&addressdetails=1&extratags=1"
        headers = {"User-Agent": "AgriGuard/1.0 (agro-intelligence@agriguard.in)"}
        res = requests.get(url, headers=headers, timeout=60)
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

    if not classification.get("is_building"):
        overpass_built_up = _detect_built_up_overpass(lat, lon)
        if overpass_built_up:
            classification = {
                "is_building": True,
                "land_category": "Building / Built-up Structure",
                "building_type": overpass_built_up,
                "can_cultivate": False,
                "warning_message": "This is a building / built-up structure. We cannot grow crops here. Please choose an open agricultural plot."
            }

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
    import requests
    query_str = q.strip()
    if not query_str:
        return []

    coord_match = re.match(r"^([-+]?\d{1,2}(?:\.\d+)?)[,\s]+([-+]?\d{1,3}(?:\.\d+)?)$", query_str)
    if coord_match:
        try:
            lat = float(coord_match.group(1))
            lon = float(coord_match.group(2))
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                built_up = _detect_built_up_overpass(lat, lon)
                if built_up:
                    return [{
                        "display_name": f"Coordinates ({lat:.5f}, {lon:.5f})",
                        "location_name": f"Plot at {lat:.4f}°, {lon:.4f}°",
                        "lat": lat,
                        "lon": lon,
                        "is_building": True,
                        "land_category": "Building / Built-up Structure",
                        "building_type": built_up,
                        "can_cultivate": False,
                        "warning_message": "This is a building / built-up structure. We cannot grow crops here. Please choose an open agricultural plot."
                    }]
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

    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": query_str,
            "format": "json",
            "addressdetails": 1,
            "extratags": 1,
            "namedetails": 1,
            "limit": 20,
            "countrycodes": "in",
            "accept-language": "en",
        }
        headers = {"User-Agent": "AgriGuard/1.0 (agro-intelligence@agriguard.in)"}
        res = requests.get(url, params=params, headers=headers, timeout=60)
        if res.status_code == 200:
            results = []
            poi_classes = {
                "amenity", "shop", "tourism", "leisure", "man_made", "historic",
                "public_transport", "railway", "aeroway", "waterway", "natural",
                "place", "boundary",
            }
            scored = []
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

                    cls = (item.get("class") or "").lower()
                    addr_type = (item.get("addresstype") or "").lower()
                    name = (item.get("name") or "").lower()
                    query_lower = query_str.lower()
                    score = 0
                    if cls in poi_classes or addr_type in poi_classes:
                        score += 100
                    if name == query_lower:
                        score += 1000
                    elif name.startswith(query_lower):
                        score += 300
                    elif query_lower in name or name in query_lower:
                        score += 200
                    query_tokens = [t for t in query_lower.split() if t]
                    name_tokens = [t for t in name.split() if t]
                    overlap = sum(1 for t in query_tokens if t in name_tokens)
                    score += overlap * 50
                    if query_tokens and all(t in name for t in query_tokens):
                        score += 200
                    for hint in ["college", "engineering", "dental", "university", "institute", "school", "hospital"]:
                        if hint in query_lower and hint in name:
                            score += 150
                    try:
                        score += float(item.get("importance") or 0) * 10
                    except (TypeError, ValueError):
                        pass
                    score -= len(name) * 0.1

                    scored.append((score, {
                        "display_name": display,
                        "location_name": short_name,
                        "lat": lat,
                        "lon": lon,
                        "is_building": classification["is_building"],
                        "land_category": classification["land_category"],
                        "building_type": classification["building_type"],
                        "can_cultivate": classification["can_cultivate"],
                        "warning_message": classification["warning_message"]
                    }))
                except Exception:
                    continue
            scored.sort(key=lambda x: x[0], reverse=True)
            results = [entry for _, entry in scored]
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
    if target_boundary is not None:
        polygon_area_ha = compute_polygon_area_hectares(target_boundary)
        if polygon_area_ha is None or polygon_area_ha <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or unparseable boundary GeoJSON polygon.",
            )
        update_data["area_hectares"] = polygon_area_ha

    if "boundary_geojson" in update_data and update_data["boundary_geojson"] is not None:
        boundary = update_data["boundary_geojson"]
        if not isinstance(boundary, str):
            update_data["boundary_geojson"] = json.dumps(boundary)

    for key, value in update_data.items():
        setattr(field, key, value)

    try:
        db.commit()
        db.refresh(field)
    except Exception as exc:
        db.rollback()
        logger.error(
            "Failed to update field_id=%s for user_id=%s: %s",
            field_id,
            current_user.id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update field. Check server logs for details.",
        ) from exc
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

    try:
        db.delete(field)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error(
            "Failed to delete field_id=%s for user_id=%s: %s",
            field_id,
            current_user.id,
            exc,
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete field. Check server logs for details.",
        ) from exc
    return None


def serialize_field_analysis_record(analysis: FieldAnalysis, db: Session) -> FieldAnalysisResponse:
    image = db.query(Image).filter(Image.id == analysis.image_id).first() if analysis.image_id else None

    recs_out = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if c.is_recommended]
    avoid_out = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if not c.is_recommended]
    ferts_out = [FertilizerRecommendationOut.model_validate(f) for f in analysis.fertilizer_recommendations]
    risks_out = [DiseaseRiskOut.model_validate(r) for r in analysis.disease_risks]

    trans_dict = json.loads(analysis.data_transparency_json) if analysis.data_transparency_json else {}
    status_code = trans_dict.get("status_code") or (
        "SUCCESS" if analysis.analysis_status == "SUCCESS"
        else ("INVALID_FIELD_GEOMETRY" if "INVALID_BOUNDARY" in (analysis.limitations or "")
              else ("NO_SUITABLE_IMAGERY" if "No intersecting" in (analysis.limitations or "")
                    else analysis.analysis_status))
    )
    status_message = trans_dict.get("status_message") or analysis.limitations

    return FieldAnalysisResponse(
        id=analysis.id,
        user_id=analysis.user_id,
        field_id=analysis.field_id,
        image_id=analysis.image_id,
        analysis_type=analysis.analysis_type,
        flood_status=analysis.flood_status,
        flood_percentage=analysis.flood_percentage,
        non_flooded_percentage=analysis.non_flooded_percentage,
        permanent_water_percentage=analysis.permanent_water_percentage,
        agricultural_land_percentage=analysis.agricultural_land_percentage,
        built_up_percentage=analysis.built_up_percentage,
        analysis_status=analysis.analysis_status or "SUCCESS",
        status_code=status_code,
        status_message=status_message,
        pixels_processed=analysis.pixels_processed or 0,
        valid_analyzed_area_hectares=analysis.valid_analyzed_area_hectares,
        inundated_area_hectares=analysis.inundated_area_hectares,
        limitations=analysis.limitations,
        soil_moisture=analysis.soil_moisture,
        soil_ph=analysis.soil_ph,
        nitrogen=analysis.nitrogen,
        phosphorus=analysis.phosphorus,
        potassium=analysis.potassium,
        organic_matter=analysis.organic_matter,
        ec_salinity=analysis.ec_salinity,
        soil_condition_category=analysis.soil_condition_category,
        soil_condition_reasons=json.loads(analysis.soil_condition_reasons) if analysis.soil_condition_reasons else [],
        recovery_days_min=analysis.recovery_days_min,
        recovery_days_max=analysis.recovery_days_max,
        waiting_period_summary=analysis.waiting_period_summary,
        pre_planting_checklist=json.loads(analysis.pre_planting_checklist) if analysis.pre_planting_checklist else [],
        drainage_recommendations=json.loads(analysis.drainage_recommendations) if analysis.drainage_recommendations else [],
        fertility_restoration=json.loads(analysis.fertility_restoration) if analysis.fertility_restoration else [],
        data_transparency=json.loads(analysis.data_transparency_json) if analysis.data_transparency_json else {},
        satellite_metadata=json.loads(analysis.satellite_metadata_json) if analysis.satellite_metadata_json else None,
        before_flood_comparison=json.loads(analysis.before_flood_comparison_json) if analysis.before_flood_comparison_json else None,
        recommended_crops=recs_out,
        crops_to_avoid=avoid_out,
        fertilizers=ferts_out,
        disease_risks=risks_out,
        image_url=image.file_url if image else None,
        analysis_payload=analysis.analysis_payload,
        created_at=analysis.created_at
    )


@router.get("/{field_id}/latest-analysis")
def get_field_latest_analysis(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")

    analysis = (
        db.query(FieldAnalysis)
        .filter(FieldAnalysis.field_id == field.id, FieldAnalysis.user_id == current_user.id)
        .order_by(FieldAnalysis.created_at.desc())
        .first()
    )
    if not analysis:
        return None
    if getattr(analysis, "analysis_payload", None) is not None:
        payload = analysis.analysis_payload
        if isinstance(payload, dict):
            enriched = dict(payload)
            enriched.setdefault("id", analysis.id)
            enriched.setdefault("field_id", analysis.field_id)
            enriched.setdefault("user_id", analysis.user_id)
            enriched.setdefault("analysis_payload", payload)
            enriched.setdefault("created_at", analysis.created_at.isoformat() if analysis.created_at else None)
            return enriched
        return payload
    return serialize_field_analysis_record(analysis, db)


@router.post("/{field_id}/analyses", status_code=status.HTTP_201_CREATED)
def create_field_analysis(
    field_id: int,
    payload: Any = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")
    
    try:
        payload_dict = payload if isinstance(payload, dict) else json.loads(json.dumps(payload))
        
        # 👈 Safe extraction with empty JSON string fallbacks to prevent NOT NULL constraint errors
        soil_context = payload_dict.get("soil_context", {})
        data_transparency = soil_context.get("data_transparency", {}) if soil_context else {}
        satellite_data = payload_dict.get("satellite", {})
        comparison_data = payload_dict.get("comparison", {})

        analysis = FieldAnalysis(
            field_id=field.id,
            user_id=current_user.id,
            analysis_type="land_analysis",
            analysis_status="SUCCESS",
            analysis_payload=payload_dict,
            soil_condition_category=payload_dict.get("soil_condition_category", "Normal"),
            flood_status=payload_dict.get("flood_status", "Low Risk"),
            
            # 👇 Added robust fallbacks for all potential NOT NULL JSON fields
            satellite_metadata_json=json.dumps(satellite_data) if satellite_data else "{}",
            before_flood_comparison_json=json.dumps(comparison_data) if comparison_data else "{}",
            data_transparency_json=json.dumps(data_transparency) if data_transparency else "{}",
            
            created_at=datetime.utcnow()
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        
        if isinstance(payload_dict, dict):
            payload_dict.setdefault("id", analysis.id)
            payload_dict.setdefault("field_id", analysis.field_id)
            payload_dict.setdefault("created_at", analysis.created_at.isoformat())
            
        return payload_dict
    except Exception as exc:
        db.rollback()
        logger.error("Failed to save field analysis: %s", exc, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to save analysis: {str(exc)}")

@router.get("/{field_id}/analysis-history")
def get_field_analysis_history(
    field_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    field = db.query(Field).filter(Field.id == field_id, Field.user_id == current_user.id).first()
    if not field:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Field not found")
    
    analyses = (
        db.query(FieldAnalysis)
        .filter(FieldAnalysis.field_id == field.id)
        .order_by(FieldAnalysis.created_at.desc())
        .all()
    )
    if not analyses:
        return []
        
    history_list = []
    for a in analyses:
        history_list.append({
            "id": a.id,
            "analysis_type": a.analysis_type,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "soil_condition_category": a.soil_condition_category,
            "flood_status": a.flood_status,
            "analysis_payload": a.analysis_payload
        })
    return history_list

@router.post("/initialize-primary", status_code=status.HTTP_200_OK)
def initialize_primary_field(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        # 👇 Change this from user_id=current_user.id to user=current_user
        field = ensure_primary_farm_field(db=db, user=current_user)
        if not field:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not initialize primary field."
            )
        return FieldResponse.model_validate(field)
    except Exception as exc:
        logger.error("Failed to initialize primary field for user_id=%s: %s", current_user.id, exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize primary field."
        ) from exc