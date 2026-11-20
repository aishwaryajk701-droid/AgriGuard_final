from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import uuid4

from app.config import settings
from app.services.polygon_context_service import PolygonContextService
from app.services.public_hazard_service import PublicHazardService
from app.services.scheme_rag_service import SchemeRAGService
from app.services.soil_service import SoilService
from app.services.usgs_earthquake_service import USGSEarthquakeService

logger = logging.getLogger(__name__)


class LiveHazardService:
    @classmethod
    def analyze_drawn_polygon(
        cls,
        geometry: Dict[str, Any],
        include_aerosol: bool = False,
        earthquake_radius_km: Optional[float] = None,
    ) -> Dict[str, Any]:
        context = PolygonContextService.extract(geometry)
        bbox = context["bbox"]
        centroid = context["centroid"]

        soil_context = SoilService.analyze_soil_after_flood(
            lat=centroid["lat"],
            lon=centroid["lon"],
            flood_percentage=0.0,
            flood_status="None",
            allow_context_profile=True,
        )

        weather = cls._open_meteo(centroid["lat"], centroid["lon"])
        earthquakes = USGSEarthquakeService.events_near_polygon(
            geometry=context["geometry"],
            centroid_lat=centroid["lat"],
            centroid_lon=centroid["lon"],
            radius_km=earthquake_radius_km,
        )
        eonet = PublicHazardService.events_near_polygon(
            geometry=context["geometry"],
            centroid_lat=centroid["lat"],
            centroid_lon=centroid["lon"],
        )
        try:
            hydrology = PublicHazardService.fetch_flood_data(
                centroid["lat"], centroid["lon"]
            )
        except Exception as exc:
            logger.warning("Open-Meteo flood data unavailable: %s", exc)
            hydrology = {
                "status": "DATA_UNAVAILABLE",
                "source": "Open-Meteo Flood API (GloFAS)",
                "daily": {},
                "error": str(exc),
            }

        rain_24 = weather.get("precipitation_24h_mm")
        hazards = []
        if earthquakes.get("high_risk_alert"):
            hazards.append("Earthquake")
        if (
            weather.get("status") == "LIVE"
            and rain_24 is not None
            and rain_24 >= settings.HEAVY_RAIN_24H_THRESHOLD_MM
        ):
            hazards.append("Extreme Rainfall")
        for event in eonet.get("events") or []:
            label = {
                "flood": "Flood",
                "landslide": "Landslide",
                "volcano": "Volcano",
                "severe_storm": "Severe Storm",
            }.get(event.get("hazard_type"))
            if label and label not in hazards:
                hazards.append(label)

        satellite = cls._satellite_analysis(
            centroid["lat"],
            centroid["lon"],
            context["geometry"],
        )
        satellite["status"] = (
            "SUCCESS" if satellite.get("analysis_status") == "SUCCESS" else "DATA_UNAVAILABLE"
        )
        satellite["provider"] = "Copernicus Sentinel-1/2 via Microsoft Planetary Computer STAC"
        satellite["overlays"] = satellite.get("overlays") or {}
        if satellite.get("satellite_image_url"):
            satellite["overlays"]["stac_preview"] = satellite["satellite_image_url"]

        before_image_url = satellite.get("before_image_url")
        after_image_url = satellite.get("after_image_url")
        imagery_comparison = satellite.get("imagery_comparison") or {}
        if not before_image_url or not after_image_url:
            try:
                from app.services.satellite_service import SatelliteService

                stac_previews = SatelliteService.get_bi_temporal_previews(
                    centroid["lat"],
                    centroid["lon"],
                    context["geometry"],
                )
                if not before_image_url:
                    before_image_url = stac_previews.get("before_image_url")
                    imagery_comparison["before_source"] = stac_previews.get(
                        "imagery_comparison", {}
                    ).get("before_source")
                    imagery_comparison["before_date"] = stac_previews.get(
                        "imagery_comparison", {}
                    ).get("before_date")
                if not after_image_url:
                    after_image_url = stac_previews.get("after_image_url")
                    imagery_comparison["after_source"] = stac_previews.get(
                        "imagery_comparison", {}
                    ).get("after_source")
                    imagery_comparison["after_date"] = stac_previews.get(
                        "imagery_comparison", {}
                    ).get("after_date")
                imagery_comparison = {
                    **stac_previews.get("imagery_comparison", {}),
                    **imagery_comparison,
                }
            except Exception as exc:
                logger.warning("Bi-temporal STAC imagery fallback failed: %s", exc)
                imagery_comparison["fallback_error"] = str(exc)

        imagery_comparison["status"] = (
            "SUCCESS"
            if before_image_url and after_image_url
            else "PARTIAL"
            if before_image_url or after_image_url
            else "DATA_UNAVAILABLE"
        )
        satellite["before_image_url"] = before_image_url
        satellite["after_image_url"] = after_image_url
        satellite["imagery_comparison"] = imagery_comparison

        flood_model = (satellite.get("land_analysis") or {}).get("flood_model") or {}
        flood_pct = (
            flood_model.get("inundated_percentage")
            if flood_model.get("status") == "SUCCESS"
            else satellite.get("flood_percentage")
        )
        historical_peak_pct = satellite.get("disaster_affected_percentage")
        if historical_peak_pct is None:
            historical_peak_pct = satellite.get("historical_peak_flood_percentage")
        if historical_peak_pct is not None and (flood_pct is None or historical_peak_pct > flood_pct):
            scheme_flood_pct = historical_peak_pct
        else:
            scheme_flood_pct = flood_pct
        max_flood_pct = satellite.get("max_flood_percentage")
        if max_flood_pct is None:
            max_flood_pct = satellite.get("max_flood_hazard_percentage")
        if max_flood_pct is None:
            max_flood_pct = satellite.get("max_hazard_intensity")

        ndvi = satellite.get("ndvi_mean")
        ndwi = satellite.get("ndwi_mean")
        eonet_landslides = [
            event for event in eonet.get("events", [])
            if event.get("hazard_type") == "landslide"
        ]
        eonet_volcanoes = [
            event for event in eonet.get("events", [])
            if event.get("hazard_type") == "volcano"
        ]
        eonet_status = eonet.get("status")
        
        landslide = {
            "status": "LIVE_EVENT" if eonet_landslides else (
                "NO_ACTIVE_EVENT" if eonet_status == "LIVE" else "DATA_UNAVAILABLE"
            ),
            "screening_triggered": True if eonet_landslides else (
                False if eonet_status == "LIVE" else None
            ),
            "events": eonet_landslides,
            "source": "NASA EONET",
            "diagnostic_rationale": (
                "Active NASA EONET landslide events are reported near the polygon."
                if eonet_landslides
                else "No active NASA EONET landslide event was returned near the polygon."
                if eonet_status == "LIVE"
                else "NASA EONET is unavailable; landslide event status is unknown."
            ),
        }
        volcano_screen = {
            "status": "LIVE_EVENT" if eonet_volcanoes else (
                "NO_ACTIVE_EVENT" if eonet_status == "LIVE" else "DATA_UNAVAILABLE"
            ),
            "triggered": True if eonet_volcanoes else (
                False if eonet_status == "LIVE" else None
            ),
            "events": eonet_volcanoes,
            "source": "NASA EONET",
            "volcanic_event_probability_percent": None,
            "diagnostic_rationale": (
                "Active NASA EONET volcanic events are reported near the polygon."
                if eonet_volcanoes
                else "No active NASA EONET volcanic event was returned near the polygon."
                if eonet_status == "LIVE"
                else "NASA EONET is unavailable; volcanic event status is unknown."
            ),
        }
        earthquake_events = earthquakes.get("events_within_radius") or []
        nearest_earthquake = earthquake_events[0] if earthquake_events else None
        
        earthquake_rationale = (
            (
                f"USGS live catalog reports {len(earthquake_events)} event(s) within "
                f"{earthquakes.get('radius_km')} km of the polygon centroid; nearest "
                f"event magnitude {nearest_earthquake.get('magnitude')} "
                f"({nearest_earthquake.get('magnitude_type') or 'type not reported'}) "
                f"occurred at {nearest_earthquake.get('time') or 'time not reported'}, "
                f"epicentral distance {nearest_earthquake.get('distance_km')} km, and "
                f"hypocentral distance {nearest_earthquake.get('hypocentral_distance_km')} km."
                if nearest_earthquake
                else "No qualifying event was returned by the live USGS catalog within the configured distance of the polygon centroid."
            )
            if earthquakes.get("status") == "LIVE"
            else f"USGS event data is unavailable; no earthquake score is generated. {earthquakes.get('error') or ''}".strip()
        )
        
        if flood_pct is not None and flood_pct > settings.FLOOD_RELIEF_THRESHOLD_PCT:
            hazards.append("Flood")
        polygon_rain_mm = (
            weather.get("precipitation_24h_mm")
            if weather.get("status") == "LIVE"
            else None
        )
        rain_fallback_used = polygon_rain_mm is not None
        polygon_rain_source = weather.get("source") or "Open-Meteo Forecast API"
        if (
            polygon_rain_mm is not None
            and polygon_rain_mm >= settings.HEAVY_RAIN_24H_THRESHOLD_MM
        ):
            hazards.append("Extreme Rainfall")
        open_meteo_soil_moisture_pct = (
            weather.get("soil_moisture_pct")
            if weather.get("status") == "LIVE"
            else None
        )
        open_meteo_soil_moisture_pct = (
            float(open_meteo_soil_moisture_pct)
            if open_meteo_soil_moisture_pct is not None
            else None
        )
        moisture_deficit = (
            open_meteo_soil_moisture_pct is not None
            and open_meteo_soil_moisture_pct < 15.0
        )
        vegetation_stress = ndvi is not None and ndvi < 0.25
        drought_trigger = moisture_deficit or vegetation_stress
        if moisture_deficit:
            drought_status = "MOISTURE_DEFICIT_WARNING"
        elif vegetation_stress:
            drought_status = "VEGETATION_STRESS_SCREEN"
        elif open_meteo_soil_moisture_pct is not None or ndvi is not None:
            drought_status = "LIVE"
        else:
            drought_status = "DATA_UNAVAILABLE"
        if polygon_rain_mm is not None:
            rain_diagnostic = (
                f"Open-Meteo 24-hour forecast precipitation is {polygon_rain_mm:.2f} mm; "
                f"heavy-rain threshold is {settings.HEAVY_RAIN_24H_THRESHOLD_MM:.1f} mm."
            )
        else:
            rain_diagnostic = (
                "Open-Meteo 24-hour forecast precipitation is unavailable for the polygon centroid."
            )
        if drought_trigger:
            hazards.append("Drought")
            
        anomaly_triggers = {
            "flood": {
                "triggered": (
                    None if flood_pct is None
                    else flood_pct > settings.FLOOD_RELIEF_THRESHOLD_PCT
                ),
                "observed_percentage": flood_pct,
                "threshold_percentage": settings.FLOOD_RELIEF_THRESHOLD_PCT,
                "max_flood_percentage": satellite.get("max_flood_percentage"),
                "max_flood_hazard_percentage": satellite.get("max_flood_hazard_percentage"),
                "max_hazard_intensity": satellite.get("max_hazard_intensity"),
                "historical_window_days": 1825,
                "source": (
                    flood_model.get("model_name")
                    if flood_model.get("status") == "SUCCESS"
                    else satellite.get("provider")
                ),
                "diagnostic_rationale": (
                    f"Sentinel-1 VV/VH U-Net model estimates {flood_pct:.2f}% polygon inundation; "
                    f"alert threshold is {settings.FLOOD_RELIEF_THRESHOLD_PCT:.2f}%."
                    if flood_pct is not None
                    else "Flood percentage is unavailable because model-confirmed Sentinel-1 VV/VH inundation could not be computed."
                ),
            },
            "earthquake": {
                "triggered": (
                    bool(earthquakes.get("high_risk_alert"))
                    if earthquakes.get("status") == "LIVE"
                    else None
                ),
                "status": earthquakes.get("status"),
                "event_count": len(earthquakes.get("events_within_radius") or []),
                "source": earthquakes.get("feed_url"),
                "diagnostic_rationale": earthquake_rationale,
            },
            "heavy_rain_forecast": {
                "triggered": (
                    None if rain_24 is None
                    else rain_24 >= settings.HEAVY_RAIN_24H_THRESHOLD_MM
                ),
                "forecast_24h_mm": rain_24,
                "threshold_mm": settings.HEAVY_RAIN_24H_THRESHOLD_MM,
                "source": weather.get("source"),
                "diagnostic_rationale": (
                    f"Centroid forecast precipitation is {rain_24:.1f} mm/24h; heavy-rain threshold is "
                    f"{settings.HEAVY_RAIN_24H_THRESHOLD_MM:.1f} mm/24h."
                    if rain_24 is not None
                    else "Heavy-rain forecast is unavailable for the polygon centroid."
                ),
            },
            "heavy_rain_polygon": {
                "triggered": (
                    None
                    if polygon_rain_mm is None
                    else polygon_rain_mm >= settings.HEAVY_RAIN_24H_THRESHOLD_MM
                ),
                "observed_mm_per_day": polygon_rain_mm,
                "date": None,
                "threshold_mm": settings.HEAVY_RAIN_24H_THRESHOLD_MM,
                "source": polygon_rain_source,
                "fallback_used": rain_fallback_used and polygon_rain_mm is not None,
                "diagnostic_rationale": rain_diagnostic,
            },

            "drought": {
                "triggered": drought_trigger,
                "status": drought_status,
                "soil_moisture_pct": open_meteo_soil_moisture_pct,
                "ndvi_mean": ndvi,
                "diagnostic_rationale": (
                    "Drought screening uses Sentinel-2 NDVI and Open-Meteo soil moisture; "
                    "no calibrated drought probability is produced."
                ),
            },

            "landslide": {
                "triggered": landslide.get("screening_triggered"),
                "status": landslide.get("status", "DATA_UNAVAILABLE"),
                "risk_percentage": None,
                "screening_type": landslide.get("screening_type"),
                "diagnostic_rationale": landslide.get(
                    "diagnostic_rationale",
                    "Polygon landslide screening inputs are unavailable.",
                ),
            },
            "volcano": {
                **volcano_screen,
            },
        }
        if anomaly_triggers["landslide"]["triggered"] is True:
            hazards.append("Landslide")
        if anomaly_triggers["volcano"]["triggered"] is True:
            hazards.append("Volcano")

        schemes = SchemeRAGService.recommend_for_location(
            state_name=context.get("state_name"),
            district_name=context.get("district_name"),
            hazards=hazards,
            flood_percentage=scheme_flood_pct,
            earthquake_alert=bool(earthquakes.get("high_risk_alert")),
        )

        telemetry = {
            "flood": {
                "label": "Flood & soil moisture (Sentinel-1 SAR + NDWI)",
                "ndwi_mean": ndwi,
                "sar_vv_db_mean": satellite.get("sar_vv_db_mean"),
                "flood_percentage": flood_pct,
                "sar_water_candidate_percentage": satellite.get("sar_water_candidate_percentage"),
                "max_flood_percentage": satellite.get("max_flood_percentage"),
                "max_flood_hazard_percentage": satellite.get("max_flood_hazard_percentage"),
                "max_hazard_intensity": satellite.get("max_hazard_intensity"),
                "historical_peak_flood_percentage": satellite.get("historical_peak_flood_percentage"),
                "disaster_affected_percentage": satellite.get("disaster_affected_percentage"),
                "current_recovery_anomaly_percentage": satellite.get("current_recovery_anomaly_percentage"),
                "recovery_anomaly_percentage": satellite.get("recovery_anomaly_percentage"),
                "historical_flood_window_days": 1825,
                "soil_moisture_pct": weather.get("soil_moisture_pct"),
                "status": cls._metric_status(
                    ndwi,
                    satellite.get("sar_vv_db_mean"),
                    flood_pct,
                ),
            },
            "crop_health": {
                "label": "Crop health (Sentinel-2 NDVI)",
                "ndvi_mean": ndvi,
                "status": cls._metric_status(ndvi),
            },
            "drought": {
                "label": "Polygon drought (Sentinel-2 NDVI + Open-Meteo soil moisture)",
                "ndvi_mean": ndvi,
                "ndvi_status": satellite.get("vegetation_indices", {}).get("status", "DATA_UNAVAILABLE"),
                "soil_moisture_pct": open_meteo_soil_moisture_pct,
                "open_meteo_source": weather.get("source"),
                "triggered": anomaly_triggers.get("drought", {}).get("triggered"),
                "status": drought_status,
            },
            "volcano": {
                "label": "Active volcanic events (NASA EONET)",
                **volcano_screen,
            },
            "earthquake": {
                "status": earthquakes.get("status"),
                "events_within_radius": earthquakes.get("events_within_radius") or [],
                "events_inside_polygon": earthquakes.get("events_inside_polygon") or [],
                "distance_reference": "polygon centroid",
                "displacement_status": "DATA_UNAVAILABLE",
                "displacement_reason": "USGS event catalog contains no measured ground-displacement field.",
            },
            "aerosol": {
                "label": "Sentinel-5P absorbing aerosol index",
                "absorbing_aerosol_index": satellite.get("absorbing_aerosol_index") if include_aerosol else None,
                "requested": include_aerosol,
                "status": cls._metric_status(satellite.get("absorbing_aerosol_index")) if include_aerosol else "NOT_REQUESTED",
            },
            "weather": {**weather, "hydrology": hydrology},
            "eonet": eonet,
            "landslide": {
                **landslide,
            },
        }

        if satellite.get("satellite_image_url") is None:
            satellite["satellite_image_url"] = (satellite.get("overlays") or {}).get("stac_preview")

        result = {
            "status": "success",
            "analyzed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "location": context,
            "soil_context": soil_context,
            "satellite": satellite,
            "before_image_url": before_image_url or (satellite.get("overlays") or {}).get("stac_preview"),
            "after_image_url": after_image_url or (satellite.get("overlays") or {}).get("stac_preview"),
            "historical_peak_image_url": satellite.get("historical_peak_image_url") or satellite.get("historical_disaster_peak_image_url"),
            "historical_disaster_peak_image_url": satellite.get("historical_disaster_peak_image_url") or satellite.get("historical_peak_image_url"),
            "current_condition_image_url": satellite.get("current_condition_image_url") or (satellite.get("overlays") or {}).get("stac_preview"),
            "imagery_comparison": imagery_comparison,
            "telemetry": telemetry,
            "earthquakes": earthquakes,
            "anomaly_triggers": anomaly_triggers,
            "schemes": schemes,
            "map_overlays": {
                "bbox": [[bbox["south"], bbox["west"]], [bbox["north"], bbox["east"]]],
                "images": satellite.get("overlays") or {},
            },
        }
        result["audit_snapshot_url"] = cls._save_audit_snapshot(
            result=result,
            geometry=context["geometry"],
        )
        return result

    @staticmethod
    def _save_audit_snapshot(result: Dict[str, Any], geometry: Dict[str, Any]) -> str:
        directory = Path(settings.UPLOAD_DIR) / "satellite"
        directory.mkdir(parents=True, exist_ok=True)
        filename = f"polygon_analysis_{uuid4().hex}.json"
        target = directory / filename
        temporary = target.with_suffix(".tmp")
        try:
            snapshot = {"geometry": geometry, "analysis": result}
            temporary.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
            os.replace(temporary, target)
        except Exception as exc:
            temporary.unlink(missing_ok=True)
            logger.exception("Could not persist polygon analysis audit snapshot: %s", exc)
            raise
        return f"/uploads/satellite/{filename}"

    @staticmethod
    def _metric_status(*values) -> str:
        if any(v is not None for v in values):
            return "LIVE"
        return "DATA_UNAVAILABLE"

    @classmethod
    def _satellite_analysis(cls, lat: float, lon: float, geometry: Dict[str, Any]) -> Dict[str, Any]:
        try:
            from app.services.satellite_service import SatelliteService

            end_date = datetime.now(timezone.utc).date()
            result = SatelliteService.analyze_satellite_field(
                lat=lat,
                lon=lon,
                compare_historical=False,
                boundary_geojson=geometry,
                start_date=(end_date - timedelta(days=365)).isoformat(),
                end_date=end_date.isoformat(),
            )
            if result.get("flood_percentage") is not None:
                result.setdefault("max_flood_percentage", result["flood_percentage"])
                result.setdefault(
                    "max_flood_hazard_percentage", result["flood_percentage"]
                )
                result.setdefault("max_hazard_intensity", result["flood_percentage"])
            return result
        except Exception as exc:
            logger.warning("Sentinel-1 STAC fallback failed: %s", exc)
            return {
                "analysis_status": "PROCESSING_FAILED",
                "satellite_data_available": False,
                "error_message": str(exc),
            }

    @classmethod
    def _open_meteo(cls, lat: float, lon: float) -> Dict[str, Any]:
        try:
            return PublicHazardService.fetch_weather(lat, lon)
        except Exception as exc:
            logger.warning("Open-Meteo live forecast fetch failed: %s", exc)
            return {
                "status": "DATA_UNAVAILABLE",
                "precipitation_24h_mm": None,
                "soil_moisture_pct": None,
                "source": "Open-Meteo",
                "error": str(exc),
            }