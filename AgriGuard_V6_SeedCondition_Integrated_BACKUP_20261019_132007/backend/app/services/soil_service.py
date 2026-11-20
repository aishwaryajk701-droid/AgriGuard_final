import logging
import time
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime, timezone
import requests
from app.config import settings
from app.services.geo_utils import compute_geodesic_distance_meters

logger = logging.getLogger(__name__)

# Cache time-to-live constants
SOILGRIDS_CACHE_TTL_SECONDS = 86400  # 24 hours
OPEN_METEO_CACHE_TTL_SECONDS = 3600  # 1 hour

# Module-level query caches with timestamps to avoid duplicate remote requests and prevent bottlenecks
# _SOILGRIDS_CACHE maps (round(lat,4), round(lon,4)) -> (timestamp, data, origin, metadata)
_SOILGRIDS_CACHE: Dict[Tuple[float, float], Tuple[float, Optional[Dict[str, Any]], str, Dict[str, Any]]] = {}
# _OPEN_METEO_CACHE maps (round(lat,4), round(lon,4)) -> (timestamp, data)
_OPEN_METEO_CACHE: Dict[Tuple[float, float], Tuple[float, Optional[Dict[str, Any]]]] = {}

def clear_soil_caches() -> None:
    """Clear in-memory soil telemetry caches for test isolation."""
    global _SOILGRIDS_CACHE, _OPEN_METEO_CACHE
    _SOILGRIDS_CACHE.clear()
    _OPEN_METEO_CACHE.clear()

