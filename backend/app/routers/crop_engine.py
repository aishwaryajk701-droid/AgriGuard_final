import json
from typing import List, Dict, Any, Tuple, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.analysis import FieldAnalysis
from app.schemas.analysis import CropRecommendationOut, FertilizerRecommendationOut, DiseaseRiskOut
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/crops", tags=["Crop Recommendation Engine"])


def _safe_dict(val: Any) -> Dict[str, Any]:
    if isinstance(val, dict):
        return val
    if isinstance(val, str) and val.strip():
        try:
            parsed = json.loads(val)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}
    return {}


def _safe_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
        return num if num == num else None
    except (TypeError, ValueError):
        return None


def _extract_telemetry_context(analysis: FieldAnalysis) -> Dict[str, Any]:
    payload = _safe_dict(analysis.analysis_payload)
    sat_meta = _safe_dict(analysis.satellite_metadata_json)
    triggers = _safe_dict(payload.get("anomaly_triggers"))
    soil_ctx = _safe_dict(payload.get("soil_context"))

    def _status(key: str, default_when_missing: str = "NORMAL") -> str:
        item = triggers.get(key)
        if isinstance(item, dict):
            if item.get("triggered") is True:
                return "HIGH"
            st = str(item.get("status") or "").upper()
            if st in {"HIGH", "SEVERE", "MODERATE", "WATCH", "NORMAL"}:
                return st
        return default_when_missing

    # Copernicus / SAR & GEE indices
    sar_vv_db = _safe_float(
        payload.get("sar_vv_db_mean")
        if payload.get("sar_vv_db_mean") is not None
        else sat_meta.get("sar_vv_db_mean")
    )
    ndvi_val = _safe_float(
        payload.get("ndvi_mean")
        if payload.get("ndvi_mean") is not None
        else sat_meta.get("ndvi_mean")
    )
    ndwi_val = _safe_float(
        payload.get("ndwi_mean")
        if payload.get("ndwi_mean") is not None
        else sat_meta.get("ndwi_mean")
    )
    raw_sar_water_pct = _safe_float(
        payload.get("raw_sar_water_candidate_pct")
        if payload.get("raw_sar_water_candidate_pct") is not None
        else payload.get("raw_sar_water_candidate")
    )

    # Soil telemetry (column first, then soil_context fallback)
    moisture = _safe_float(
        analysis.soil_moisture
        if analysis.soil_moisture is not None
        else soil_ctx.get("soil_moisture")
    )
    ph = _safe_float(
        analysis.soil_ph
        if analysis.soil_ph is not None
        else soil_ctx.get("soil_ph")
    )
    salinity = _safe_float(
        analysis.ec_salinity
        if analysis.ec_salinity is not None
        else soil_ctx.get("ec_salinity")
    )
    nitrogen = _safe_float(
        analysis.nitrogen
        if analysis.nitrogen is not None
        else soil_ctx.get("nitrogen")
    )

    flood_pct = _safe_float(analysis.flood_percentage)
    flood_state = _status("flood")
    if flood_state == "NORMAL":
        if flood_pct is not None and flood_pct >= 25.0:
            flood_state = "HIGH"
        elif flood_pct is not None and flood_pct > 5.0:
            flood_state = "WATCH"
        elif sar_vv_db is not None and sar_vv_db <= -16.5 and (flood_pct is None or flood_pct > 0.0):
            flood_state = "WATCH"

    drought_state = _status("drought")
    if drought_state == "NORMAL":
        if moisture is not None and moisture < 12.0:
            drought_state = "WATCH"
        elif ndvi_val is not None and ndvi_val < 0.20:
            drought_state = "WATCH"

    hazards = {
        "earthquake": _status("earthquake"),
        "flood": flood_state,
        "drought": drought_state,
        "volcano": _status("volcano"),
        "heavy_rain": _status("heavy_rain_polygon", _status("heavy_rain")),
        "landslide": _status("landslide", "NORMAL"),
    }

    sources: List[str] = []
    if any(x is not None for x in (sar_vv_db, ndvi_val, ndwi_val, raw_sar_water_pct)):
        sources.append("Copernicus/SAR")
    if triggers or payload.get("source") == "gee":
        sources.append("GEE")
    if any(x is not None for x in (moisture, ph, salinity, nitrogen)):
        sources.append("Soil")

    return {
        "hazards": hazards,
        "sar_vv_db": sar_vv_db,
        "ndvi": ndvi_val,
        "ndwi": ndwi_val,
        "raw_sar_water_pct": raw_sar_water_pct,
        "flood_pct": flood_pct,
        "moisture": moisture,
        "ph": ph,
        "salinity": salinity,
        "sources_label": " + ".join(sources) if sources else "FieldAnalysis Telemetry",
    }


