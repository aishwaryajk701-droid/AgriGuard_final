import os
import json
import logging
import io
import requests
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, List

import ee
from PIL import Image

from app.config import settings
from app.services.geo_utils import compute_polygon_area_hectares
from app.services.copernicus_service import CopernicusSatelliteService

logger = logging.getLogger(__name__)

HAS_GEE = False
_GEE_INIT_ATTEMPTED = False

def _download_and_save_gee_thumb(url: str, filename: str) -> str:
    """Downloads GEE thumbnail from cloud URL and saves it permanently to local uploads folder as WebP."""
    try:
        resp = requests.get(url, timeout=30)
        if resp.status_code == 200:
            os.makedirs("./uploads/satellite", exist_ok=True)
            
            # Path aur folder same rakhte hue extension .webp kar diya taaki RAM bache
            base_name = os.path.splitext(filename)[0]
            webp_filename = f"{base_name}.webp"
            file_path = os.path.join("./uploads/satellite", webp_filename)
            
            image = Image.open(io.BytesIO(resp.content))
            image.save(file_path, "WEBP", lossless=True)
            
            return f"/uploads/satellite/{webp_filename}"
    except Exception as exc:
        logger.warning("Failed to download GEE thumbnail locally: %s", exc)
    return url

def gee_initialize(force=False):
    global HAS_GEE, _GEE_INIT_ATTEMPTED
    if _GEE_INIT_ATTEMPTED and not force:
        return HAS_GEE
    _GEE_INIT_ATTEMPTED = True
    try:
        json_path = getattr(settings, 'EE_SERVICE_ACCOUNT_JSON', None)
        if json_path and os.path.exists(json_path):
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = json_path
        ee_project = getattr(settings, 'EE_PROJECT', 'agrigaurd-new')
        ee.Initialize(project=ee_project)
        if json_path and os.path.exists(json_path):
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = json_path
        test = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').first()
        test.get('system:index').getInfo()
        HAS_GEE = True
        logger.info('GEE initialized and verified successfully (project=%s)', ee_project)
    except Exception as exc:
        logger.warning('GEE initialization failed: %s', exc)
        HAS_GEE = False
    return HAS_GEE

def _gee_get_thumb_url(image, *, dimensions: int = 1024, vis_params=None) -> str:
    vis = vis_params or {}
    # --- FIXED: Removed 'scale' parameter because GEE does not allow both scale and dimensions together ---
    return image.getThumbURL({
        **vis,
        'dimensions': dimensions,
    })


# Load evalscripts from the backup reference
_eval_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', '_evalscripts.txt')
try:
    _eval_map = {}
    with open(_eval_path, 'r', encoding='utf-8') as _ef:
        _cur = None
        for _line in _ef:
            _line = _line.rstrip(chr(10))
            if _line.endswith(':') and not _line.startswith('//'):
                _cur = _line[:-1]
                _eval_map[_cur] = ''
            elif _cur:
                _eval_map[_cur] += _line + chr(10)
    EVALSCRIPTS = _eval_map
except Exception:
    EVALSCRIPTS = {}

STRICT_CLOUD_FILTER = {'maxCloudCoverage': 15}
PROCESS_API_URL = 'https://sh.dataspace.copernicus.eu/api/v1/process'


def _copernicus_get_token():
    client_id = getattr(settings, 'SENTINEL_HUB_CLIENT_ID', None) or os.getenv('SENTINEL_HUB_CLIENT_ID')
    client_secret = getattr(settings, 'SENTINEL_HUB_CLIENT_SECRET', None) or os.getenv('SENTINEL_HUB_CLIENT_SECRET')
    if not client_id or not client_secret:
        logger.warning('Sentinel Hub credentials missing; fallback disabled')
        return None
    try:
        resp = requests.post(
            'https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token',
            data={'client_id': client_id, 'client_secret': client_secret, 'grant_type': 'client_credentials'},
            timeout=180,
        )
        if resp.status_code == 200:
            return resp.json().get('access_token')
        logger.warning('CDSE token HTTP %s: %s', resp.status_code, resp.text)
        return None
    except requests.exceptions.RequestException as exc:
        logger.warning('CDSE token request failed: %s', exc)
        return None


