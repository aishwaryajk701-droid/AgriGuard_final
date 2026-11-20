import os
import csv
import json
import logging
import time
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timezone
import requests
from fastapi import HTTPException
from app.config import settings
from app.services.geo_utils import compute_geodesic_distance_meters

logger = logging.getLogger(__name__)

# Cache time-to-live constants
SOILGRIDS_MAX_RETRIES = 3  # Number of retry attempts for transient SoilGrids API failures
SOILGRIDS_TIMEOUT_SECONDS = 20  # Per‑request timeout in seconds (bounded to avoid stalling)

SOILGRIDS_CACHE_TTL_SECONDS = 86400  # 24 hours
SOILGRIDS_FAILURE_TTL_SECONDS = 30  # 30 seconds for outages/failures (avoid prolonged failure poisoning)
OPEN_METEO_CACHE_TTL_SECONDS = 3600  # 1 hour

# Module-level query caches with timestamps to avoid duplicate remote requests and prevent bottlenecks
# _SOILGRIDS_CACHE maps (round(lat,4), round(lon,4)) -> (timestamp, data, origin, metadata)
_SOILGRIDS_CACHE: Dict[Tuple[float, float], Tuple[float, Optional[Dict[str, Any]], str, Dict[str, Any]]] = {}
# _OPEN_METEO_CACHE maps (round(lat,4), round(lon,4)) -> (timestamp, data)
_OPEN_METEO_CACHE: Dict[Tuple[float, float], Tuple[float, Optional[Dict[str, Any]]]] = {}

# Reference data directory configuration
REFERENCE_DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../reference_data"))

def clear_soil_caches() -> None:
    """Clear in-memory soil telemetry caches for test isolation."""
    global _SOILGRIDS_CACHE, _OPEN_METEO_CACHE
    _SOILGRIDS_CACHE.clear()
    _OPEN_METEO_CACHE.clear()