def _extract_hazard_states(analysis: FieldAnalysis) -> Dict[str, str]:
    """Kept for backward compatibility with any external caller."""
    return _extract_telemetry_context(analysis)["hazards"]


def _build_dynamic_crop_recommendations(
    analysis: FieldAnalysis,
) -> Tuple[List[CropRecommendationOut], List[CropRecommendationOut]]:
    ctx = _extract_telemetry_context(analysis)
    hazards: Dict[str, str] = ctx["hazards"]
    sar_vv_db: Optional[float] = ctx["sar_vv_db"]
    ndvi: Optional[float] = ctx["ndvi"]
    ndwi: Optional[float] = ctx["ndwi"]
    raw_sar_water_pct: Optional[float] = ctx["raw_sar_water_pct"]
    ph: Optional[float] = ctx["ph"]
    moisture: Optional[float] = ctx["moisture"]
    salinity: Optional[float] = ctx["salinity"]

    high_hazards = {k for k, v in hazards.items() if v in {"HIGH", "SEVERE"}}
    watch_hazards = {k for k, v in hazards.items() if v in {"MODERATE", "WATCH"}}

    candidates: List[Dict[str, Any]] = [
        {
            "crop_name": "Paddy (Flood-Tolerant Variety)",
            "base_score": 76.0,
            "required_soil_condition": "pH 5.5–7.0, moisture-retentive clay/loam",
            "water_requirement": "High",
            "recovery_compatibility": "High for waterlogged/heavy-rain fields",
            "important_precautions": "Reinforce bunds and monitor standing water depth.",
            "expected_growing_conditions": "Warm, humid conditions with steady water supply.",
            "flood_boost": 18.0,
            "rain_boost": 14.0,
            "drought_penalty": -22.0,
            "landslide_penalty": -10.0,
            "min_ph": 5.0,
            "max_ph": 7.5,
            "water_loving": True,
        },
        {
            "crop_name": "Pearl Millet / Bajra",
            "base_score": 78.0,
            "required_soil_condition": "pH 6.0–8.0, well-drained sandy loam to loam",
            "water_requirement": "Low",
            "recovery_compatibility": "Strong in dry/drought-prone spells",
            "important_precautions": "Avoid prolonged waterlogging; ensure surface drainage.",
            "expected_growing_conditions": "Warm weather with moderate-to-low rainfall.",
            "flood_boost": -25.0,
            "rain_boost": -12.0,
            "drought_boost": 18.0,
            "landslide_boost": 6.0,
            "min_ph": 5.5,
            "max_ph": 8.5,
            "water_loving": False,
        },
        {
            "crop_name": "Chickpea / Gram",
            "base_score": 75.0,
            "required_soil_condition": "pH 6.0–7.5, well-drained loam without stagnation",
            "water_requirement": "Low-Moderate",
            "recovery_compatibility": "Good post-monsoon residual moisture option",
            "important_precautions": "Do not sow on waterlogged or high-salinity patches.",
            "expected_growing_conditions": "Cool, dry-to-moderate weather with good drainage.",
            "flood_boost": -28.0,
            "rain_boost": -15.0,
            "drought_boost": 14.0,
            "min_ph": 5.8,
            "max_ph": 8.0,
            "water_loving": False,
        },
        {
            "crop_name": "Vetiver / Contour Grass & Agroforestry",
            "base_score": 72.0,
            "required_soil_condition": "pH 5.0–8.0, adaptable to sloped or eroded soils",
            "water_requirement": "Low-Moderate",
            "recovery_compatibility": "Ideal for slope stabilization and runoff control",
            "important_precautions": "Plant along contours; pair with stabilization planning.",
            "expected_growing_conditions": "Varied terrain with slope or erosion stress.",
            "flood_boost": 8.0,
            "rain_boost": 12.0,
            "drought_boost": 12.0,
            "landslide_boost": 22.0,
            "min_ph": 4.8,
            "max_ph": 8.5,
            "water_loving": False,
        },
        {
            "crop_name": "Short-Duration Leafy Greens / Pulses",
            "base_score": 74.0,
            "required_soil_condition": "pH 6.0–7.2, fertile well-drained soil",
            "water_requirement": "Moderate",
            "recovery_compatibility": "Fast cycle when seismic/volcanic risk requires agility",
            "important_precautions": "Wash foliage if ash/dust occurs; check soil pH first.",
            "expected_growing_conditions": "Mild-to-warm conditions with quick harvest window.",
            "earthquake_boost": 12.0,
            "volcano_boost": 10.0,
            "flood_boost": -18.0,
            "landslide_penalty": -8.0,
            "min_ph": 5.8,
            "max_ph": 7.8,
            "water_loving": False,
        },
    ]

    recommended: List[CropRecommendationOut] = []
    avoid: List[CropRecommendationOut] = []

    for c in candidates:
        score = float(c["base_score"])
        reasons: List[str] = []

        # 1. 6-Hazard evaluation
        if "flood" in high_hazards:
            delta = c.get("flood_boost", 0.0)
            score += delta
            reasons.append(f"Flood HIGH ({delta:+.0f})")
        elif "flood" in watch_hazards:
            delta = c.get("flood_boost", 0.0) * 0.5
            score += delta
            reasons.append(f"Flood WATCH ({delta:+.0f})")
        elif c.get("water_loving"):
            score -= 6.0
            reasons.append("No confirmed flood (-6)")

        if "heavy_rain" in high_hazards:
            delta = c.get("rain_boost", 0.0)
            score += delta
            reasons.append(f"Heavy Rain HIGH ({delta:+.0f})")

        if "drought" in high_hazards:
            delta = c.get("drought_boost", c.get("drought_penalty", 0.0))
            score += delta
            reasons.append(f"Drought HIGH ({delta:+.0f})")
        elif "drought" in watch_hazards and c.get("drought_boost"):
            score += c["drought_boost"] * 0.5
            reasons.append("Drought WATCH")

        if "landslide" in high_hazards:
            delta = c.get("landslide_boost", c.get("landslide_penalty", 0.0))
            score += delta
            reasons.append(f"Landslide HIGH ({delta:+.0f})")

        if "earthquake" in high_hazards and c.get("earthquake_boost"):
            score += c["earthquake_boost"]
            reasons.append("Earthquake HIGH (short-cycle fit)")

        if "volcano" in high_hazards and c.get("volcano_boost"):
            score += c["volcano_boost"]
            reasons.append("Volcano HIGH (resilient/fast fit)")

        # 2. Copernicus / SAR & GEE indices
        if sar_vv_db is not None:
            if sar_vv_db > -14.0 and c.get("water_loving"):
                score -= 6.0
                reasons.append(f"SAR VV/VH {sar_vv_db:.2f} dB (non-water)")
            elif sar_vv_db <= -15.5 and c.get("water_loving"):
                score += 6.0
                reasons.append(f"SAR VV/VH {sar_vv_db:.2f} dB (low backscatter)")

        if raw_sar_water_pct is not None and raw_sar_water_pct > 20.0 and c.get("water_loving"):
            score += 5.0
            reasons.append(f"SAR water candidate {raw_sar_water_pct:.1f}%")

        if ndvi is not None and ndvi >= 0.45 and not c.get("water_loving"):
            score += 3.0
            reasons.append(f"NDVI {ndvi:.2f}")

        if ndwi is not None and ndwi > 0.25 and c.get("water_loving"):
            score += 4.0
            reasons.append(f"NDWI {ndwi:.2f}")

        # 3. Soil parameters
        if ph is not None:
            if c["min_ph"] <= ph <= c["max_ph"]:
                score += 5.0
                reasons.append(f"Soil pH {ph} compatible")
            else:
                score -= 12.0
                reasons.append(f"Soil pH {ph} outside {c['min_ph']}–{c['max_ph']}")

        if moisture is not None:
            if c["water_requirement"] == "Low" and moisture > 75:
                score -= 10.0
                reasons.append("High soil moisture")
            elif 18.0 <= moisture <= 42.0 and not c.get("water_loving"):
                score += 4.0
                reasons.append(f"Soil moisture {moisture:.1f}% moderate")

        if salinity is not None and salinity > 4.0:
            score -= 10.0
            reasons.append(f"Elevated salinity ({salinity} dS/m)")

        score = round(max(5.0, min(99.0, score)), 1)
        is_rec = score >= 65.0 and not (
            ("flood" in high_hazards and c.get("flood_boost", 0.0) < -15)
            or ("landslide" in high_hazards and c.get("landslide_penalty", 0.0) < 0)
        )

        item = CropRecommendationOut(
            crop_name=c["crop_name"],
            suitability_score=score,
            is_recommended=is_rec,
            reason="; ".join(reasons) if reasons else f"Evaluated across 6 hazards and soil condition ({analysis.soil_condition_category}).",
            required_soil_condition=c["required_soil_condition"],
            water_requirement=c["water_requirement"],
            recovery_compatibility=c["recovery_compatibility"],
            important_precautions=c["important_precautions"],
            expected_growing_conditions=c["expected_growing_conditions"],
            confidence_level="High" if len(ctx["sources_label"].split(" + ")) >= 2 else ("High" if analysis.analysis_payload else "Moderate (Pedotransfer)"),
            evaluation_basis=ctx["sources_label"],
            regional_suitability_status="Rule-Evaluated Dynamic Match",
        )
        if is_rec:
            recommended.append(item)
        else:
            avoid.append(item)

    recommended.sort(key=lambda x: x.suitability_score, reverse=True)
    avoid.sort(key=lambda x: x.suitability_score)
    return recommended, avoid


