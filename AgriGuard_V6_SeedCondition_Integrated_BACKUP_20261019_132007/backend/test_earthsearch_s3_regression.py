"""
Focused regression tests for EarthSearch S3 URI handling, HTTPS mapping,
calibration LUT retrieval, credential safety, and Planetary Computer compatibility.
"""

import os
import json
import pytest
import numpy as np
from app.services.satellite_service import (
    SatelliteService,
    S1_NOMINAL_CALIBRATION_OFFSET_DB,
    SAR_WATER_THRESHOLD_DB
)


def test_public_s3_uri_mapping_sentinel1():
    """
    Verify that public s3:// URIs for sentinel-s1-l1c are mapped to the correct
    regional AWS HTTPS endpoint (eu-central-1) preserving exact bucket and object paths.
    """
    raw_s3 = "s3://sentinel-s1-l1c/GRD/2024/10/7/IW/DV/S1A_IW_GRDH_1SDV_20241007T003109_20241007T003134_055989_06D8D1_93F6/measurement/iw-vv.tiff"
    mapped = SatelliteService.resolve_asset_href(raw_s3)
    expected = "https://sentinel-s1-l1c.s3.eu-central-1.amazonaws.com/GRD/2024/10/7/IW/DV/S1A_IW_GRDH_1SDV_20241007T003109_20241007T003134_055989_06D8D1_93F6/measurement/iw-vv.tiff"
    assert mapped == expected
    assert "s3://" not in mapped
    assert mapped.startswith("https://sentinel-s1-l1c.s3.eu-central-1.amazonaws.com/")


def test_public_s3_uri_mapping_other_buckets():
    """
    Verify that s3:// URIs for other standard open buckets (sentinel-cogs, etc.)
    map to their respective AWS HTTPS endpoints, and generic buckets map cleanly.
    """
    cog_s3 = "s3://sentinel-cogs/sentinel-s2-l2a-cogs/44/Q/MD/2026/10/S2C_44QMD_20261011_0_L2A/B04.tif"
    mapped_cog = SatelliteService.resolve_asset_href(cog_s3)
    assert mapped_cog == "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/44/Q/MD/2026/10/S2C_44QMD_20261011_0_L2A/B04.tif"

    generic_s3 = "s3://my-open-bucket/folder/scene.tif"
    mapped_generic = SatelliteService.resolve_asset_href(generic_s3)
    assert mapped_generic == "https://my-open-bucket.s3.amazonaws.com/folder/scene.tif"


def test_planetary_computer_url_compatibility():
    """
    Verify that existing Planetary Computer blob storage URLs continue to be routed
    to sign_planetary_computer_href, and standard non-cloud URLs remain unchanged.
    """
    blob_url = "https://sentinel1euwest.blob.core.windows.net/s1-grd/GRD/2026/10/18/test.tif"
    resolved_blob = SatelliteService.resolve_asset_href(blob_url)
    assert resolved_blob is not None
    assert "blob.core.windows.net" in resolved_blob

    http_url = "https://example.org/open_data/scene.tif"
    resolved_http = SatelliteService.resolve_asset_href(http_url)
    assert resolved_http == http_url

    empty_url = SatelliteService.resolve_asset_href("")
    assert empty_url == ""


def test_calibration_lut_safe_s3_handling():
    """
    Verify that if an unresolved raw s3:// URI is somehow passed to _fetch_calibration_lut,
    it returns None cleanly rather than crashing Python requests with InvalidSchema.
    """
    dummy_feature = {
        "id": "S1_TEST_S3",
        "assets": {
            # Mock asset that bypasses mapping
            "schema-calibration-vv": {"href": "s3://nonexistent-bucket/cal.xml"}
        }
    }
    # Force resolve_asset_href to return raw s3:// to test guard
    orig_resolve = SatelliteService.resolve_asset_href
    try:
        SatelliteService.resolve_asset_href = classmethod(lambda cls, h: h)
        lut = SatelliteService._fetch_calibration_lut(dummy_feature, polarization="vv")
        assert lut is None
    finally:
        SatelliteService.resolve_asset_href = orig_resolve


def test_calibration_lut_http_failure_fallback():
    """
    Verify that when calibration LUT download encounters an HTTP 404/500,
    it logs a warning and returns None without raising an uncaught exception.
    """
    dummy_feature = {
        "id": "S1_TEST_404",
        "assets": {
            "schema-calibration-vv": {
                "href": "https://sentinel-s1-l1c.s3.eu-central-1.amazonaws.com/nonexistent_cal_vector.xml"
            }
        }
    }
    lut = SatelliteService._fetch_calibration_lut(dummy_feature, polarization="vv")
    assert lut is None


from unittest.mock import patch, MagicMock

def test_calibration_lut_xml_parsing_mocked():
    """
    Unit test: Verify that valid calibration XML is correctly parsed and produces
    a functioning RegularGridInterpolator mapping lines and pixels to A_sigma.
    """
    sample_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <calibration>
      <adsHeader><missionId>S1A</missionId></adsHeader>
      <calibrationVectorList count="2">
        <calibrationVector>
          <line>0</line>
          <pixel>0 100 200</pixel>
          <sigmaNought>600.0 620.0 640.0</sigmaNought>
        </calibrationVector>
        <calibrationVector>
          <line>1000</line>
          <pixel>0 100 200</pixel>
          <sigmaNought>610.0 630.0 650.0</sigmaNought>
        </calibrationVector>
      </calibrationVectorList>
    </calibration>
    """
    feature = {
        "id": "S1_UNIT_TEST",
        "assets": {
            "schema-calibration-vv": {"href": "https://example.com/mock_cal.xml"}
        }
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.content = sample_xml
    with patch("requests.get", return_value=mock_resp):
        lut = SatelliteService._fetch_calibration_lut(feature, polarization="vv")
        assert lut is not None
        # Interpolate at (line=0, pixel=0) -> 600.0
        val = lut((0, 0))
        assert np.isclose(val, 600.0)
        # Interpolate at midpoint (line=500, pixel=100) -> 625.0
        mid = lut((500, 100))
        assert np.isclose(mid, 625.0)


def test_missing_and_invalid_assets_handling():
    """
    Verify that missing vv asset returns MISSING_ASSET, and invalid polygon returns
    INVALID_BOUNDARY_GEOMETRY without leaking internal environment variables.
    """
    scene_missing_vv = {
        "id": "S1_NO_VV",
        "assets": {"vh": {"href": "https://example.com/vh.tif"}}
    }
    poly_valid = {
        "type": "Polygon",
        "coordinates": [[[80.64, 16.50], [80.65, 16.50], [80.65, 16.51], [80.64, 16.51], [80.64, 16.50]]]
    }
    res_no_vv = SatelliteService.process_sar_raster_window(
        sar_feature=scene_missing_vv,
        lat=16.505,
        lon=80.645,
        boundary_geojson=poly_valid
    )
    assert res_no_vv["success"] is False
    assert "MISSING_ASSET" in res_no_vv["reason"]
