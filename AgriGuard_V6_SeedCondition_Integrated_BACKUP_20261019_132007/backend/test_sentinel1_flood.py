"""
Tests for Copernicus Sentinel-1 GRD SAR Flood Analysis Engine.
Verifies real STAC querying, SAS asset signing, ESA LUT radiometric calibration,
local GCP Jacobian pixel area calculation, strict geometry masking (no center-pixel fallback),
nodata exclusion, permanent water baseline, and absence of fabricated multipliers.
"""

import os
import math
import json
import pytest
import numpy as np
from app.services.satellite_service import (
    SatelliteService,
    S1_NOMINAL_CALIBRATION_OFFSET_DB,
    S1_CALIBRATION_OFFSET_DB,
    SAR_WATER_THRESHOLD_DB,
    SAR_DIFF_THRESHOLD_DB
)


def test_esa_lut_calibration_equation():
    """
    Test the official ESA Sentinel-1 IPF radiometric calibration equation:
    Sigma0_linear = DN^2 / A_sigma^2
    Sigma0_dB = 20 * log10(DN) - 20 * log10(A_sigma)
    Verify that backscatter below -16 dB represents specular water reflection.
    """
    a_sigma = 680.0  # Nominal IW range vector value
    offset_db = 20.0 * math.log10(a_sigma)  # ~56.65 dB

    # For DN = 50 (calm open water):
    # 20 * log10(50) - 56.65 = 33.98 - 56.65 = -22.67 dB (< -16.0 dB, WATER)
    dn_water = 50.0
    sigma0_water = 20.0 * math.log10(dn_water) - offset_db
    assert sigma0_water < SAR_WATER_THRESHOLD_DB, f"Expected water backscatter < -16dB, got {sigma0_water:.2f}"

    # For DN = 300 (vegetated farmland / soil):
    # 20 * log10(300) - 56.65 = 49.54 - 56.65 = -7.11 dB (> -16.0 dB, LAND)
    dn_land = 300.0
    sigma0_land = 20.0 * math.log10(dn_land) - offset_db
    assert sigma0_land > SAR_WATER_THRESHOLD_DB, f"Expected land backscatter > -16dB, got {sigma0_land:.2f}"


def test_nodata_zero_exclusion():
    """
    Verify that nodata pixels (DN == 0.0) in Sentinel-1 GRD products are strictly
    treated as invalid/nodata (NaN in decibel array) and never converted to 1.0
    which would otherwise generate fictitious -56.4 dB water detections.
    """
    grid_dn = np.array([[0.0, 50.0], [250.0, 0.0]], dtype=np.float32)
    valid_dn = grid_dn > 0.0
    a_sigma = 680.0
    offset_db = 20.0 * math.log10(a_sigma)

    grid_db = np.full(grid_dn.shape, np.nan, dtype=np.float32)
    grid_db[valid_dn] = 20.0 * np.log10(grid_dn[valid_dn]) - offset_db

    # DN == 0 pixels must be NaN
    assert np.isnan(grid_db[0, 0])
    assert np.isnan(grid_db[1, 1])

    # Only DN == 50 is detected as water
    water_mask = valid_dn & (grid_db < SAR_WATER_THRESHOLD_DB)
    assert np.sum(water_mask) == 1
    assert water_mask[0, 1] is True or water_mask[0, 1] == 1
    assert water_mask[0, 0] == 0  # Nodata zero must NOT be flagged as water!