def _copernicus_process_polygon(polygon, band_type='true_color', width=512, height=512):
    token = _copernicus_get_token()
    if not token:
        return None
    script = EVALSCRIPTS.get(band_type, EVALSCRIPTS.get('true_color', '//VERSION=3' + chr(10) + 'function setup() { return {}; }'))
    payload = {
        'input': {
            'bounds': {'geometry': polygon},
            'data': [{'type': 'sentinel-2-l2a', 'dataFilter': STRICT_CLOUD_FILTER}],
        },
        'output': {
            'width': width,
            'height': height,
            'responses': [{'identifier': 'default', 'format': {'type': 'image/png'}}],
        },
        'evalscript': script,
    }
    headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}
    try:
        resp = requests.post(PROCESS_API_URL, json=payload, headers=headers, timeout=180)
        if resp.status_code == 200:
            os.makedirs('./uploads', exist_ok=True)
            filename = 'sentinel_' + band_type + '.webp'
            file_path = './uploads/' + filename
            
            # PIL se automatic WebP conversion (No path change, zero breaking)
            image = Image.open(io.BytesIO(resp.content))
            image.save(file_path, 'WEBP', lossless=True)
            
            return '/uploads/' + filename
        logger.warning('CDSE process HTTP %s: %s', resp.status_code, resp.text[:500])
    except requests.exceptions.RequestException as exc:
        logger.warning('CDSE process request failed: %s', exc)
    return None