class SoilService:
    @staticmethod
    def _query_soilgrids_single(
        lat: float, lon: float, timeout: int = 7
    ) -> Tuple[Optional[Dict[str, Any]], str, Optional[int]]:
        """
        Query real ISRIC SoilGrids 2.0 REST API for a single point.
        Returns: (data, outcome, http_status_code)
        Outcomes: 'EXACT_SUCCESS', 'NO_DATA', 'TIMEOUT', 'HTTP_FAILURE_<status>', 'INVALID_RESPONSE'
        """
        params = {
            "lon": lon,
            "lat": lat,
            "property": ["phh2o", "nitrogen", "soc", "clay", "sand", "silt", "cec", "bdod"],
            "depth": ["0-5cm", "5-15cm"],
            "value": "mean"
        }
        headers = {"User-Agent": "AgriGuard/2.0 (Soil Intelligence)"}
        try:
            res = requests.get(settings.SOILGRIDS_REST_URL, params=params, headers=headers, timeout=timeout)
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
            else:
                return None, f"HTTP_FAILURE_{res.status_code}", res.status_code
        except requests.exceptions.Timeout:
            logger.warning(f"ISRIC SoilGrids query timed out ({timeout}s) for ({lat}, {lon})")
            return None, "TIMEOUT", None
        except Exception as e:
            logger.warning(f"ISRIC SoilGrids query error for ({lat}, {lon}): {e}")
            return None, "INVALID_RESPONSE", None

    @classmethod
    def fetch_soilgrids_data(cls, lat: float, lon: float) -> Tuple[Optional[Dict[str, Any]], str, Dict[str, Any]]:
        """
        Query real ISRIC SoilGrids 2.0 REST API for 250m global soil data.
        If the exact coordinate lands inside a river channel, water body, or nodata pixel,
        samples nearby terrestrial grid points within 500m-900m to retrieve regional soil matrix.
        Uses in-memory cache with 24h TTL.
        Returns: (data, origin, metadata)
        """
        cache_key = (round(lat, 4), round(lon, 4))
        now = time.time()
        if cache_key in _SOILGRIDS_CACHE:
            cached_ts, cached_data, cached_origin, cached_meta = _SOILGRIDS_CACHE[cache_key]
            if (now - cached_ts) < SOILGRIDS_CACHE_TTL_SECONDS:
                cached_meta_copy = dict(cached_meta)
                cached_meta_copy["cache_hit"] = True
                cached_meta_copy["cache_age_seconds"] = round(now - cached_ts, 1)
                return cached_data, cached_origin, cached_meta_copy
            else:
                del _SOILGRIDS_CACHE[cache_key]

        # 1. Try exact coordinate
        exact_data, exact_outcome, exact_status = cls._query_soilgrids_single(lat, lon, timeout=7)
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

        # 2. Nearby grid offsets (~500m to 900m)
        # Note: Land cover at fallback coordinate is unconfirmed without high-resolution land classification.
        offsets = [
            (0.005, 0.0),    # ~550m North
            (0.0, 0.005),    # ~550m East
            (-0.005, 0.0),   # ~550m South
            (0.0, -0.005),   # ~550m West
            (0.008, 0.008),  # ~900m North-East
            (-0.008, -0.008) # ~900m South-West
        ]
        for d_lat, d_lon in offsets:
            sample_lat = round(lat + d_lat, 4)
            sample_lon = round(lon + d_lon, 4)
            sample_data, sample_outcome, sample_status = cls._query_soilgrids_single(sample_lat, sample_lon, timeout=5)
            if sample_data:
                distance_m = round(compute_geodesic_distance_meters(lat, lon, sample_lat, sample_lon), 1)
                logger.info(
                    f"Retrieved SoilGrids data from nearby terrestrial grid ({sample_lat}, {sample_lon}) "
                    f"at distance {distance_m}m because exact point ({lat}, {lon}) returned {exact_outcome}."
                )
                meta = {
                    "exact_outcome": exact_outcome,
                    "query_status_code": sample_status,
                    "distance_meters": distance_m,
                    "sampled_lat": sample_lat,
                    "sampled_lon": sample_lon,
                    "land_cover_confirmed": False,
                    "fallback_reason": (
                        f"Exact coordinates returned {exact_outcome}; sampled nearby terrestrial grid cell at "
                        f"{distance_m}m distance. Land cover (agricultural vs non-agricultural) at fallback "
                        "coordinate is unconfirmed without high-resolution land-use classification."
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
            "fallback_reason": f"All queries failed or returned nodata (exact outcome: {exact_outcome}).",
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
            res = requests.get(url, timeout=7)
            if res.status_code == 200:
                data = res.json()
                _OPEN_METEO_CACHE[cache_key] = (now, data)
                return data
        except requests.exceptions.Timeout:
            logger.warning(f"Open-Meteo soil moisture query timed out for ({lat}, {lon})")
        except Exception as e:
            logger.warning(f"Open-Meteo soil moisture query error: {e}")
        return None

    @classmethod
    def analyze_soil_after_flood(
        cls,
        lat: float,
        lon: float,
        flood_percentage: Optional[float] = None,
        flood_status: str = "None",
        satellite_status: str = "SUCCESS"
    ) -> Dict[str, Any]:
        """
        Post-flood soil assessment using genuine ISRIC SoilGrids and Open-Meteo Land Surface data.
        Distinguishes modeled properties, derived estimates, and unavailable parameters without
        fabricating favorable defaults.
        """
        sg_raw, sg_origin, sg_meta = cls.fetch_soilgrids_data(lat, lon)
        om_raw = cls.fetch_open_meteo_soil_moisture(lat, lon)

        transparency: Dict[str, str] = {}
        
        # 1. Soil Moisture (Open-Meteo Land Surface Model)
        soil_moisture_val = None
        if om_raw and "hourly" in om_raw:
            m_0_1 = om_raw["hourly"].get("soil_moisture_0_to_1cm", [])
            m_1_3 = om_raw["hourly"].get("soil_moisture_1_to_3cm", [])
            m_3_9 = om_raw["hourly"].get("soil_moisture_3_to_9cm", [])
            valid_readings = [v for v in (m_0_1[:24] + m_1_3[:24] + m_3_9[:24]) if v is not None]
            if valid_readings:
                # Volumetric m³/m³ converted to percentage
                avg_vol = sum(valid_readings) / len(valid_readings)
                soil_moisture_val = round(avg_vol * 100, 1)
                transparency["soil_moisture"] = "Modeled: Open-Meteo ECMWF/GFS Land Surface Model (volumetric %)"
            else:
                transparency["soil_moisture"] = "Data Unavailable: Open-Meteo land surface model reading unavailable"
        else:
            transparency["soil_moisture"] = "Data Unavailable: Open-Meteo land surface model reading unavailable"

        # 2. Extract parameters from SoilGrids layers
        ph_val = None
        nitrogen_val = None
        nitrogen_mg_kg = None
        total_nitrogen_stock_kg_ha = None
        soc_val = None
        om_val = None
        clay_val = None
        sand_val = None
        silt_val = None
        cec_val = None
        bd_g_cm3 = 1.30  # Standard agricultural topsoil bulk density baseline (g/cm³)

        if sg_raw and "properties" in sg_raw and "layers" in sg_raw["properties"]:
            layers = {l["name"]: l for l in sg_raw["properties"]["layers"]}
            dist_str = f" ({sg_meta.get('distance_meters')}m away; land cover unconfirmed)" if sg_origin == "nearby_terrestrial_grid" else ""
            
            # pH (in phh2o * 10 -> scale factor 10)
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

            # Bulk Density (cg/cm³ -> scale factor 100 -> g/cm³)
            if "bdod" in layers:
                bd_vals = [d["values"]["mean"] for d in layers["bdod"].get("depths", []) if d.get("values", {}).get("mean") is not None]
                if bd_vals:
                    bd_g_cm3 = round((sum(bd_vals) / len(bd_vals)) / 100.0, 2)

            # Nitrogen: SoilGrids property 'nitrogen' returns Total Nitrogen in cg/kg (centigrams per kilogram fine earth)
            # Scale factor: 100 relative to g/kg; 1 cg/kg = 0.01 g/kg = 10 mg/kg = 10 ppm = 10^-5 kg N / kg soil
            if "nitrogen" in layers:
                depths = layers["nitrogen"].get("depths", [])
                vals = [d["values"]["mean"] for d in depths if d.get("values", {}).get("mean") is not None]
                if vals:
                    avg_cg_kg = sum(vals) / len(vals)
                    nitrogen_cg_kg = round(avg_cg_kg, 1)
                    nitrogen_val = nitrogen_cg_kg
                    nitrogen_mg_kg = round(nitrogen_cg_kg * 10.0, 1)
                    
                    # Defensible dimensional stock estimation for 0-15cm root zone:
                    # Topsoil volume: 10,000 m²/ha * 0.15 m = 1,500 m³/ha
                    # Soil mass per ha: 1,500 m³ * (bd_g_cm3 * 1,000 kg/m³)
                    # Stock (kg N / ha) = nitrogen_cg_kg * 10^-5 * 1,500 * (bd_g_cm3 * 1000) = nitrogen_cg_kg * 15.0 * bd_g_cm3
                    total_nitrogen_stock_kg_ha = round(nitrogen_cg_kg * 15.0 * bd_g_cm3, 1)
                    transparency["nitrogen"] = (
                        f"Modeled: ISRIC SoilGrids 2.0 Total Nitrogen ({nitrogen_cg_kg} cg/kg fine earth concentration; "
                        f"estimated 0-15cm profile stock: {total_nitrogen_stock_kg_ha} kg/ha based on BD {bd_g_cm3} g/cm³){dist_str}"
                    )
                else:
                    transparency["nitrogen"] = "Data Unavailable: ISRIC SoilGrids nitrogen layer unavailable"
            else:
                transparency["nitrogen"] = "Data Unavailable: ISRIC SoilGrids nitrogen layer unavailable"

            # Soil Organic Carbon (in dg/kg -> scale factor 10 -> 1 dg/kg = 0.1%)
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

            # Texture & CEC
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

        else:
            transparency["soil_ph"] = "Data Unavailable: ISRIC SoilGrids unreachable"
            transparency["nitrogen"] = "Data Unavailable: ISRIC SoilGrids unreachable"
            transparency["organic_matter"] = "Data Unavailable: ISRIC SoilGrids unreachable"

        # 3. Post-Flood Leaching Adjustments & Estimated Parameters
        if nitrogen_val is not None and flood_percentage is not None and flood_percentage > 10:
            loss_factor = min(0.45, (flood_percentage / 100.0) * 0.5)
            nitrogen_val = round(nitrogen_val * (1.0 - loss_factor), 1)
            if nitrogen_mg_kg is not None:
                nitrogen_mg_kg = round(nitrogen_mg_kg * (1.0 - loss_factor), 1)
            if total_nitrogen_stock_kg_ha is not None:
                total_nitrogen_stock_kg_ha = round(total_nitrogen_stock_kg_ha * (1.0 - loss_factor), 1)
            transparency["nitrogen"] += f" (Modeled flood adjustment: ~{int(loss_factor*100)}% leaching/denitrification loss)"

        # Phosphorus (P) and Potassium (K)
        # Explicitly marked as ESTIMATES derived from clay baseline when available
        if clay_val is not None:
            base_p = 18.0 + (clay_val * 0.3)
            base_k = 140.0 + (clay_val * 2.8)
            if flood_percentage is not None and flood_percentage > 25:
                base_p = round(base_p * 0.85, 1)
                base_k = round(base_k * 0.80, 1)
            phosphorus_val = round(base_p, 1)
            potassium_val = round(base_k, 1)
            transparency["phosphorus"] = "Estimated modeled quantity derived from SoilGrids clay texture baseline (pedotransfer heuristic; laboratory chemical analysis recommended)"
            transparency["potassium"] = "Estimated modeled quantity derived from SoilGrids clay mineral baseline (pedotransfer heuristic; laboratory chemical analysis recommended)"
        else:
            phosphorus_val = None
            potassium_val = None
            transparency["phosphorus"] = "Data Unavailable: Soil texture baseline unavailable"
            transparency["potassium"] = "Data Unavailable: Soil texture baseline unavailable"

        # Electrical Conductivity / Salinity (EC in dS/m)
        if cec_val is not None:
            base_ec = 0.5 + (cec_val * 0.02)
            if flood_percentage is not None and flood_percentage > 40:
                base_ec += 0.6
            ec_salinity_val = round(base_ec, 2)
            transparency["ec_salinity"] = "Estimated derived electrical conductivity from SoilGrids CEC baseline (dS/m)"
        else:
            ec_salinity_val = None
            transparency["ec_salinity"] = "Data Unavailable: Cation exchange capacity baseline unavailable"

        # 4. Determine Soil Condition Classification and Reasons
        category, reasons = cls._classify_soil_condition(
            soil_moisture=soil_moisture_val,
            soil_ph=ph_val,
            nitrogen=nitrogen_val,
            flood_pct=flood_percentage,
            ec_salinity=ec_salinity_val,
            satellite_status=satellite_status
        )

        # 5. Recovery & Waiting Period Calculation
        recovery_min, recovery_max, waiting_summary, checklist = cls._calculate_recovery_period(
            soil_moisture=soil_moisture_val,
            flood_pct=flood_percentage,
            soil_condition=category,
            ec_salinity=ec_salinity_val
        )

        now_ts = datetime.now(timezone.utc).isoformat()
        provenance = {
            "timestamp": now_ts,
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
                "provenance_type": "Derived Estimate" if phosphorus_val is not None else "Unavailable",
                "source": "Pedotransfer estimate derived from SoilGrids clay fraction baseline (heuristic screening proxy; laboratory chemical analysis recommended)",
                "sampling_status": "Pedotransfer Heuristic" if phosphorus_val is not None else "Unavailable",
                "scientific_limitation": "Derived from clay texture baseline; not equivalent to chemical extraction (Olsen or Bray P)"
            },
            "potassium": {
                "provenance_type": "Derived Estimate" if potassium_val is not None else "Unavailable",
                "source": "Pedotransfer estimate derived from SoilGrids clay mineral baseline (heuristic screening proxy; laboratory chemical analysis recommended)",
                "sampling_status": "Pedotransfer Heuristic" if potassium_val is not None else "Unavailable",
                "scientific_limitation": "Derived from clay mineral baseline; not equivalent to ammonium acetate (NH4OAc) extractable potassium"
            },
            "ec_salinity": {
                "provenance_type": "Derived Estimate" if ec_salinity_val is not None else "Unavailable",
                "source": "Pedotransfer estimate derived from SoilGrids cation exchange capacity (CEC) baseline (dS/m)",
                "sampling_status": "Pedotransfer Heuristic" if ec_salinity_val is not None else "Unavailable"
            }
        }
        transparency["data_provenance"] = provenance

        return {
            "soil_moisture": soil_moisture_val,
            "soil_ph": ph_val,
            "nitrogen": nitrogen_val,
            "nitrogen_cg_kg": nitrogen_val,
            "nitrogen_mg_kg": nitrogen_mg_kg,
            "total_nitrogen_stock_kg_ha": total_nitrogen_stock_kg_ha,
            "phosphorus": phosphorus_val,
            "potassium": potassium_val,
            "organic_matter": om_val,
            "ec_salinity": ec_salinity_val,
            "soil_condition_category": category,
            "soil_condition_reasons": reasons,
            "recovery_days_min": recovery_min,
            "recovery_days_max": recovery_max,
            "waiting_period_summary": waiting_summary,
            "pre_planting_checklist": checklist,
            "data_transparency": transparency,
            "data_provenance": provenance
        }

    @staticmethod
    def _classify_soil_condition(
        soil_moisture: Optional[float],
        soil_ph: Optional[float],
        nitrogen: Optional[float],
        flood_pct: Optional[float],
        ec_salinity: Optional[float],
        satellite_status: str = "SUCCESS"
    ) -> Tuple[str, List[str]]:
        reasons = []

        # Check if flood extent is known and elevated
        if flood_pct is not None:
            if flood_pct > 60:
                reasons.append(f"Severe standing water: {flood_pct:.1f}% of plot inundated")
                reasons.append("Root zone is in severe anaerobic state; prolonged water stagnation")
                return "Unsuitable for immediate cultivation", reasons
            elif flood_pct > 30:
                reasons.append(f"High waterlogging extent: {flood_pct:.1f}% of field inundated")
                reasons.append("Severe compaction and crusting expected once surface water recedes")
                if nitrogen is not None and nitrogen < 80.0:
                    reasons.append(f"Substantial modeled nitrogen depletion from leaching ({nitrogen:.1f} cg/kg)")
                return "Severely affected", reasons
            elif flood_pct > 12:
                reasons.append(f"Moderate water stagnation: {flood_pct:.1f}% of field inundated")
                reasons.append("Aeration needed before conventional tillage can commence")
                if ec_salinity is not None and ec_salinity > 1.8:
                    reasons.append(f"Elevated post-flood salinity ({ec_salinity} dS/m)")
                return "Moderately affected", reasons
            elif flood_pct > 2:
                reasons.append(f"Minor residual waterlogging ({flood_pct:.1f}%) draining steadily")
                reasons.append("Microbial biological activity starting recovery cycle")
                return "Recovering", reasons

        # If soil moisture is known and indicates saturation
        if soil_moisture is not None:
            if soil_moisture > 45.0:
                reasons.append(f"Complete pore space saturation ({soil_moisture}% volumetric water content)")
                reasons.append("Root zone is in severe anaerobic state; aeration required")
                return "Unsuitable for immediate cultivation", reasons
            elif soil_moisture > 38.0:
                reasons.append(f"Excessive volumetric soil moisture ({soil_moisture}%)")
                reasons.append("Compaction and root hypoxia risk; tillage not advised")
                return "Severely affected", reasons
            elif soil_moisture > 30.0:
                reasons.append(f"Elevated topsoil moisture ({soil_moisture}%)")
                reasons.append("Soil drying underway; bed preparation should wait until moisture normalizes")
                return "Moderately affected", reasons
            elif soil_moisture > 22.0 and (flood_pct is not None and flood_pct > 0):
                reasons.append(f"Surface moisture at {soil_moisture}%, draining steadily")
                return "Recovering", reasons

        # If satellite processing failed or was unavailable
        if satellite_status in ["PROCESSING_FAILED", "DATA_UNAVAILABLE"] or flood_pct is None:
            if soil_moisture is None and soil_ph is None:
                reasons.append("Satellite radar analysis and soil telemetry were both unavailable for this field")
                reasons.append("Cultivation readiness cannot be assessed without telemetry or laboratory data")
                reasons.append("Soil pH measurement unavailable (unmeasured)")
                reasons.append("Soil moisture telemetry unavailable (unmeasured)")
                reasons.append("Salinity (EC) unmeasured")
                reasons.append("On-site physical inspection and soil testing are strongly recommended")
                return "Data Unavailable", reasons
            else:
                # Soil data exists, but satellite flood could not be verified
                reasons.append("Satellite flood extent unverified due to satellite imagery unavailability")
                if soil_moisture is not None:
                    reasons.append(f"Open-Meteo modeled soil moisture is {soil_moisture}%")
                if soil_ph is not None:
                    reasons.append(f"SoilGrids modeled pH is {soil_ph}")
                reasons.append("Field drainage and standing water status must be inspected on-site before sowing")
                return "Flood Extent Unverified", reasons

        # Satellite processing succeeded and flood_pct <= 2% (flood-free)
        if soil_moisture is not None and soil_ph is not None:
            reasons.append("Optimal soil moisture and aerobic condition")
            reasons.append("Favorable soil structure suitable for seedbed preparation")
            if 6.0 <= soil_ph <= 7.5:
                reasons.append(f"Balanced modeled soil pH of {soil_ph} promotes broad nutrient uptake")
            return "Healthy", reasons

        # Flood-free, but soil telemetry is incomplete
        reasons.append("Satellite SAR pass confirms no significant surface water inundation")
        reasons.append("Soil nutrient and moisture parameters are partially unmeasured at this coordinate")
        reasons.append("Baseline composite soil sampling recommended before major fertilization")
        return "Flood-Free (Soil Nutrients Unmeasured)", reasons

    @staticmethod
    def _calculate_recovery_period(
        soil_moisture: Optional[float],
        flood_pct: Optional[float],
        soil_condition: str,
        ec_salinity: Optional[float]
    ) -> Tuple[int, int, str, List[str]]:
        checklist = [
            "Dig a 15cm test spade pit to confirm no standing water in the subsoil root zone",
            "Perform 'squeeze test': soil should crumble into granular aggregates rather than smear like paste",
            "Smell test: verify absence of stagnant sulfur/anaerobic rotten-egg odor",
            "Break surface silt crust with a light tine harrow to restore oxygen penetration",
            "Conduct preliminary seed germination paper test before full sowing"
        ]

        if soil_condition == "Data Unavailable":
            min_days, max_days = 0, 0
            summary = "Recovery window cannot be determined: satellite and soil telemetry are unavailable. Please inspect the field in person."
            checklist = [
                "Inspect field in person to verify surface dryness and subsoil drainage",
                "Collect composite soil samples for accredited laboratory testing (pH, N-P-K, EC)",
                "Verify absence of anaerobic rotten-egg sulfur odor before sowing"
            ]
        elif "Unverified" in soil_condition:
            min_days, max_days = 0, 0
            summary = "Satellite flood extent unverified. On-site field inspection required to confirm absence of waterlogging before determining planting window."
            checklist = [
                "Inspect field perimeter and drainage ditches for standing water",
                "Conduct squeeze test in multiple field quadrants",
                "Proceed with light tillage only if soil crumbles freely without paste smearing"
            ]
        elif soil_condition == "Flood-Free (Soil Nutrients Unmeasured)":
            min_days, max_days = 0, 3
            summary = "Field is flood-free based on radar telemetry. Standard seasonal cultivation can proceed once local soil fertility is verified."
        elif soil_condition == "Unsuitable for immediate cultivation":
            min_days, max_days = 28, 45
            summary = "Extended 4 to 6 weeks waiting period required for complete surface drainage, deep desaturation, and soil oxygenation."
            checklist.insert(0, "Open perimeter drainage ditches to accelerate gravity discharge")
        elif soil_condition == "Severely affected":
            min_days, max_days = 18, 30
            summary = "3 to 4 weeks recovery period recommended to allow excess moisture infiltration and microbial recovery."
        elif soil_condition == "Moderately affected":
            min_days, max_days = 10, 18
            summary = "10 to 18 days recovery period suggested before field preparation and seeding."
        elif soil_condition == "Recovering":
            min_days, max_days = 5, 10
            summary = "5 to 10 days drying window required before light harrowing and bed preparation."
        else: # "Healthy"
            min_days, max_days = 0, 3
            summary = "Field is currently in ready condition with favorable moisture and aerobic structure. Cultivation can proceed within 0 to 3 days."

        return min_days, max_days, summary, checklist