@router.get("/recommendations/{analysis_id}", response_model=Dict[str, List[CropRecommendationOut]])
def get_crop_recommendations(
    analysis_id: int,
    recompute: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = db.query(FieldAnalysis).filter(
        FieldAnalysis.id == analysis_id,
        FieldAnalysis.user_id == current_user.id,
    ).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found")

    if not recompute and analysis.crop_recommendations:
        recommended = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if c.is_recommended]
        to_avoid = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if not c.is_recommended]
        return {
            "recommended_crops": recommended,
            "crops_to_avoid": to_avoid,
        }

    recommended, to_avoid = _build_dynamic_crop_recommendations(analysis)
    return {
        "recommended_crops": recommended,
        "crops_to_avoid": to_avoid,
    }


@router.get("/fertilizers/{analysis_id}", response_model=List[FertilizerRecommendationOut])
def get_fertilizers(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = db.query(FieldAnalysis).filter(
        FieldAnalysis.id == analysis_id,
        FieldAnalysis.user_id == current_user.id,
    ).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found")

    return [FertilizerRecommendationOut.model_validate(f) for f in analysis.fertilizer_recommendations]


@router.get("/risks/{analysis_id}", response_model=List[DiseaseRiskOut])
def get_disease_risks(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = db.query(FieldAnalysis).filter(
        FieldAnalysis.id == analysis_id,
        FieldAnalysis.user_id == current_user.id,
    ).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found")

    return [DiseaseRiskOut.model_validate(r) for r in analysis.disease_risks]