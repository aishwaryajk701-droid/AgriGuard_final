import sys
import numpy as np
sys.path.insert(0, 'backend')
from app.services.satellite_service import SatelliteService

print("Querying Sentinel-2 scenes for Krishna Delta (16.5, 80.6)...")
scenes = SatelliteService.query_sentinel2_scenes(16.5, 80.6, start_date='2024-10-01', end_date='2024-10-22', limit=2)
if not scenes:
    print("No scenes found")
    sys.exit(1)

scene = scenes[0]
print("Scene ID:", scene['id'])
print("Timestamp:", scene.get('properties', {}).get('datetime'))
print("Cloud cover:", scene.get('properties', {}).get('eo:cloud_cover'))
assets = scene.get('assets', {})
for b in ['red', 'nir', 'swir16', 'scl']:
    if b in assets:
        href = assets[b]['href']
        signed = SatelliteService.resolve_asset_href(href)
        print(f"Asset {b}: title={assets[b].get('title')}")
        print(f"  href: {signed[:100]}...")