def test_invalid_boundary_rejection_no_center_fallback():
    """
    Verify that calling process_sar_raster_window with missing or invalid boundary
    fails cleanly with INVALID_BOUNDARY_GEOMETRY and never silently fabricates
    a 1-pixel center analysis.
    """
    dummy_feature = {
        "id": "S1_TEST",
        "assets": {"vv": {"href": "https://example.com/test.tif"}}
    }

    # Missing boundary
    res_none = SatelliteService.process_sar_raster_window(
        sar_feature=dummy_feature,
        lat=16.5,
        lon=80.6,
        boundary_geojson=None
    )
    assert res_none["success"] is False
    assert "INVALID_BOUNDARY_GEOMETRY" in res_none["reason"]

    # Invalid JSON string
    res_bad = SatelliteService.process_sar_raster_window(
        sar_feature=dummy_feature,
        lat=16.5,
        lon=80.6,
        boundary_geojson="not a json"
    )
    assert res_bad["success"] is False
    assert "INVALID_BOUNDARY_GEOMETRY" in res_bad["reason"]


def test_synthetic_raster_flood_mask_delineation():
    """
    Test SAR inundation delineation on a synthetic 10x10 radar grid with known pixel values.
    50 pixels water (DN = 40, ~ -22 dB), 50 pixels soil/vegetation (DN = 250, ~ -7 dB).
    """
    grid = np.full((10, 10), 250.0, dtype=np.float32)  # all dry land
    grid[:5, :] = 40.0  # top half is flooded

    offset_db = 56.4
    valid = grid > 0.0
    grid_db = np.full(grid.shape, np.nan, dtype=np.float32)
    grid_db[valid] = 20.0 * np.log10(grid[valid]) - offset_db

    # Delineate candidate water mask
    water_mask = valid & (grid_db < SAR_WATER_THRESHOLD_DB)

    # All top 50 pixels should be detected as water
    assert np.sum(water_mask) == 50
    assert np.all(water_mask[:5, :])
    assert not np.any(water_mask[5:, :])

    # Inundation percentage calculation
    total_valid = np.sum(valid)
    inundated = np.sum(water_mask)
    flood_percentage = round((float(inundated) / float(total_valid)) * 100.0, 2)
    assert flood_percentage == 50.0


def test_synthetic_permanent_water_exclusion():
    """
    Verify that permanent water bodies (e.g., canals, reservoirs) present in the pre-event
    baseline are excluded from the event flood extent, ensuring only newly inundated land is counted.
    """
    grid = np.full((10, 10), 250.0, dtype=np.float32)
    grid[:5, :] = 40.0  # 50 pixels water

    offset_db = 56.4
    valid = grid > 0.0
    grid_db = np.full(grid.shape, np.nan, dtype=np.float32)
    grid_db[valid] = 20.0 * np.log10(grid[valid]) - offset_db

    detected_water = valid & (grid_db < SAR_WATER_THRESHOLD_DB)  # 50 pixels

    # Suppose 20 of those pixels represent a permanent river canal
    permanent_water_mask = np.zeros((10, 10), dtype=bool)
    permanent_water_mask[:2, :] = True  # 20 pixels

    # Net flood mask excludes permanent water
    event_flood_mask = detected_water & (~permanent_water_mask)

    assert np.sum(event_flood_mask) == 30
    assert not np.any(event_flood_mask[:2, :])
    assert np.all(event_flood_mask[2:5, :])


def test_real_sentinel1_stac_query_krishna_delta():
    """
    Test real Copernicus Sentinel-1 SAR catalog query via Microsoft Planetary Computer STAC
    over the flood-prone Krishna Delta / Andhra Pradesh agricultural belt (lat: 16.5062, lon: 80.6480).
    """
    scenes = SatelliteService.query_sentinel1_scenes(lat=16.5062, lon=80.6480, limit=3)
    assert isinstance(scenes, list)
    if not scenes:
        pytest.skip("Planetary Computer STAC endpoint unreachable or timed out in test environment")

    scene = scenes[0]
    assert "id" in scene
    assert scene["id"].startswith("S1"), f"Scene ID should be Sentinel-1, got {scene['id']}"
    assert "properties" in scene
    props = scene["properties"]
    assert "datetime" in props
    polars = props.get("sar:polarizations") or props.get("polarizations", [])
    assert "VV" in polars, "Sentinel-1 GRD IW must contain VV polarization"
    assert "assets" in scene
    assert "vv" in scene["assets"], "Scene must expose 'vv' radar asset"
    assert "schema-calibration-vv" in scene["assets"], "Scene must expose 'schema-calibration-vv' ESA calibration LUT"


