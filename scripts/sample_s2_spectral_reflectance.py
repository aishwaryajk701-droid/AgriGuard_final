import sys
import json
import numpy as np
import rasterio
from rasterio.windows import Window
from rasterio.warp import transform

sys.path.insert(0, 'backend')
from app.services.satellite_service import SatelliteService

print("=== SENTINEL-2 L2A SPECTRAL REFLECTANCE EXTRACTION ===")
target_lat = 16.500
target_lon = 80.600
print(f"Target Coordinate: {target_lat} N, {target_lon} E")

# 1. Query scene
scenes = SatelliteService.query_sentinel2_scenes(target_lat, target_lon, start_date='2024-10-01', end_date='2024-10-22', limit=1)
if not scenes:
    print("No Sentinel-2 scene found.")
    sys.exit(1)

scene = scenes[0]
scene_id = scene.get("id")
props = scene.get("properties", {})
assets = scene.get("assets", {})
timestamp = props.get("datetime")
cloud_cover = props.get("eo:cloud_cover")

print(f"Scene ID: {scene_id}")
print(f"Acquisition Timestamp: {timestamp}")
print(f"Scene Cloud Cover: {cloud_cover:.2f}%")

# 2. Extract band URLs
red_url = SatelliteService.resolve_asset_href(assets['red']['href'])
nir_url = SatelliteService.resolve_asset_href(assets['nir']['href'])
swir_url = SatelliteService.resolve_asset_href(assets['swir16']['href'])
scl_url = SatelliteService.resolve_asset_href(assets['scl']['href'])

env_kwargs = {"AWS_NO_SIGN_REQUEST": "YES", "AWS_REGION": "us-west-2"}

# 3. Read window around target point
with rasterio.Env(**env_kwargs):
    # Open Red (10m) to get CRS and transform
    with rasterio.open(red_url) as src_red, \
         rasterio.open(nir_url) as src_nir, \
         rasterio.open(swir_url) as src_swir, \
         rasterio.open(scl_url) as src_scl:

        print(f"Red CRS: {src_red.crs}, Dimensions: {src_red.width}x{src_red.height}")
        print(f"NIR CRS: {src_nir.crs}, Dimensions: {src_nir.width}x{src_nir.height}")
        print(f"SWIR-16 CRS: {src_swir.crs}, Dimensions: {src_swir.width}x{src_nir.height}")
        print(f"SCL CRS: {src_scl.crs}")

        # Reproject WGS84 lat/lon to raster native UTM CRS (EPSG:32644)
        xs, ys = transform({'init': 'epsg:4326'}, src_red.crs, [target_lon], [target_lat])
        px_x, px_y = ~src_red.transform * (xs[0], ys[0])
        col = int(round(px_x))
        row = int(round(px_y))
        print(f"Target coordinate in Red Band 10m raster: Row={row}, Col={col}")

        # Extract 5x5 window (50m x 50m agricultural footprint)
        win_size = 5
        win = Window(col - win_size // 2, row - win_size // 2, win_size, win_size)

        red_dn = src_red.read(1, window=win).astype(np.float32)
        nir_dn = src_nir.read(1, window=win).astype(np.float32)

        # Reproject to 20m SWIR and SCL grid
        px_x_20, px_y_20 = ~src_swir.transform * (xs[0], ys[0])
        col_20 = int(round(px_x_20))
        row_20 = int(round(px_y_20))
        win_20 = Window(col_20 - 1, row_20 - 1, 3, 3)

        swir_dn = src_swir.read(1, window=win_20).astype(np.float32)
        scl_val = src_scl.read(1, window=win_20).astype(np.uint8)

print("\n--- RAW RASTER EXTRACTION RESULTS ---")
print(f"Red DN (Band 4, 10m): mean={np.mean(red_dn):.1f}, min={np.min(red_dn):.1f}, max={np.max(red_dn):.1f}")
print(f"NIR DN (Band 8, 10m): mean={np.mean(nir_dn):.1f}, min={np.min(nir_dn):.1f}, max={np.max(nir_dn):.1f}")
print(f"SWIR DN (Band 11, 20m): mean={np.mean(swir_dn):.1f}, min={np.min(swir_dn):.1f}, max={np.max(swir_dn):.1f}")
print(f"SCL Scene Classification Classes: {np.unique(scl_val).tolist()} (4=Vegetation, 5=Bare Soil)")

# 4. Reflectance Scaling (ESA L2A standard scale factor: 1/10000.0)
scale = 1.0 / 10000.0
red_rho = np.mean(red_dn) * scale
nir_rho = np.mean(nir_dn) * scale
swir_rho = np.mean(swir_dn) * scale

print("\n--- CALIBRATED SURFACE REFLECTANCE (BOA) ---")
print(f"Red Reflectance (Band 4): {red_rho:.4f}")
print(f"NIR Reflectance (Band 8): {nir_rho:.4f}")
print(f"SWIR Reflectance (Band 11): {swir_rho:.4f}")

# 5. Physical Drought and Vegetation Indices
ndvi = (nir_rho - red_rho) / (nir_rho + red_rho)
ndwi = (nir_rho - swir_rho) / (nir_rho + swir_rho)
print(f"\nCalculated Genuine NDVI: {ndvi:.4f}")
print(f"Calculated Genuine NDWI: {ndwi:.4f}")

evidence = {
    "scene_id": scene_id,
    "timestamp": timestamp,
    "cloud_cover_pct": cloud_cover,
    "target_coord": [target_lat, target_lon],
    "utm_crs": str(src_red.crs),
    "scl_classes": np.unique(scl_val).tolist(),
    "reflectance_scale_factor": scale,
    "red_band_4_dn_mean": float(np.mean(red_dn)),
    "nir_band_8_dn_mean": float(np.mean(nir_dn)),
    "swir_band_11_dn_mean": float(np.mean(swir_dn)),
    "red_reflectance": round(float(red_rho), 4),
    "nir_reflectance": round(float(nir_rho), 4),
    "swir_reflectance": round(float(swir_rho), 4),
    "calculated_ndvi": round(float(ndvi), 4),
    "calculated_ndwi": round(float(ndwi), 4),
    "vci_provenance": "provisional_modeled_bounds (multi-year optical archive not loaded)"
}

with open("evidence_audit_20261018_124600/sentinel2_spectral_extraction_evidence.json", "w", encoding="utf-8") as f:
    json.dump(evidence, f, indent=2)

print("\nSaved evidence to evidence_audit_20261018_124600/sentinel2_spectral_extraction_evidence.json")