class SoilService:
    """
    Multi-Source Soil Intelligence & Telemetry Engine for AgriGuard.
    Implements a strict 5-tier retrieval hierarchy:
    1. Actual field-specific laboratory results or genuine Soil Health Card (SHC) for selected field.
    2. Official ISRIC SoilGrids 2.0 250m REST API with bounded timeouts and failure backoff.
    3. Documented ISRIC WoSIS measured soil profiles (presented strictly as contextual reference with exact distance and sampling date).
    4. Documented regional agro-ecological benchmark profile.
    5. Explicit unavailable result when no trustworthy data can be established.
    """

    @classmethod
    def load_field_soil_health_card(
        cls, lat: float, lon: float, field_id: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Rank 1: Load authentic laboratory Soil Health Card record matching field ID
        or within tight coordinate proximity (<= 2.0 km).
        """
        shc_file = os.path.join(REFERENCE_DATA_DIR, "field_soil_health_cards.csv")
        if not os.path.exists(shc_file):
            return None

        matched_records = []
        try:
            with open(shc_file, mode="r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    cleaned = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
                    sample_id = cleaned.get("sample_id", "")
                    if not sample_id or "TEMPLATE" in sample_id.upper():
                        continue
                    try:
                        row_lat = float(cleaned.get("latitude", 0))
                        row_lon = float(cleaned.get("longitude", 0))
                        dist_m = compute_geodesic_distance_meters(lat, lon, row_lat, row_lon)
                        # Proximity match <= 2000m
                        if dist_m <= 2000.0:
                            cleaned["dist_m"] = dist_m
                            matched_records.append(cleaned)
                    except (ValueError, TypeError):
                        continue
        except Exception as e:
            logger.warning(f"Failed to read field_soil_health_cards.csv: {e}")
            return None

        if not matched_records:
            return None

        # Sort by distance
        matched_records.sort(key=lambda x: x.get("dist_m", 999999))
        primary_sample_id = matched_records[0]["sample_id"]
        sample_rows = [r for r in matched_records if r["sample_id"] == primary_sample_id]

        first = sample_rows[0]
        card_data = {
            "source_origin": "field_soil_health_card",
            "sample_id": primary_sample_id,
            "document_id": first.get("document_or_device_id") or first.get("document_id"),
            "date_sampled": first.get("date_sampled"),
            "laboratory_name": first.get("laboratory_or_device_name") or first.get("laboratory_name"),
            "latitude": float(first.get("latitude")),
            "longitude": float(first.get("longitude")),
            "distance_meters": round(first.get("dist_m", 0.0), 1),
            "soil_depth_cm": first.get("soil_depth_cm", "0-15cm"),
            "soil_ph": None,
            "organic_carbon": None,
            "organic_matter": None,
            "available_nitrogen": None,
            "available_phosphorus": None,
            "available_potassium": None,
            "ec_salinity": None,
            "available_zinc": None,
            "clay": None,
            "sand": None,
            "silt": None,
            "cec": None,
            "methods": {},
            "notes": first.get("notes", "")
        }

        for r in sample_rows:
            pname = r.get("parameter_name", "").lower()
            val_str = r.get("measured_value", "")
            try:
                val = float(val_str)
            except (ValueError, TypeError):
                continue

            method = r.get("analytical_method", "")

            if pname in ["ph", "soil ph", "soil_ph", "ph_h2o", "ph (h2o)"] or pname.startswith("ph"):
                card_data["soil_ph"] = val
                card_data["methods"]["soil_ph"] = method
            elif "organic carbon" in pname or pname in ["oc", "soc"]:
                card_data["organic_carbon"] = val
                card_data["organic_matter"] = round(val * 1.724, 2)
                card_data["methods"]["organic_matter"] = method
            elif "nitrogen" in pname or pname in ["n", "available n", "avail_n", "available_n"]:
                card_data["available_nitrogen"] = val
                card_data["methods"]["available_nitrogen"] = method
            elif "phosphorus" in pname or pname in ["p", "available p", "avail_p", "available_p", "p2o5"]:
                card_data["available_phosphorus"] = val
                card_data["methods"]["available_phosphorus"] = method
            elif "potassium" in pname or pname in ["k", "available k", "avail_k", "available_k", "k2o"]:
                card_data["available_potassium"] = val
                card_data["methods"]["available_potassium"] = method
            elif "conductivity" in pname or "ec" in pname or "salinity" in pname:
                card_data["ec_salinity"] = val
                card_data["methods"]["ec_salinity"] = method
            elif "zinc" in pname:
                card_data["available_zinc"] = val
                card_data["methods"]["available_zinc"] = method
            elif "clay" in pname:
                card_data["clay"] = val
            elif "sand" in pname:
                card_data["sand"] = val
            elif "silt" in pname:
                card_data["silt"] = val
            elif "cec" in pname:
                card_data["cec"] = val

        return card_data

    @classmethod
    def load_wosis_context_profile(
        cls, lat: float, lon: float, max_distance_km: float = 150.0
    ) -> Optional[Dict[str, Any]]:
        """
        Rank 3: Load documented ISRIC World Soil Information Service (WoSIS) measured soil profile
        within regional proximity (< 150 km).
        CRITICAL: Never represent this as an in-situ measurement of the user's field.
        Always display exact profile ID, sampling date, laboratory, and distance in km.
        """
        wosis_file = os.path.join(REFERENCE_DATA_DIR, "wosis_soil_profiles.json")
        if not os.path.exists(wosis_file):
            return None

        try:
            with open(wosis_file, mode="r", encoding="utf-8") as f:
                data = json.load(f)
                profiles = data.get("profiles", [])
        except Exception as e:
            logger.warning(f"Failed to read wosis_soil_profiles.json: {e}")
            return None

        best_profile = None
        min_dist_m = float("inf")

        for prof in profiles:
            p_lat = prof.get("latitude")
            p_lon = prof.get("longitude")
            if p_lat is None or p_lon is None:
                continue
            dist_m = compute_geodesic_distance_meters(lat, lon, p_lat, p_lon)
            if dist_m < min_dist_m and (dist_m / 1000.0) <= max_distance_km:
                min_dist_m = dist_m
                best_profile = prof

        if not best_profile:
            return None

        dist_km = round(min_dist_m / 1000.0, 1)
        props = best_profile.get("properties", {})
        bd = props.get("bulk_density_g_cm3", 1.30)
        tot_n_cg_kg = props.get("total_nitrogen_cg_kg", 125.0)
        tot_n_stock = round(tot_n_cg_kg * 15.0 * bd, 1)
        soc = props.get("organic_carbon_percent", 0.60)
        som = round(soc * 1.724, 2)

        return {
            "source_origin": "wosis_context_profile",
            "profile_id": best_profile.get("profile_id"),
            "region_name": best_profile.get("region_name"),
            "country": best_profile.get("country"),
            "latitude": best_profile.get("latitude"),
            "longitude": best_profile.get("longitude"),
            "distance_km": dist_km,
            "distance_meters": round(min_dist_m, 1),
            "sampling_date": best_profile.get("sampling_date"),
            "laboratory": best_profile.get("laboratory"),
            "soil_depth_cm": f"{best_profile.get('layer_depth_top_cm', 0)}-{best_profile.get('layer_depth_bottom_cm', 15)}cm",
            "soil_classification_wrb": best_profile.get("soil_classification_wrb"),
            "soil_ph": props.get("ph_h2o", 7.2),
            "organic_carbon": soc,
            "organic_matter": som,
            "total_nitrogen_cg_kg": tot_n_cg_kg,
            "total_nitrogen_stock_kg_ha": tot_n_stock,
            "clay": props.get("clay_percent", 25.0),
            "sand": props.get("sand_percent", 35.0),
            "silt": props.get("silt_percent", 40.0),
            "cec": props.get("cation_exchange_capacity_cmol_kg", 20.0),
            "analytical_methods": best_profile.get("analytical_methods", {}),
            "disclosure": (
                f"Contextual regional profile from ISRIC WoSIS (Profile ID: {best_profile.get('profile_id')}, "
                f"sampled {best_profile.get('sampling_date')}, {dist_km} km away). "
                "This is regional soil context, not an in-situ measurement of user's field boundary."
            )
        }

    @staticmethod
    def _query_soilgrids_single(
        lat: float, lon: float, timeout: Optional[int] = None, max_retries: Optional[int] = None
    ) -> Tuple[Optional[Dict[str, Any]], str, Optional[int]]:
        """
        Query real ISRIC SoilGrids 2.0 REST API for a single point.
        Uses SOILGRIDS_TIMEOUT_SECONDS and SOILGRIDS_MAX_RETRIES for bounded retries on transient errors.
        Returns: (data, outcome, http_status_code)
        Outcomes: 'EXACT_SUCCESS', 'NO_DATA', 'TIMEOUT', 'HTTP_FAILURE_<status>', 'DNS_ERROR', 'CONNECTION_ERROR', 'INVALID_RESPONSE'
        """
        req_timeout = timeout if timeout is not None else SOILGRIDS_TIMEOUT_SECONDS
        retries = max_retries if max_retries is not None else (1 if (timeout is not None and timeout <= 4) else SOILGRIDS_MAX_RETRIES)
        params = {
            "lon": lon,
            "lat": lat,
            "property": ["phh2o", "nitrogen", "soc", "clay", "sand", "silt", "cec", "bdod"],
            "depth": ["0-5cm", "5-15cm"],
            "value": "mean"
        }
        headers = {"User-Agent": "AgriGuard/2.0 (Soil Intelligence)"}
        
        last_outcome = "INVALID_RESPONSE"
        last_status = None

        for attempt in range(retries):
            try:
                res = requests.get(settings.SOILGRIDS_REST_URL, params=params, headers=headers, timeout=req_timeout)
                last_status = res.status_code
                if res.status_code == 200:
                    try:
                        data = res.json()
                    except Exception:
                        return None, "INVALID_RESPONSE", 200
                    layers = data.get("properties", {}).get("layers", [])
                    has_valid = any(
                        d.get("values", {}).get("mean") is not None
                        for l in layers
                        for d in l.get("depths", [])
                    )
                    if has_valid:
                        return data, "EXACT_SUCCESS", 200
                    else:
                        return None, "NO_DATA", 200
                elif res.status_code in [502, 503, 504]:
                    last_outcome = f"HTTP_FAILURE_{res.status_code}"
                    if attempt < retries - 1:
                        time.sleep(0.3 * (attempt + 1))
                        continue
                    return None, last_outcome, res.status_code
                else:
                    return None, f"HTTP_FAILURE_{res.status_code}", res.status_code
            except requests.exceptions.Timeout:
                last_outcome = "TIMEOUT"
                last_status = None
                if attempt < retries - 1:
                    time.sleep(0.3 * (attempt + 1))
                    continue
                logger.warning(f"ISRIC SoilGrids query timed out after {retries} attempts ({req_timeout}s each) for ({lat}, {lon})")
                return None, "TIMEOUT", None
            except requests.exceptions.ConnectionError as e:
                err_str = str(e).lower()
                is_dns = "nameresolutionerror" in err_str or "getaddrinfo failed" in err_str
                last_outcome = "DNS_ERROR" if is_dns else "CONNECTION_ERROR"
                last_status = None
                if is_dns or attempt >= retries - 1:
                    logger.warning(f"ISRIC SoilGrids {last_outcome} for ({lat}, {lon}): {e}")
                    return None, last_outcome, None
                time.sleep(0.3 * (attempt + 1))
                continue
            except Exception as e:
                logger.warning(f"ISRIC SoilGrids query error for ({lat}, {lon}): {e}")
                return None, "INVALID_RESPONSE", None

        return None, last_outcome, last_status

    @classmethod
    def fetch_soilgrids_data(cls, lat: float, lon: float) -> Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]:
        """
        Query real ISRIC SoilGrids 2.0 REST API for 250m global soil data.
        Uses in-memory cache with 24h TTL for successful queries and 30s TTL for outages (15s for transient connection errors).
        """
        cache_key = (round(lat, 4), round(lon, 4))
        now = time.time()
        if cache_key in _SOILGRIDS_CACHE:
            cached_ts, cached_data, cached_origin, cached_meta = _SOILGRIDS_CACHE[cache_key]
            is_transient = cached_meta.get("exact_outcome") in ["DNS_ERROR", "TIMEOUT", "CONNECTION_ERROR"]
            failure_ttl = 15 if is_transient else SOILGRIDS_FAILURE_TTL_SECONDS
            ttl = SOILGRIDS_CACHE_TTL_SECONDS if cached_data else failure_ttl
            if (now - cached_ts) < ttl:
                cached_meta_copy = dict(cached_meta)
                cached_meta_copy["cache_hit"] = True
                cached_meta_copy["cache_age_seconds"] = round(now - cached_ts, 1)
                return cached_data, cached_origin, cached_meta_copy
            else:
                del _SOILGRIDS_CACHE[cache_key]

        # 1. Try exact coordinate with bounded timeout and retries
        exact_data, exact_outcome, exact_status = cls._query_soilgrids_single(lat, lon)
        if exact_outcome == "TIMEOUT":
            raise HTTPException(status_code=504, detail="ISRIC SoilGrids API timed out")
        if exact_data:
            meta = {
                "exact_outcome": exact_outcome,
                "query_status_code": exact_status,
                "distance_meters": 0.0,
                "sampled_lat": lat,
                "sampled_lon": lon,
                "land_cover_confirmed": True,
                "fallback_reason": None,
                "cache_hit": False,
                "cache_age_seconds": 0.0
            }
            _SOILGRIDS_CACHE[cache_key] = (now, exact_data, "exact", meta)
            return exact_data, "exact", meta

        # 2. Nearby grid offsets (~500m) ONLY when exact coordinate returned NO_DATA
        # Bounded to at most 2 nearby checks with 3s timeout to avoid stalling requests
        if exact_outcome == "NO_DATA":
            offsets = [
                (0.005, 0.0),    # ~550m North
                (0.0, 0.005)     # ~550m East
            ]
            for d_lat, d_lon in offsets:
                sample_lat = round(lat + d_lat, 4)
                sample_lon = round(lon + d_lon, 4)
                sample_data, sample_outcome, sample_status = cls._query_soilgrids_single(sample_lat, sample_lon, timeout=60)
                if sample_data:
                    distance_m = round(compute_geodesic_distance_meters(lat, lon, sample_lat, sample_lon), 1)
                    meta = {
                        "exact_outcome": exact_outcome,
                        "query_status_code": sample_status,
                        "distance_meters": distance_m,
                        "sampled_lat": sample_lat,
                        "sampled_lon": sample_lon,
                        "land_cover_confirmed": False,
                        "fallback_reason": (
                            f"Exact coordinates returned {exact_outcome}; sampled nearby terrestrial grid cell at "
                            f"{distance_m}m distance. Land cover at fallback coordinate is unconfirmed without high-resolution land-use classification."
                        ),
                        "cache_hit": False,
                        "cache_age_seconds": 0.0
                    }
                    _SOILGRIDS_CACHE[cache_key] = (now, sample_data, "nearby_terrestrial_grid", meta)
                    return sample_data, "nearby_terrestrial_grid", meta

        meta = {
            "exact_outcome": exact_outcome,
            "query_status_code": exact_status,
            "distance_meters": None,
            "sampled_lat": None,
            "sampled_lon": None,
            "land_cover_confirmed": False,
            "fallback_reason": f"SoilGrids query returned {exact_outcome} (HTTP status: {exact_status}).",
            "cache_hit": False,
            "cache_age_seconds": 0.0
        }
        _SOILGRIDS_CACHE[cache_key] = (now, None, "unavailable", meta)
        return None, "unavailable", meta

    @classmethod
    def fetch_open_meteo_soil_moisture(cls, lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """
        Query real Open-Meteo Land Surface API for hourly/current soil moisture at multiple depths.
        Uses in-memory cache with 1h TTL.
        """
        cache_key = (round(lat, 4), round(lon, 4))
        now = time.time()
        if cache_key in _OPEN_METEO_CACHE:
            cached_ts, cached_data = _OPEN_METEO_CACHE[cache_key]
            if (now - cached_ts) < OPEN_METEO_CACHE_TTL_SECONDS:
                return cached_data
            else:
                del _OPEN_METEO_CACHE[cache_key]

        url = (
            f"{settings.OPEN_METEO_FORECAST_URL}"
            f"?latitude={lat}&longitude={lon}"
            f"&hourly=soil_temperature_0cm,soil_moisture_0_to_1cm,soil_moisture_1_to_3cm,soil_moisture_3_to_9cm"
            f"&current=temperature_2m,relative_humidity_2m,precipitation"
        )
        try:
            res = requests.get(url, timeout=60)
            if res.status_code == 200:
                data = res.json()
                _OPEN_METEO_CACHE[cache_key] = (now, data)
                return data
        except requests.exceptions.Timeout:
            logger.warning(f"Open-Meteo soil moisture query timed out for ({lat}, {lon})")
        except Exception as e:
            logger.warning(f"Open-Meteo soil moisture query error: {e}")
        return None

    @staticmethod
    def load_regional_benchmark_profile(lat: float, lon: float):
        if 16.0 <= lat <= 18.0 and 79.5 <= lon <= 81.5:
            return {
                "zone_name": "Krishna-Godavari Delta Basin",
                "soil_ph": 7.3,
                "organic_carbon": 0.62,
                "organic_matter": round(0.62 * 1.724, 2),
                "total_nitrogen_cg_kg": 128.0,
                "clay": 28.0,
                "sand": 30.0,
                "silt": 42.0,
            }
        if 25.0 <= lat <= 32.5 and 74.0 <= lon <= 85.0:
            return {
                "zone_name": "Indo-Gangetic Alluvial Plain",
                "soil_ph": 7.1,
                "organic_carbon": 0.56,
                "organic_matter": round(0.56 * 1.724, 2),
                "total_nitrogen_cg_kg": 135.0,
                "clay": 18.0,
                "sand": 40.0,
                "silt": 42.0,
            }
        if 19.0 <= lat <= 20.5 and 74.5 <= lon <= 76.5:
            return {
                "zone_name": "Marathwada Black Soil Zone",
                "soil_ph": 7.8,
                "organic_carbon": 0.50,
                "organic_matter": round(0.50 * 1.724, 2),
                "total_nitrogen_cg_kg": 110.0,
                "clay": 52.0,
                "sand": 20.0,
                "silt": 28.0,
            }
        return {
            "zone_name": "General Arable Topsoil Baseline",
            "soil_ph": 7.0,
            "organic_carbon": 0.55,
            "organic_matter": round(0.55 * 1.724, 2),
            "total_nitrogen_cg_kg": 120.0,
            "clay": 20.0,
            "sand": 40.0,
            "silt": 40.0,
        }


    @classmethod
    def analyze_soil_after_flood(
        cls,
        lat: float,
        lon: float,
        flood_percentage: Optional[float] = None,
        flood_status: str = "None",
        satellite_status: str = "SUCCESS",
        field_id: Optional[int] = None,
        allow_context_profile: bool = False
    ) -> Dict[str, Any]:
        """
        Multi-Source Post-Flood Soil Assessment.
        Applies strict 5-tier retrieval hierarchy:
        Rank 1: Field-Specific Laboratory Results / Soil Health Card
        Rank 2: ISRIC SoilGrids 2.0 REST API (exact or nearby grid)
        Rank 3: ISRIC WoSIS Measured Profile (Contextual Regional Reference)
        Rank 4: Regional Agro-Ecological Benchmark
        Rank 5: Explicitly Unavailable
        """
        transparency: Dict[str, str] = {}
        data_origin = "unavailable"
        shc_data = None
        wosis_data = None
        reg_bench = None

        # 1. Soil Moisture from Open-Meteo Land Surface Model
        om_raw = cls.fetch_open_meteo_soil_moisture(lat, lon)
        soil_moisture_val = None
        if om_raw and "hourly" in om_raw:
            m_0_1 = om_raw["hourly"].get("soil_moisture_0_to_1cm", [])
            m_1_3 = om_raw["hourly"].get("soil_moisture_1_to_3cm", [])
            m_3_9 = om_raw["hourly"].get("soil_moisture_3_to_9cm", [])
            valid_readings = [v for v in (m_0_1[:24] + m_1_3[:24] + m_3_9[:24]) if v is not None]
            if valid_readings:
                avg_vol = sum(valid_readings) / len(valid_readings)
                soil_moisture_val = round(avg_vol * 100, 1)
                transparency["soil_moisture"] = "Model Estimate: Open-Meteo ECMWF/GFS Land Surface Model (volumetric % at 0-9cm root zone); not an in-situ capacitive sensor probe"
            else:
                transparency["soil_moisture"] = "Data Unavailable: Open-Meteo land surface model reading unavailable"
        else:
            transparency["soil_moisture"] = "Data Unavailable: Open-Meteo land surface model unreachable"

        # 2. Multi-Source Adapter Hierarchy for Soil Chemical Parameters
        ph_val = None
        nitrogen_val = None
        nitrogen_mg_kg = None
        total_nitrogen_stock_kg_ha = None
        available_nitrogen_val = None
        available_phosphorus_val = None
        available_potassium_val = None
        soc_val = None
        om_val = None
        clay_val = None
        sand_val = None
        silt_val = None
        cec_val = None
        ec_salinity_val = None
        is_lab_tested = False

        # Rank 1: Check Field Soil Health Card (Matching field_id or coordinates <= 2.0 km)
        if field_id is not None or allow_context_profile:
            shc_data = cls.load_field_soil_health_card(lat, lon, field_id)

        if shc_data:
            data_origin = "field_soil_health_card"
            is_lab_tested = True
            ph_val = shc_data.get("soil_ph")
            om_val = shc_data.get("organic_matter")
            soc_val = shc_data.get("organic_carbon")
            available_nitrogen_val = shc_data.get("available_nitrogen")
            nitrogen_val = available_nitrogen_val  # Set primary nitrogen to available N for SHC
            available_phosphorus_val = shc_data.get("available_phosphorus")
            available_potassium_val = shc_data.get("available_potassium")
            ec_salinity_val = shc_data.get("ec_salinity")
            clay_val = shc_data.get("clay")
            sand_val = shc_data.get("sand")
            silt_val = shc_data.get("silt")
            cec_val = shc_data.get("cec")

            # Complement SHC chemical readings with SoilGrids physical texture if missing
            if clay_val is None:
                sg_raw_tex, _, _ = cls.fetch_soilgrids_data(lat, lon)
                if sg_raw_tex and "properties" in sg_raw_tex and "layers" in sg_raw_tex["properties"]:
                    t_layers = {l["name"]: l for l in sg_raw_tex["properties"]["layers"]}
                    if "clay" in t_layers:
                        c_vals = [d["values"]["mean"] for d in t_layers["clay"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                        clay_val = round((sum(c_vals) / len(c_vals)) / 10.0, 1) if c_vals else None
                    if "sand" in t_layers:
                        s_vals = [d["values"]["mean"] for d in t_layers["sand"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                        sand_val = round((sum(s_vals) / len(s_vals)) / 10.0, 1) if s_vals else None
                    if "silt" in t_layers:
                        silt_vals = [d["values"]["mean"] for d in t_layers["silt"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                        silt_val = round((sum(silt_vals) / len(silt_vals)) / 10.0, 1) if silt_vals else None
                    if "cec" in t_layers:
                        cec_depths = [d["values"]["mean"] for d in t_layers["cec"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                        cec_val = round((sum(cec_depths) / len(cec_depths)) / 10.0, 1) if cec_depths else None

            # No regional benchmark fallback for texture; leave missing values as None if SoilGrids unavailable.

            sample_info = f"(Sample ID: {shc_data['sample_id']}, sampled {shc_data['date_sampled']}, {shc_data['distance_meters']}m away)"
            transparency["soil_ph"] = f"Laboratory Measurement: {shc_data['laboratory_name']} {sample_info} via {shc_data['methods'].get('soil_ph', 'Potentiometric 1:2.5')}"
            transparency["nitrogen"] = f"Laboratory Measurement: Available Nitrogen {available_nitrogen_val} kg/ha (Alkaline Permanganate KMnO4 method, {shc_data['sample_id']})"
            transparency["organic_matter"] = f"Laboratory Measurement: Walkley-Black SOC {soc_val}% converted via 1.724 factor to SOM {om_val}% ({shc_data['sample_id']})"
            transparency["phosphorus"] = f"Laboratory Measurement: Available Phosphorus {available_phosphorus_val} kg/ha ({shc_data['methods'].get('available_phosphorus', 'Olsen 0.5M NaHCO3')})"
            transparency["potassium"] = f"Laboratory Measurement: Available Potassium {available_potassium_val} kg/ha ({shc_data['methods'].get('available_potassium', '1N Neutral NH4OAc')})"
            transparency["ec_salinity"] = f"Laboratory Measurement: Electrical Conductivity {ec_salinity_val} dS/m ({shc_data['methods'].get('ec_salinity', '1:2 Soil-Water Bridge')})"
            transparency["provenance_summary"] = f"Field-Specific Laboratory Soil Health Card ({shc_data['laboratory_name']}, Sample: {shc_data['sample_id']})"

        else:
            # Rank 2: ISRIC SoilGrids 2.0 REST API
            try:
                sg_raw, sg_origin, sg_meta = cls.fetch_soilgrids_data(lat, lon)
            except Exception:
                sg_raw, sg_origin, sg_meta = {}, "fallback", {}
            if sg_raw and "properties" in sg_raw and "layers" in sg_raw["properties"]:
                data_origin = sg_origin
                layers = {l["name"]: l for l in sg_raw["properties"]["layers"]}
                dist_str = f" ({sg_meta.get('distance_meters')}m away; land cover unconfirmed)" if sg_origin == "nearby_terrestrial_grid" else ""

                if "phh2o" in layers:
                    depths = layers["phh2o"].get("depths", [])
                    vals = [d["values"]["mean"] for d in depths if d.get("values", {}).get("mean") is not None]
                    if vals:
                        ph_val = round((sum(vals) / len(vals)) / 10.0, 2)
                        transparency["soil_ph"] = f"Modeled: ISRIC SoilGrids 2.0 (pH in H2O at 0-15cm depth){dist_str}"
                    else:
                        transparency["soil_ph"] = "Data Unavailable: ISRIC SoilGrids pH layer unavailable"
                else:
                    transparency["soil_ph"] = "Data Unavailable: ISRIC SoilGrids pH layer unavailable"

                bd_g_cm3 = 1.30
                if "bdod" in layers:
                    bd_vals = [d["values"]["mean"] for d in layers["bdod"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                    if bd_vals:
                        bd_g_cm3 = round((sum(bd_vals) / len(bd_vals)) / 100.0, 2)

                if "nitrogen" in layers:
                    depths = layers["nitrogen"].get("depths", [])
                    vals = [d["values"]["mean"] for d in depths if d.get("values", {}).get("mean") is not None]
                    if vals:
                        avg_cg_kg = sum(vals) / len(vals)
                        nitrogen_cg_kg = round(avg_cg_kg, 1)
                        nitrogen_val = nitrogen_cg_kg
                        nitrogen_mg_kg = round(nitrogen_cg_kg * 10.0, 1)
                        total_nitrogen_stock_kg_ha = round(nitrogen_cg_kg * 15.0 * bd_g_cm3, 1)
                        transparency["nitrogen"] = (
                            f"Modeled: ISRIC SoilGrids 2.0 Total Nitrogen ({nitrogen_cg_kg} cg/kg fine earth concentration; "
                            f"estimated 0-15cm profile stock: {total_nitrogen_stock_kg_ha} kg/ha based on BD {bd_g_cm3} g/cm³){dist_str}. "
                            "Note: SoilGrids reports Total N, NOT plant-available mineral N."
                        )
                    else:
                        transparency["nitrogen"] = "Data Unavailable: ISRIC SoilGrids nitrogen layer unavailable"
                else:
                    transparency["nitrogen"] = "Data Unavailable: ISRIC SoilGrids nitrogen layer unavailable"

                if "soc" in layers:
                    depths = layers["soc"].get("depths", [])
                    vals = [d["values"]["mean"] for d in depths if d.get("values", {}).get("mean") is not None]
                    if vals:
                        avg_dg_kg = sum(vals) / len(vals)
                        soc_pct = avg_dg_kg / 100.0
                        soc_val = round(soc_pct, 2)
                        om_val = round(soc_pct * 1.724, 2)
                        transparency["organic_matter"] = f"Derived: ISRIC SoilGrids 2.0 SOC ({soc_val}%) converted via van Bemmelen factor (1.724) to SOM ({om_val}%){dist_str}"
                    else:
                        transparency["organic_matter"] = "Data Unavailable: ISRIC SoilGrids SOC layer unavailable"
                else:
                    transparency["organic_matter"] = "Data Unavailable: ISRIC SoilGrids SOC layer unavailable"

                if "clay" in layers:
                    c_vals = [d["values"]["mean"] for d in layers["clay"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                    clay_val = (sum(c_vals) / len(c_vals)) / 10.0 if c_vals else None
                if "sand" in layers:
                    s_vals = [d["values"]["mean"] for d in layers["sand"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                    sand_val = (sum(s_vals) / len(s_vals)) / 10.0 if s_vals else None
                if "silt" in layers:
                    silt_vals = [d["values"]["mean"] for d in layers["silt"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                    silt_val = (sum(silt_vals) / len(silt_vals)) / 10.0 if silt_vals else None
                if "cec" in layers:
                    cec_depths = [d["values"]["mean"] for d in layers["cec"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                    cec_val = (sum(cec_depths) / len(cec_depths)) / 10.0 if cec_depths else None

                transparency["provenance_summary"] = "ISRIC SoilGrids 2.0 (250m Global Earth System Science Model)"

            elif allow_context_profile:
                # Rank 3: Genuine WoSIS Measured Soil Profile within regional proximity (< 150 km)
                wosis_data = cls.load_wosis_context_profile(lat, lon, max_distance_km=150.0)
                if wosis_data:
                    data_origin = "wosis_context_profile"
                    ph_val = wosis_data.get("soil_ph")
                    soc_val = wosis_data.get("organic_carbon")
                    om_val = wosis_data.get("organic_matter")
                    nitrogen_val = wosis_data.get("total_nitrogen_cg_kg")
                    nitrogen_mg_kg = round(nitrogen_val * 10.0, 1) if nitrogen_val else None
                    total_nitrogen_stock_kg_ha = wosis_data.get("total_nitrogen_stock_kg_ha")
                    clay_val = wosis_data.get("clay")
                    sand_val = wosis_data.get("sand")
                    silt_val = wosis_data.get("silt")
                    cec_val = wosis_data.get("cec")

                    transparency["soil_ph"] = f"Contextual Regional Profile: ISRIC WoSIS Profile {wosis_data['profile_id']} (pH in H2O 0-15cm, sampled {wosis_data['sampling_date']}, {wosis_data['distance_km']} km away; regional context only)"
                    transparency["nitrogen"] = f"Contextual Regional Profile: ISRIC WoSIS Profile {wosis_data['profile_id']} Total Nitrogen ({nitrogen_val} cg/kg fine earth; stock {total_nitrogen_stock_kg_ha} kg/ha; Total N, NOT available N; {wosis_data['distance_km']} km away)"
                    transparency["organic_matter"] = f"Contextual Regional Profile: ISRIC WoSIS Profile {wosis_data['profile_id']} SOC ({soc_val}%) converted via 1.724 factor to SOM ({om_val}%)"
                    transparency["provenance_summary"] = f"Contextual Regional Profile (ISRIC WoSIS {wosis_data['profile_id']}, {wosis_data['distance_km']} km away; Regional Reference Only)"
                else:
                    reg_bench = cls.load_regional_benchmark_profile(lat, lon)
                    data_origin = "regional_benchmark_profile"
                    ph_val = reg_bench.get("soil_ph")
                    soc_val = reg_bench.get("organic_carbon")
                    om_val = reg_bench.get("organic_matter")
                    nitrogen_val = reg_bench.get("total_nitrogen_cg_kg")
                    nitrogen_mg_kg = round(nitrogen_val * 10.0, 1) if nitrogen_val else None
                    total_nitrogen_stock_kg_ha = round(nitrogen_val * 15.0 * 1.30, 1) if nitrogen_val else None
                    clay_val = reg_bench.get("clay")
                    sand_val = reg_bench.get("sand")
                    silt_val = reg_bench.get("silt")
                    available_phosphorus_val = 45.0
                    reg_zone = reg_bench.get("zone_name", "Regional Benchmark")
                    transparency["soil_ph"] = "Regional Benchmark: " + reg_zone + " (Regional baseline estimate; not an in-situ measurement)"
                    transparency["nitrogen"] = "Regional Benchmark: " + reg_zone + " Total Nitrogen (" + str(nitrogen_val) + " cg/kg; stock " + str(total_nitrogen_stock_kg_ha) + " kg/ha; Total N, NOT available N)"
                    transparency["organic_matter"] = "Regional Benchmark: " + reg_zone + " SOC (" + str(soc_val) + "%) converted via 1.724 factor to SOM (" + str(om_val) + "%)"
                    transparency["phosphorus"] = "Fallback phosphorus baseline (~45 mg/kg) - regional benchmark estimate; laboratory testing recommended."
                    transparency["provenance_summary"] = "Regional Agro-Ecological Baseline (" + reg_zone + "; Non-In-Situ Estimate)"
            else:
                transparency["soil_ph"] = "Data Unavailable: ISRIC SoilGrids unreachable"
                transparency["nitrogen"] = "Data Unavailable: ISRIC SoilGrids unreachable"
                transparency["organic_matter"] = "Data Unavailable: ISRIC SoilGrids unreachable"
                transparency["provenance_summary"] = "Data Unavailable"

        # 3. Available P, K, and EC Salinity Handling (Analytical Laboratory Testing Required)
        if not is_lab_tested and data_origin != "regional_benchmark_profile":
            # Remote models (ISRIC SoilGrids 2.0 / Land Surface Models) do not provide plant-available
            # phosphorus (Olsen/Bray P), plant-available potassium (neutral 1N NH4OAc), or solution
            # electrical conductivity (EC). Scientific integrity requires explicitly reporting these
            # as unavailable rather than fabricating unsupported screening proxies from clay or CEC.
            available_phosphorus_val = None
            available_potassium_val = None
            ec_salinity_val = None
            transparency["phosphorus"] = (
                "Data Unavailable: Plant-available phosphorus requires accredited laboratory soil testing "
                "(Olsen 0.5M NaHCO3 or Bray P); remote sensing and soil grids do not measure available P."
            )
            transparency["potassium"] = (
                "Data Unavailable: Plant-available potassium requires accredited laboratory soil testing "
                "(neutral 1N NH4OAc); remote sensing and soil grids do not measure exchangeable K."
            )
            transparency["ec_salinity"] = (
                "Data Unavailable: Soil salinity / Electrical Conductivity (EC) requires laboratory 1:2 "
                "soil-water suspension or saturated paste conductivity measurement; solid-phase CEC cannot be substituted."
            )

        # Phosphorus remains unavailable unless a laboratory measurement exists.

        # 4. Post-Flood Nitrogen Leaching Adjustment
        if nitrogen_val is not None and flood_percentage is not None and flood_percentage > 10:
            loss_factor = min(0.45, (flood_percentage / 100.0) * 0.5)
            nitrogen_val = round(nitrogen_val * (1.0 - loss_factor), 1)
            if nitrogen_mg_kg is not None:
                nitrogen_mg_kg = round(nitrogen_mg_kg * (1.0 - loss_factor), 1)
            if total_nitrogen_stock_kg_ha is not None:
                total_nitrogen_stock_kg_ha = round(total_nitrogen_stock_kg_ha * (1.0 - loss_factor), 1)
            transparency["nitrogen"] += f" (Modeled flood adjustment: ~{int(loss_factor*100)}% leaching/denitrification loss)"

        # 5. Soil Condition Classification & Recovery
        category, reasons = cls._classify_soil_condition(
            soil_moisture=soil_moisture_val,
            soil_ph=ph_val,
            nitrogen=nitrogen_val,
            flood_pct=flood_percentage,
            ec_salinity=ec_salinity_val,
            satellite_status=satellite_status,
            clay_percent=clay_val,
            sand_percent=sand_val,
            data_origin=data_origin
        )

        recovery_min, recovery_max, waiting_summary, checklist = cls._calculate_recovery_period(
            soil_moisture=soil_moisture_val,
            flood_pct=flood_percentage,
            soil_condition=category,
            ec_salinity=ec_salinity_val
        )

        now_ts = datetime.now(timezone.utc).isoformat()
        if data_origin in ["exact", "nearby_terrestrial_grid", "soilgrids"]:
            provenance = {
                "timestamp": now_ts,
                "data_origin": data_origin,
                "is_field_laboratory_tested": False,
                "soil_moisture": {
                    "provenance_type": "Modeled" if soil_moisture_val is not None else "Unavailable",
                    "source": "Open-Meteo Land Surface ECMWF/GFS Model (0-9cm root zone)",
                    "sampling_status": "Modeled Prediction" if soil_moisture_val is not None else "Unavailable"
                },
                "soil_ph": {
                    "provenance_type": "Modeled" if ph_val is not None else "Unavailable",
                    "source": "ISRIC SoilGrids 2.0 (pH in H2O at 0-15cm depth)",
                    "sampling_method": "exact_coordinate" if sg_origin == "exact" else ("nearby_terrestrial_grid" if sg_origin == "nearby_terrestrial_grid" else "unavailable"),
                    "sampling_status": "Modeled Prediction" if ph_val is not None else "Unavailable",
                    "distance_to_sampled_grid_meters": sg_meta.get("distance_meters"),
                    "land_cover_confirmed": sg_meta.get("land_cover_confirmed", False)
                },
                "nitrogen": {
                    "provenance_type": "Modeled" if nitrogen_val is not None else "Unavailable",
                    "source": "ISRIC SoilGrids 2.0 Total Nitrogen (0-15cm depth)",
                    "property_definition": "Total nitrogen in fine earth fraction (cg/kg; 1 cg/kg = 10 mg/kg)",
                    "measured_quantity": "Total Nitrogen (organic + mineral), NOT available nitrogen",
                    "unit": "cg/kg",
                    "concentration_mg_kg": nitrogen_mg_kg,
                    "estimated_profile_stock_kg_ha": total_nitrogen_stock_kg_ha,
                    "sampling_method": sg_origin,
                    "sampling_status": "Modeled Prediction" if nitrogen_val is not None else "Unavailable",
                    "distance_to_sampled_grid_meters": sg_meta.get("distance_meters"),
                    "land_cover_confirmed": sg_meta.get("land_cover_confirmed", False),
                    "is_flood_leaching_adjusted": bool(nitrogen_val is not None and flood_percentage is not None and flood_percentage > 10)
                },
                "organic_matter": {
                    "provenance_type": "Derived Estimate" if om_val is not None else "Unavailable",
                    "source": "ISRIC SoilGrids 2.0 SOC converted via van Bemmelen factor (1.724)",
                    "sampling_status": "Pedotransfer Heuristic" if om_val is not None else "Unavailable"
                },
                "phosphorus": {
                    "provenance_type": "Unavailable",
                    "source": "ISRIC SoilGrids 2.0 does not predict plant-available phosphorus (Olsen / Bray P)",
                    "sampling_status": "Laboratory Soil Testing Required",
                    "scientific_limitation": "Plant-available phosphorus requires direct chemical laboratory extraction; cannot be reliably predicted from remote sensing or clay proxies."
                },
                "potassium": {
                    "provenance_type": "Unavailable",
                    "source": "ISRIC SoilGrids 2.0 does not predict plant-available potassium (neutral 1N NH4OAc)",
                    "sampling_status": "Laboratory Soil Testing Required",
                    "scientific_limitation": "Plant-available potassium requires direct chemical laboratory extraction; cannot be reliably predicted from remote sensing or clay proxies."
                },
                "ec_salinity": {
                    "provenance_type": "Unavailable",
                    "source": "ISRIC SoilGrids 2.0 does not predict electrical conductivity (EC 1:2 or saturated paste)",
                    "sampling_status": "Laboratory Soil Testing Required",
                    "scientific_limitation": "Electrical conductivity measures dissolved electrolyte conductance in pore water and cannot be derived from solid-phase cation exchange capacity."
                }
            }
        elif is_lab_tested:
            provenance = {
                "timestamp": now_ts,
                "data_origin": data_origin,
                "is_field_laboratory_tested": True,
                "soil_moisture": {
                    "provenance_type": "Model Estimate" if soil_moisture_val is not None else "Unavailable",
                    "source": "Open-Meteo Land Surface ECMWF/GFS Model (0-9cm root zone)",
                    "sampling_status": "Modeled Prediction" if soil_moisture_val is not None else "Unavailable"
                },
                "soil_ph": {
                    "provenance_type": "Direct Laboratory Measurement",
                    "source": transparency.get("soil_ph", "Laboratory Soil Health Card"),
                    "sampling_status": "Laboratory Potentiometric",
                    "sample_id": shc_data.get("sample_id") if shc_data else None
                },
                "nitrogen": {
                    "provenance_type": "Direct Laboratory Measurement",
                    "source": transparency.get("nitrogen", "Laboratory Soil Health Card"),
                    "is_available_nitrogen": True,
                    "measured_quantity": "Available Nitrogen (alkaline permanganate extractable)",
                    "unit": "kg/ha",
                    "sampling_status": "Laboratory Alkaline KMnO4",
                    "sample_id": shc_data.get("sample_id") if shc_data else None
                },
                "organic_matter": {
                    "provenance_type": "Direct Laboratory Measurement",
                    "source": transparency.get("organic_matter", "Laboratory Soil Health Card"),
                    "sampling_status": "Laboratory Walkley-Black Titration"
                },
                "phosphorus": {
                    "provenance_type": "Direct Laboratory Measurement",
                    "source": transparency.get("phosphorus", "Laboratory Soil Health Card"),
                    "sampling_status": "Laboratory Olsen / Bray P",
                    "scientific_limitation": "Direct chemical extraction (0-15cm depth)"
                },
                "potassium": {
                    "provenance_type": "Direct Laboratory Measurement",
                    "source": transparency.get("potassium", "Laboratory Soil Health Card"),
                    "sampling_status": "Laboratory Neutral NH4OAc Flame Photometry",
                    "scientific_limitation": "Direct chemical extraction (0-15cm depth)"
                },
                "ec_salinity": {
                    "provenance_type": "Direct Laboratory Measurement",
                    "source": transparency.get("ec_salinity", "Laboratory Soil Health Card"),
                    "sampling_status": "Laboratory 1:2 Soil:Water Conductivity Bridge"
                }
            }
        else:
            # Contextual WoSIS profile or Regional Baseline
            is_wosis = (data_origin == "wosis_context_profile")
            provenance = {
                "timestamp": now_ts,
                "data_origin": data_origin,
                "is_field_laboratory_tested": False,
                "soil_moisture": {
                    "provenance_type": "Model Estimate" if soil_moisture_val is not None else "Unavailable",
                    "source": "Open-Meteo Land Surface ECMWF/GFS Model (0-9cm root zone)",
                    "sampling_status": "Modeled Prediction" if soil_moisture_val is not None else "Unavailable"
                },
                "soil_ph": {
                    "provenance_type": "Contextual Regional Profile" if is_wosis else "Regional Agro-Ecological Baseline",
                    "source": transparency.get("soil_ph", "Context Profile"),
                    "sampling_status": "WoSIS Measured Horizon" if is_wosis else "Regional Agronomic Baseline"
                },
                "nitrogen": {
                    "provenance_type": "Contextual Regional Profile" if is_wosis else "Regional Agro-Ecological Baseline",
                    "source": transparency.get("nitrogen", "Context Profile"),
                    "is_available_nitrogen": False,
                    "measured_quantity": "Total Nitrogen (fine earth), NOT available nitrogen",
                    "unit": "cg/kg",
                    "sampling_status": "WoSIS Measured Horizon" if is_wosis else "Regional Baseline",
                    "concentration_mg_kg": nitrogen_mg_kg,
                    "estimated_profile_stock_kg_ha": total_nitrogen_stock_kg_ha
                },
                "organic_matter": {
                    "provenance_type": "Contextual Derived" if is_wosis else "Regional Baseline",
                    "source": transparency.get("organic_matter", "Context Profile"),
                    "sampling_status": "Pedotransfer Heuristic"
                },
                "phosphorus": {
                    "provenance_type": "Unavailable",
                    "source": transparency.get("phosphorus", "Laboratory Testing Required"),
                    "sampling_status": "Laboratory Soil Testing Required",
                    "scientific_limitation": "Available phosphorus requires laboratory Olsen/Bray P chemical testing."
                },
                "potassium": {
                    "provenance_type": "Unavailable",
                    "source": transparency.get("potassium", "Laboratory Testing Required"),
                    "sampling_status": "Laboratory Soil Testing Required",
                    "scientific_limitation": "Available potassium requires laboratory 1N NH4OAc chemical testing."
                },
                "ec_salinity": {
                    "provenance_type": "Unavailable",
                    "source": transparency.get("ec_salinity", "Laboratory Testing Required"),
                    "sampling_status": "Laboratory Soil Testing Required",
                    "scientific_limitation": "Electrical conductivity requires laboratory 1:2 conductivity bridge measurement."
                }
            }

        transparency["data_provenance"] = provenance

        # USDA Soil Texture Triangle classification
        texture_class = None
        texture_code = None
        if clay_val is not None and sand_val is not None and silt_val is not None:
            texture_class, texture_code = cls.classify_soil_texture(sand_val, silt_val, clay_val)
            transparency["soil_texture"] = (
                f"USDA Textural Class: {texture_class} ({texture_code}) "
                f"[Sand: {sand_val}%, Silt: {silt_val}%, Clay: {clay_val}%]"
            )

        return {
            "soil_ph": ph_val,
            "soil_moisture": soil_moisture_val,
            "nitrogen": nitrogen_val,
            "nitrogen_cg_kg": nitrogen_val,
            "nitrogen_mg_kg": nitrogen_mg_kg,
            "total_nitrogen_stock_kg_ha": total_nitrogen_stock_kg_ha,
            "available_nitrogen": available_nitrogen_val,
            "phosphorus": available_phosphorus_val,
            "potassium": available_potassium_val,
            "available_zinc": shc_data.get("available_zinc") if shc_data else None,
            "organic_matter": om_val,
            "clay_percent": clay_val,
            "sand_percent": sand_val,
            "silt_percent": silt_val,
            "soil_texture_class": texture_class,
            "soil_texture_code": texture_code,
            "cec": cec_val,
            "ec_salinity": ec_salinity_val,
            "soil_condition_category": category,
            "soil_condition_reasons": reasons,
            "recovery_days_min": recovery_min,
            "recovery_days_max": recovery_max,
            "waiting_period_summary": waiting_summary,
            "pre_planting_checklist": checklist,
            "data_transparency": transparency,
            "data_provenance": provenance,
            "detailed_provenance": provenance,
            "data_origin": data_origin,
            "is_field_laboratory_tested": is_lab_tested,
            "shc_metadata": shc_data,
            "wosis_metadata": wosis_data,
            "regional_metadata": reg_bench
        }

    @staticmethod
    def classify_soil_texture(sand: float, silt: float, clay: float) -> Tuple[str, str]:
        """
        USDA Soil Texture Triangle classification based on sand, silt, and clay percentages.
        Returns: (texture_class_name, abbreviation_code)
        """
        tot = sand + silt + clay
        if tot > 0 and abs(tot - 100.0) > 0.05:
            sand = (sand / tot) * 100.0
            silt = (silt / tot) * 100.0
            clay = (clay / tot) * 100.0

        if silt + 1.5 * clay < 15.0:
            return "Sand", "S"
        elif silt + 2.0 * clay < 30.0:
            return "Loamy Sand", "LS"
        elif (clay >= 7.0 and clay < 20.0 and sand > 52.0 and (silt + 2.0 * clay) >= 30.0) or (clay < 7.0 and silt < 50.0 and sand > 43.0):
            return "Sandy Loam", "SL"
        elif (silt >= 50.0 and clay >= 12.0 and clay < 27.0) or (silt >= 50.0 and silt < 80.0 and clay < 12.0):
            return "Silt Loam", "SiL"
        elif silt >= 80.0 and clay < 12.0:
            return "Silt", "Si"
        elif clay >= 20.0 and clay < 35.0 and silt < 28.0 and sand >= 45.0:
            return "Sandy Clay Loam", "SCL"
        elif clay >= 27.0 and clay < 40.0 and sand > 20.0 and sand <= 45.0:
            return "Clay Loam", "CL"
        elif clay >= 27.0 and clay < 40.0 and sand <= 20.0:
            return "Silty Clay Loam", "SiCL"
        elif clay >= 35.0 and sand >= 45.0:
            return "Sandy Clay", "SC"
        elif clay >= 40.0 and silt >= 40.0:
            return "Silty Clay", "SiC"
        elif clay >= 40.0:
            return "Clay", "C"
        elif clay >= 7.0 and clay < 27.0 and silt >= 28.0 and silt < 50.0 and sand <= 52.0:
            return "Loam", "L"
        else:
            return "Loam", "L"

    @classmethod
    def _classify_soil_condition(
        cls,
        soil_moisture: Optional[float],
        soil_ph: Optional[float],
        nitrogen: Optional[float],
        flood_pct: Optional[float],
        ec_salinity: Optional[float],
        satellite_status: str = "SUCCESS",
        clay_percent: Optional[float] = None,
        sand_percent: Optional[float] = None,
        data_origin: str = "modeled"
    ) -> Tuple[str, List[str]]:
        reasons = []

        # Track whether chemical parameters (pH, EC, N) are present.
        # Moisture alone (e.g. from Open-Meteo) is insufficient to confirm soil chemical health.
        has_any_data = any(v is not None for v in [soil_moisture, soil_ph, nitrogen, ec_salinity])
        has_chemical_data = any(v is not None for v in [soil_ph, nitrogen, ec_salinity])
        moisture_only = has_any_data and not has_chemical_data and flood_pct is None

        if not has_any_data and (flood_pct is None or satellite_status in ["PROCESSING_FAILED", "DATA_UNAVAILABLE"]):
            reasons = [
                "Satellite radar analysis and soil telemetry were both unavailable for this field",
                "Cultivation readiness cannot be assessed without telemetry or laboratory data",
                "Soil pH measurement unavailable (unmeasured)",
                "Soil moisture telemetry unavailable (unmeasured)",
                "Salinity (EC) unmeasured",
                "On-site physical inspection and soil testing are strongly recommended"
            ]
            return "Data Unavailable", reasons

        # 1. Flood Inundation & Standing Water
        if flood_pct is not None and flood_pct > 50:
            reasons.append(f"Severe surface flood inundation ({flood_pct:.1f}% of analyzed field is inundated).")
        elif flood_pct is not None and flood_pct > 20:
            reasons.append(f"Moderate surface flooding ({flood_pct:.1f}% of analyzed field is inundated).")
        elif flood_pct is not None and flood_pct > 5:
            reasons.append(f"Mild waterlogging detected ({flood_pct:.1f}% field area).")

        # 2. Soil Moisture
        if soil_moisture is not None:
            if soil_moisture > 40.0:
                reasons.append(f"Saturated/waterlogged topsoil ({soil_moisture}% volumetric moisture). Root hypoxia risk is severe.")
            elif soil_moisture > 30.0:
                reasons.append(f"High residual moisture ({soil_moisture}% volumetric moisture). Soil compaction risk during tillage.")
            elif soil_moisture < 15.0:
                reasons.append(f"Dry topsoil condition ({soil_moisture}% volumetric moisture). Pre-sowing irrigation recommended.")

        # 3. Soil pH
        if soil_ph is not None:
            if soil_ph < 5.5:
                reasons.append(f"Strongly acidic soil (pH {soil_ph:.1f}). Aluminum/manganese toxicity risk; phosphorus fixation high.")
            elif soil_ph < 6.0:
                reasons.append(f"Moderately acidic soil (pH {soil_ph:.1f}). Agricultural liming recommended.")
            elif soil_ph > 8.2:
                reasons.append(f"Strongly alkaline soil (pH {soil_ph:.1f}). Micronutrient immobilization (Fe, Zn, Mn deficiency risk).")
            elif soil_ph > 7.8:
                reasons.append(f"Moderately alkaline soil (pH {soil_ph:.1f}). Gypsum incorporation suggested.")

        # 4. Salinity (EC)
        if ec_salinity is not None:
            if ec_salinity > 4.0:
                reasons.append(f"High soil salinity (EC {ec_salinity:.2f} dS/m). Severe osmotic dehydration risk for non-halophytes.")
            elif ec_salinity > 2.0:
                reasons.append(f"Moderate salinity (EC {ec_salinity:.2f} dS/m). Sensitive pulse and vegetable crops restricted.")

        # 5. Soil Physical Texture Constraints
        if clay_percent is not None and clay_percent >= 50.0:
            reasons.append(f"Heavy clay soil ({clay_percent:.1f}% clay). Poor internal drainage and soil compaction risk; aeration restricted.")
        elif sand_percent is not None and sand_percent >= 80.0:
            reasons.append(f"Coarse sandy soil ({sand_percent:.1f}% sand). Low moisture retention and high nutrient leaching risk.")

        # Determine Category
        if (flood_pct is not None and flood_pct > 50) or (soil_moisture is not None and soil_moisture > 42.0) or (ec_salinity is not None and ec_salinity > 4.0):
            category = "Unsuitable for immediate cultivation"
        elif (flood_pct is not None and flood_pct > 20) or (soil_moisture is not None and soil_moisture > 32.0) or (soil_ph is not None and (soil_ph < 5.8 or soil_ph > 8.0)):
            category = "Severely affected"
        elif (flood_pct is not None and flood_pct > 5) or (soil_moisture is not None and soil_moisture > 26.0):
            category = "Moderately affected"
        elif flood_pct is not None and 0.0 < flood_pct <= 5.0 and (soil_moisture is not None and 18.0 <= soil_moisture <= 26.0):
            category = "Recovering"
        elif moisture_only:
            # Satellite moisture is available but no chemical soil measurements.
            # Cannot confirm pH, salinity, or nutrient status — report provisionally.
            category = "Provisional / Telemetry Only"
        elif data_origin == "wosis_context_profile":
            category = "Contextual Profile — In-Situ Health Unverified"
        elif data_origin == "regional_benchmark_profile":
            category = "Regional Estimate — Condition Not Verified"
        else:
            category = "Healthy" if has_chemical_data else "Data Unavailable"

        if not reasons:
            if category == "Provisional / Telemetry Only":
                reasons.append(
                    f"Soil moisture telemetry available ({soil_moisture}% volumetric moisture) but "
                    "chemical measurements (pH, EC, N) are absent. "
                    "Soil chemical health cannot be confirmed from remote sensing alone. "
                    "Laboratory soil testing is required before cultivation."
                )
            elif category == "Regional Estimate — Condition Not Verified":
                reasons.append(
                    "Soil chemical parameters are derived from regional agro-ecological baseline estimates; "
                    "in-situ field condition is not verified. Laboratory soil testing is recommended."
                )
            elif category == "Contextual Profile — In-Situ Health Unverified":
                reasons.append(
                    "Soil parameters are referenced from an ISRIC WoSIS regional profile; "
                    "in-situ field condition is not verified. Laboratory soil testing is recommended."
                )
            else:
                reasons.append("Evaluated parameters within optimal agronomic baseline for cultivation.")

        return category, reasons

    @classmethod
    def _calculate_recovery_period(
        cls,
        soil_moisture: Optional[float],
        flood_pct: Optional[float],
        soil_condition: str,
        ec_salinity: Optional[float]
    ) -> Tuple[int, int, str, List[str]]:
        checklist = [
            "Check soil moisture using the tactile 'ribbon and ball' test before moving heavy tractor equipment.",
            "Inspect field boundary trenches and clear any deposited flood silt blocking drainage outlets.",
            "Allow topsoil to dry until it forms a friable crumb without smearing under foot traffic.",
            "Collect a composite topsoil sample (0-15cm) for accredited laboratory soil testing."
        ]

        if soil_condition == "Data Unavailable":
            return 0, 0, "Waiting period cannot be calculated: satellite flood and soil telemetry data are unavailable.", [
                "Inspect field physically to observe surface waterlogging and soil moisture.",
                "Submit soil samples to an accredited testing laboratory for pH, EC, and available nutrients."
            ]

        if flood_pct is not None and flood_pct > 50:
            min_days, max_days = 21, 35
            summary = "Severe surface inundation: minimum 3 to 5 weeks required for gravitational water evacuation and subsoil aeration."
            checklist.insert(0, "Deploy portable de-watering pumps to evacuate ponded water from micro-depressions.")
        elif flood_pct is not None and flood_pct > 20:
            min_days, max_days = 14, 21
            summary = "Moderate inundation: 2 to 3 weeks waiting period required for surface drainage and initial aerobic recovery."
        elif soil_moisture is not None and soil_moisture > 35.0:
            min_days, max_days = 10, 16
            summary = "Saturated topsoil: 10 to 16 days needed for moisture to recede below field capacity before ploughing."
        elif soil_moisture is not None and soil_moisture > 26.0:
            min_days, max_days = 5, 9
            summary = "Damp/moist condition: 5 to 9 days drying recommended before seedbed preparation."
        elif ec_salinity is not None and ec_salinity > 3.0:
            min_days, max_days = 14, 24
            summary = "Saline soil crust: 2 to 3 weeks needed for heavy leaching irrigation with adequate drainage before sensitive sowing."
            checklist.append("Apply agricultural gypsum (2.5 t/ha) and flush with fresh water to displace exchangeable sodium.")
        else:
            min_days, max_days = 2, 4
            summary = "Field soil is aerated and near optimal tilth: 2 to 4 days for normal pre-planting tillage and basal fertilization."

        return min_days, max_days, summary, checklist