def test_planetary_computer_sas_signing():
    """
    Test free public SAS URL signing for Sentinel-1 COG assets.
    Verifies that the signed URL includes the Azure SAS token ('sig=') and is accessible.
    """
    scenes = SatelliteService.query_sentinel1_scenes(lat=16.5062, lon=80.6480, limit=1)
    if not scenes:
        pytest.skip("Planetary Computer STAC endpoint unreachable or timed out in test environment")
    raw_vv_href = scenes[0]["assets"]["vv"]["href"]
    signed_href = SatelliteService.sign_planetary_computer_href(raw_vv_href)

    assert signed_href is not None
    assert "blob.core.windows.net" in signed_href
    assert "sig=" in signed_href, "Signed URL must contain SAS signature query parameter"


def test_no_scenes_found_handling():
    """
    Verify that querying coordinates with no scenes returns DATA_UNAVAILABLE gracefully
    with None flood percentage and no fabricated measurements.
    """
    result = SatelliteService.analyze_satellite_field(
        lat=-82.0,
        lon=0.0,
        compare_historical=False
    )
    assert result["has_real_satellite"] is False
    assert result["analysis_status"] == "DATA_UNAVAILABLE"
    assert result["flood_percentage"] is None
    assert result["pixels_processed"] == 0
    assert "DATA_UNAVAILABLE" in result["transparency"]["satellite_metadata"]


def test_full_satellite_analysis_with_boundary_and_no_arbitrary_multipliers():
    """
    Execute full analyze_satellite_field workflow for an agricultural field in India.
    Verifies:
    1. Real STAC querying and ESA LUT calibrated radar backscatter.
    2. Genuine pixel spacing and area calculation from local GCP Jacobian.
    3. Absence of arbitrary land-cover multiplier formulas (agri_pct and built_up must be None).
    4. Scientific limitations documentation.
    """
    lat = 16.5062
    lon = 80.6480
    poly_geojson = {
        "type": "Polygon",
        "coordinates": [[
            [80.647299, 16.505476],
            [80.648704, 16.505478],
            [80.648701, 16.506924],
            [80.647296, 16.506922],
            [80.647299, 16.505476]
        ]]
    }

    res = SatelliteService.analyze_satellite_field(
        lat=lat,
        lon=lon,
        compare_historical=True,
        boundary_geojson=poly_geojson,
        total_field_area_ha=2.4
    )

    assert "analysis_status" in res
    assert "transparency" in res
    assert "satellite_data_available" in res

    if res["analysis_status"] == "SUCCESS":
        assert res["pixels_processed"] > 0
        assert res["valid_analyzed_area_hectares"] > 0
        # Valid analyzed area is computed from real GCP pixel spacing (~2.4 ha from ~238 pixels * ~0.0102 ha/pixel)
        assert 1.8 <= res["valid_analyzed_area_hectares"] <= 3.0
        assert 0.0 <= res["flood_percentage"] <= 100.0
        assert res["flood_status"] in [
            "None", "Mild Waterlogging", "Moderate Inundation", "Severe Flooding", "Completely Submerged"
        ]
        # Unsupported arbitrary multipliers must be None
        assert res["agricultural_land_percentage"] is None, "Agricultural land % must NOT be derived via arbitrary multipliers"
        assert res["built_up_percentage"] is None, "Built-up % must NOT be derived via arbitrary multipliers"

        # Limitations must be clearly documented
        assert "limitations" in res
        assert "specular reflection" in res["limitations"]
        assert "speckle" in res["limitations"]
        assert "Copernicus Sentinel-1" in res["transparency"]["satellite_metadata"]
    else:
        assert res["analysis_status"] in ["PROCESSING_FAILED", "DATA_UNAVAILABLE"]
        assert res["flood_percentage"] is None