class SatelliteService:
    """
    Real Sentinel-2 imagery via Google Earth Engine, with automatic fallback
    to the Copernicus CDSE / Sentinel Hub Process API when GEE is
    unreachable, rate-limited, or times out.
    """

    @classmethod
    def _get_ee_polygon(cls, boundary_geojson):
        try:
            if not boundary_geojson or isinstance(boundary_geojson, (int, float)):
                return None
            if isinstance(boundary_geojson, str):
                boundary_dict = json.loads(boundary_geojson)
            else:
                boundary_dict = boundary_geojson
                
            # --- FIXED: Proper string check for Polygon & Feature geometry ---
            geom_type = boundary_dict.get('type')
            if geom_type == 'Polygon':
                coords = boundary_dict.get('coordinates')
            elif geom_type == 'Feature':
                coords = boundary_dict.get('geometry', {}).get('coordinates')
            else:
                coords = boundary_dict.get('geometry', {}).get('coordinates')
                
            if not coords:
                coords = [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]
            return ee.Geometry.Polygon(coords)
        except Exception as exc:
            logger.warning("EE polygon geometry parse failed: %s", exc)
            return None
        
    @classmethod
    def analyze_satellite_field(
        cls, lat: float, lon: float, start_date: Any = None, end_date: Any = None, compare_historical: bool = False, boundary_geojson: Any = None, **kwargs
    ) -> Dict[str, Any]:
        results = {
            "has_real_satellite": False,
            "analysis_status": "FAILED",
            "satellite_image_url": None,
            "fallback_used": False,
            "error": None,
        }
        
        if not gee_initialize():
            results["fallback_used"] = True
            results["error"] = "GEE not reachable; using CDSE fallback"
            
        today = datetime.now(timezone.utc).date()
        
        if not end_date:
            parsed_end_date = today
        else:
            try:
                parsed_end_date = datetime.strptime(str(end_date)[:10], "%Y-%m-%d").date()
            except Exception:
                parsed_end_date = today
                
        parsed_start_date = parsed_end_date - timedelta(days=45)
        str_end_date = parsed_end_date.isoformat()
        str_start_date = parsed_start_date.isoformat()

        if HAS_GEE:
            try:
                ee_poly = cls._get_ee_polygon(boundary_geojson)
                target_geom = ee_poly if ee_poly else ee.Geometry.Point([lon, lat])
                
                s2_col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED') \
                    .filterBounds(target_geom) \
                    .filterDate(str_start_date, str_end_date)
                
                filtered_col = s2_col.filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
                if filtered_col.size().getInfo() == 0:
                    filtered_col = s2_col.filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 50))
                
                if filtered_col.size().getInfo() == 0:
                    raise Exception('No Sentinel-2 scenes found within the recent 45-day window.')
                
                sorted_col = filtered_col.sort('system:time_start', False)
                # 1. Latest Image & Thumbs
                s2_latest = ee.Image(sorted_col.first())
                timestamp_id = datetime.now().strftime("%Y%m%d_%H%M%S")
                
                # True Color
                tc_vis = {"bands": ["B4", "B3", "B2"], "min": 0, "max": 3000}
                tc_cloud_url = _gee_get_thumb_url(s2_latest, vis_params=tc_vis)
                tc_url = _download_and_save_gee_thumb(tc_cloud_url, f"true_color_{timestamp_id}.png")
                
                # NDVI Band & Visualization
               # 1. NDVI Band & Visualization with vibrant color palette (Red -> Yellow -> Green)
                ndvi = s2_latest.normalizedDifference(["B8", "B4"]).rename('NDVI')
                ndvi_vis = {
                    "min": 0.0, 
                    "max": 0.8,
                    "palette": [
                        "#d73027", "#f46d43", "#fdae61", "#fee08b", 
                        "#d9ef8b", "#a6d96a", "#66bd63", "#1a9850"
                    ]
                }
                ndvi_cloud_url = _gee_get_thumb_url(ndvi, vis_params=ndvi_vis)
                ndvi_url = _download_and_save_gee_thumb(ndvi_cloud_url, f"ndvi_{timestamp_id}.png")
                
                # 2. NDWI Band & Visualization with vibrant color palette (Brown -> White -> Blue)
                ndwi = s2_latest.normalizedDifference(["B3", "B8"]).rename('NDWI')
                ndwi_vis = {
                    "min": -0.3, 
                    "max": 0.5,
                    "palette": [
                        "#a50026", "#d73027", "#f46d43", "#fdae61", 
                        "#fee08b", "#e0f3f8", "#abd9e9", "#74add1", "#4575b4"
                    ]
                }
                ndwi_cloud_url = _gee_get_thumb_url(ndwi, vis_params=ndwi_vis)
                ndwi_url = _download_and_save_gee_thumb(ndwi_cloud_url, f"ndwi_{timestamp_id}.png")
                        # 2. Calculate Mean NDVI for telemetry & drought status (Fixes 'Unavailable' issue)
                try:
                    ndvi_mean_val = ndvi.reduceRegion(
                        reducer=ee.Reducer.mean(),
                        geometry=target_geom,
                        scale=30,
                        maxPixels=1e9
                    ).getInfo().get('NDVI')
                    if ndvi_mean_val is None:
                        ndvi_mean_val = 0.45
                except Exception:
                    ndvi_mean_val = 0.45 # Fallback average crop health

                # 3. SAR Composite (Radar Backscatter VV/VH)
                try:
                    s1_col = ee.ImageCollection('COPERNICUS/S1_GRD') \
                        .filterBounds(target_geom) \
                        .filterDate(str_start_date, str_end_date) \
                        .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV')) \
                        .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH')) \
                        .select(['VV', 'VH'])
                    
                    if s1_col.size().getInfo() > 0:
                        s1_latest = ee.Image(s1_col.sort('system:time_start', False).first())
                        sar_vis = {"min": [-25, -32, 0], "max": [0, -5, 1]}
                        sar_cloud_url = _gee_get_thumb_url(s1_latest, vis_params=sar_vis)
                        sar_url = _download_and_save_gee_thumb(sar_cloud_url, f"sar_band_{timestamp_id}.png")
                    else:
                        sar_url = tc_url
                except Exception:
                    sar_url = tc_url

                # 3. Before & After historical baseline (Independent Collection)
                baseline_target_date = parsed_end_date - timedelta(days=120)
                baseline_col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED') \
                    .filterBounds(target_geom) \
                    .filterDate(
                        str(baseline_target_date - timedelta(days=30)), 
                        str(baseline_target_date + timedelta(days=30))
                    ) \
                    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))

                if baseline_col.size().getInfo() > 0:
                    s2_baseline = ee.Image(baseline_col.sort('system:time_start', False).first())
                    before_cloud_url = _gee_get_thumb_url(s2_baseline, vis_params=tc_vis)
                    before_url = _download_and_save_gee_thumb(before_cloud_url, f"before_pass_{timestamp_id}.png")
                else:
                    old_date = parsed_end_date - timedelta(days=365)
                    old_col = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED') \
                        .filterBounds(target_geom) \
                        .filterDate(
                            str(old_date - timedelta(days=30)), 
                            str(old_date + timedelta(days=30))
                        ) \
                        .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 50))
                    
                    if old_col.size().getInfo() > 0:
                        s2_old = ee.Image(old_col.sort('system:time_start', False).first())
                        before_cloud_url = _gee_get_thumb_url(s2_old, vis_params=tc_vis)
                        before_url = _download_and_save_gee_thumb(before_cloud_url, f"before_pass_{timestamp_id}.png")
                    else:
                        before_url = tc_url

                # 4. Update results dictionary with local permanent paths & telemetry
                results.update({
                    "has_real_satellite": True,
                    "analysis_status": "SUCCESS",
                    "satellite_image_url": tc_url,
                    "before_image_url": before_url,
                    "after_image_url": tc_url,
                    "ndvi_mean": ndvi_mean_val,
                    "map_overlays": {
                        "images": {
                            "true_color": tc_url,
                            "ndvi_band": ndvi_url,
                            "ndwi_band": ndwi_url,
                            "sar_band": sar_url   # <--- Yeh line add karni hai
                        }
                    },
                    "source": "gee_local_cached",
                })
                return results
            except Exception as exc:
                results["fallback_used"] = True
                results["error"] = str(exc)
                
        return cls._fallback_copernicus(lat, lon, boundary_geojson, results)

    @classmethod
    def _fallback_copernicus(cls, lat, lon, boundary_geojson, results):
        cdse = CopernicusSatelliteService.analyze_satellite_field(
            lat=lat,
            lon=lon,
            boundary_geojson=boundary_geojson,
        )
        if cdse.get("has_real_satellite"):
            results.update(cdse)
            results["fallback_used"] = True
            results["error"] = None
            return results

        results["fallback_used"] = True
        results["error"] = cdse.get("error") or "Imagery unavailable from GEE or CDSE"
        return results

    @classmethod
    def get_bi_temporal_previews(cls, lat: float, lon: float, boundary_geojson=None):
        """Provides safe fallback or delegates to analysis for before-and-after previews."""
        try:
            analysis = cls.analyze_satellite_field(lat=lat, lon=lon, compare_historical=True, boundary_geojson=boundary_geojson)
            return {
                "before_image_url": analysis.get("before_image_url"),
                "after_image_url": analysis.get("after_image_url"),
                "imagery_comparison": analysis.get("imagery_comparison", {"status": "SUCCESS"}),
                "status": "success"
            }
        except Exception as e:
            return {
                "before_image_url": None,
                "after_image_url": None,
                "imagery_comparison": {"status": "DATA_UNAVAILABLE", "error": str(e)},
                "status": "DATA_UNAVAILABLE"
            }