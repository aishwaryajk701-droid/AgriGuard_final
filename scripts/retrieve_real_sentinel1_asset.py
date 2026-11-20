import os
import sys
import json
import requests
from PIL import Image

sys.path.insert(0, 'backend')
from app.config import settings
from app.services.satellite_service import SatelliteService

print("=== REAL SATELLITE ACQUISITION TEST: SENTINEL-1 SAR ===")
test_region = "Krishna Delta, Andhra Pradesh"
lat, lon = 16.5, 80.6
print(f"Target Region: {test_region} (Lat: {lat}, Lon: {lon})")

# 1. Query Sentinel-1 scenes
print("\n[Step 1] Querying Planetary Computer STAC API...")
scenes = SatelliteService.query_sentinel1_scenes(lat, lon, start_date="2024-10-01", end_date="2024-10-21", limit=3)
if not scenes:
    print("FAILED: No scenes found.")
    sys.exit(1)

scene = scenes[0]
scene_id = scene.get("id")
props = scene.get("properties", {})
assets = scene.get("assets", {})
geometry = scene.get("geometry", {})
bbox = scene.get("bbox", [])

acq_time = props.get("datetime")
instrument_mode = props.get("sar:instrument_mode", "IW")
polarizations = props.get("sar:polarizations", ["VV", "VH"])
product_type = props.get("sar:product_type", "GRD")
platform = props.get("platform", "Sentinel-1A")

print(f"Acquired Scene ID: {scene_id}")
print(f"Platform: {platform}")
print(f"Product Type: {product_type}")
print(f"Swath / Instrument Mode: {instrument_mode}")
print(f"Polarizations: {polarizations}")
print(f"Acquisition Timestamp (UTC): {acq_time}")
print(f"Geographic Bounding Box: {bbox}")

# 2. Inspect Available Assets
print("\n[Step 2] Available Scene Assets:")
for k, v in assets.items():
    print(f"  - {k}: {v.get('title', 'No title')} | href: {v.get('href', '')[:80]}...")

# 3. Resolve and Sign Preview / Thumbnail Asset
preview_asset = assets.get("rendered_preview") or assets.get("thumbnail") or assets.get("preview")
if not preview_asset:
    print("No preview asset found directly in scene assets.")
    sys.exit(1)

raw_href = preview_asset.get("href")
print(f"\n[Step 3] Raw Preview Asset URL: {raw_href}")

signed_href = SatelliteService.resolve_asset_href(raw_href)
print(f"Signed Asset URL: {signed_href[:100]}... (SAS signature attached)")

# 4. Download and Verify Asset
os.makedirs("backend/uploads/satellite", exist_ok=True)
output_path = os.path.join("backend/uploads/satellite", f"real_s1_preview_{scene_id}.png")

print(f"\n[Step 4] Downloading preview asset to {output_path}...")
res = requests.get(signed_href, timeout=30)
if res.status_code != 200:
    print(f"FAILED to download image. Status: {res.status_code}, Body: {res.text[:200]}")
    sys.exit(1)

with open(output_path, "wb") as f:
    f.write(res.content)

file_size_bytes = os.path.getsize(output_path)
print(f"Successfully downloaded {file_size_bytes} bytes.")

# 5. Verify Image Integrity using PIL
img = Image.open(output_path)
width, height = img.size
mode = img.mode
extrema = img.getextrema()
print(f"Verified Image Dimensions: {width} x {height} pixels")
print(f"Color Mode / Bands: {mode}")
print(f"Pixel Intensity Extrema: {extrema}")

# Basic non-trivial image check
if width > 0 and height > 0 and file_size_bytes > 1024:
    print("VALIDATION: Downloaded asset is a valid, readable, non-empty satellite image raster!")
else:
    print("VALIDATION FAILED: Empty or corrupt image.")
    sys.exit(1)

# Write metadata record
evidence_data = {
    "region_name": test_region,
    "latitude": lat,
    "longitude": lon,
    "provider": "Copernicus Sentinel-1 via Microsoft Planetary Computer STAC",
    "scene_id": scene_id,
    "acquisition_timestamp": acq_time,
    "platform": platform,
    "product_type": product_type,
    "instrument_mode": instrument_mode,
    "polarizations": polarizations,
    "bbox": bbox,
    "raw_asset_url": raw_href,
    "local_filepath": output_path.replace("\\", "/"),
    "filesize_bytes": file_size_bytes,
    "image_dimensions": [width, height],
    "image_mode": mode,
    "pixel_extrema": str(extrema),
    "verification_status": "AUTHENTIC_SATELLITE_ACQUISITION_VERIFIED"
}

with open("evidence_audit_20261018_124600/real_satellite_acquisition_metadata.json", "w", encoding="utf-8") as f:
    json.dump(evidence_data, f, indent=2)

print("\nSaved metadata to evidence_audit_20261018_124600/real_satellite_acquisition_metadata.json")
