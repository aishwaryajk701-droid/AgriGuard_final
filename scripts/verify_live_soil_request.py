import os
import sys
import json
import time
import requests
from datetime import datetime, timezone

# Ensure backend root is on sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.soil_service import SoilService, clear_soil_caches

def run_real_soil_verification():
    clear_soil_caches()
    
    # Test Location: Agricultural field in Ludhiana district, Punjab, India (Indo-Gangetic alluvial plain)
    # Coordinates: 30.9010 N, 75.8573 E
    lat = 30.9010
    lon = 75.8573
    test_location_name = "Ludhiana Agricultural Belt, Punjab, India"
    
    evidence_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "evidence_audit_20261018_124600", "soil_analysis_verification_20261020_100000"))
    os.makedirs(evidence_dir, exist_ok=True)
    
    print(f"=== Running Real Live Soil Data Request ===")
    print(f"Location: {test_location_name} ({lat}, {lon})")
    
    # 1. Direct ISRIC SoilGrids REST API request
    soilgrids_base_url = "https://rest.isric.org/soilgrids/v2.0/properties/query"
    sg_params = {
        "lat": lat,
        "lon": lon,
        "property": ["phh2o", "nitrogen", "soc", "clay", "sand", "silt", "cec", "bdod"],
        "depth": ["0-5cm", "5-15cm"]
    }
    
    t0_sg = time.time()
    sg_status = None
    sg_headers = {}
    sg_url = soilgrids_base_url
    sg_json = {}
    sg_error = None
    try:
        sg_response = requests.get(soilgrids_base_url, params=sg_params, timeout=10)
        sg_status = sg_response.status_code
        sg_headers = dict(sg_response.headers)
        sg_url = sg_response.url
        if sg_response.status_code == 200:
            sg_json = sg_response.json()
        else:
            sg_error = f"HTTP {sg_response.status_code} ({sg_response.text[:200]})"
    except Exception as e:
        sg_error = f"{type(e).__name__}: {e}"
    t1_sg = time.time()
    sg_latency_sec = round(t1_sg - t0_sg, 3)
    
    print(f"ISRIC SoilGrids status: {sg_status or 'ERROR'} in {sg_latency_sec}s (Error: {sg_error})")
    
    # 2. Direct Open-Meteo Land Surface API request
    open_meteo_url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&hourly=soil_temperature_0cm,soil_moisture_0_to_1cm,soil_moisture_1_to_3cm,soil_moisture_3_to_9cm"
        f"&current=temperature_2m,relative_humidity_2m,precipitation"
    )
    
    t0_om = time.time()
    om_status = None
    om_headers = {}
    om_json = {}
    om_error = None
    try:
        om_response = requests.get(open_meteo_url, timeout=20)
        om_status = om_response.status_code
        om_headers = dict(om_response.headers)
        if om_response.status_code == 200:
            om_json = om_response.json()
        else:
            om_error = f"HTTP {om_response.status_code}"
    except Exception as e:
        om_error = f"{type(e).__name__}: {e}"
    t1_om = time.time()
    om_latency_sec = round(t1_om - t0_om, 3)
    
    print(f"Open-Meteo status: {om_status or 'ERROR'} in {om_latency_sec}s (Error: {om_error})")
    
    # 3. Full SoilService analysis
    t0_svc = time.time()
    analysis_res = SoilService.analyze_soil_after_flood(
        lat=lat,
        lon=lon,
        flood_percentage=0.0,
        flood_status="None",
        satellite_status="SUCCESS"
    )
    t1_svc = time.time()
    svc_latency_sec = round(t1_svc - t0_svc, 3)
    
    # Extract properties & units from raw SoilGrids
    raw_properties_audit = []
    if "properties" in sg_json and "layers" in sg_json["properties"]:
        for layer in sg_json["properties"]["layers"]:
            name = layer.get("name")
            unit_measure = layer.get("unit_measure", {})
            mapped_units = unit_measure.get("mapped_units")
            d_factor = unit_measure.get("d_factor")
            target_units = unit_measure.get("target_units")
            depths_info = []
            for d in layer.get("depths", []):
                depths_info.append({
                    "label": d.get("label"),
                    "mean_raw": d.get("values", {}).get("mean"),
                    "uncertainty": d.get("values", {}).get("uncertainty")
                })
            raw_properties_audit.append({
                "layer_name": name,
                "mapped_units": mapped_units,
                "d_factor": d_factor,
                "target_units": target_units,
                "depths": depths_info
            })
            
    # Extract Open-Meteo moisture readings
    om_readings = {}
    if "hourly" in om_json:
        m0_1 = om_json["hourly"].get("soil_moisture_0_to_1cm", [])[:5]
        m1_3 = om_json["hourly"].get("soil_moisture_1_to_3cm", [])[:5]
        m3_9 = om_json["hourly"].get("soil_moisture_3_to_9cm", [])[:5]
        om_readings = {
            "first_5_hours_soil_moisture_0_to_1cm_m3_m3": m0_1,
            "first_5_hours_soil_moisture_1_to_3cm_m3_m3": m1_3,
            "first_5_hours_soil_moisture_3_to_9cm_m3_m3": m3_9,
            "units": om_json.get("hourly_units", {})
        }
        
    audit_record = {
        "audit_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "test_location": {
            "name": test_location_name,
            "latitude": lat,
            "longitude": lon
        },
        "isric_soilgrids_request": {
            "endpoint_url": sg_url,
            "http_status": sg_status,
            "latency_seconds": sg_latency_sec,
            "response_headers": sg_headers,
            "error": sg_error,
            "layers_returned_count": len(raw_properties_audit),
            "layers_audit": raw_properties_audit
        },
        "open_meteo_request": {
            "endpoint_url": open_meteo_url,
            "http_status": om_status,
            "latency_seconds": om_latency_sec,
            "response_headers": om_headers,
            "error": om_error,
            "readings_audit": om_readings
        },
        "soil_service_processed_output": {
            "latency_seconds": svc_latency_sec,
            "results": analysis_res
        }
    }
    
    out_json_path = os.path.join(evidence_dir, "real_soil_request_audit.json")
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(audit_record, f, indent=2)
    print(f"Saved real soil audit to: {out_json_path}")
    
    return audit_record

if __name__ == "__main__":
    run_real_soil_verification()
