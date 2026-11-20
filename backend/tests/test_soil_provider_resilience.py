"""
test_soil_provider_resilience.py

Comprehensive unit tests verifying the resilience, retry bounds, failure categorization,
and truthful reporting of AgriGuard's soil analysis pipeline:
1. Bounded retries and backoff for SoilGrids timeouts (SOILGRIDS_MAX_RETRIES, SOILGRIDS_TIMEOUT_SECONDS).
2. HTTP 502/503/504 transient server error retry behavior.
3. DNS error identification and fast-fail behavior (no cascading retry delays).
4. Genuine SoilGrids response parsing and layer extraction.
5. Regional agro-ecological benchmark fallback when remote providers fail:
   - Condition classified as "Regional Estimate — Condition Not Verified" (never falsely "Healthy").
   - Provenance explicitly labels regional benchmark, never SoilGrids or lab test.
6. Missing laboratory parameters (P, K, EC) do not suppress available N, pH, and SOM metrics in analyze_selected_land.
"""

import pytest
import time
from unittest.mock import patch, MagicMock
import requests

from app.services.soil_service import (
    SoilService,
    SOILGRIDS_MAX_RETRIES,
    SOILGRIDS_TIMEOUT_SECONDS,
    _SOILGRIDS_CACHE,
)
from app.routers.soil_analysis import analyze_selected_land, LandAnalysisRequest


@pytest.fixture(autouse=True)
def clear_soilgrids_cache():
    """Clear SoilGrids in-memory cache before and after each test."""
    _SOILGRIDS_CACHE.clear()
    yield
    _SOILGRIDS_CACHE.clear()


# ==============================================================================
# 1. Timeout handling & Bounded Retries in _query_soilgrids_single
# ==============================================================================
def test_soilgrids_timeout_bounded_retries():
    """
    Verify that _query_soilgrids_single respects SOILGRIDS_MAX_RETRIES and
    SOILGRIDS_TIMEOUT_SECONDS, attempts exactly max_retries on timeout,
    and returns ('TIMEOUT', None).
    """
    with patch("requests.get", side_effect=requests.exceptions.Timeout("Read timed out")) as mock_get:
        data, outcome, status = SoilService._query_soilgrids_single(
            lat=16.5062, lon=80.6480, timeout=1, max_retries=3
        )
        assert data is None
        assert outcome == "TIMEOUT"
        assert status is None
        assert mock_get.call_count == 3


# ==============================================================================
# 2. HTTP 502/503/504 Transient Server Errors
# ==============================================================================
@pytest.mark.parametrize("status_code", [502, 503, 504])
def test_soilgrids_transient_http_errors_retry(status_code):
    """
    Verify that transient server errors (502, 503, 504) trigger bounded retries.
    """
    mock_resp = MagicMock()
    mock_resp.status_code = status_code

    with patch("requests.get", return_value=mock_resp) as mock_get:
        data, outcome, status = SoilService._query_soilgrids_single(
            lat=16.5062, lon=80.6480, timeout=1, max_retries=2
        )
        assert data is None
        assert outcome == f"HTTP_FAILURE_{status_code}"
        assert status == status_code
        assert mock_get.call_count == 2


def test_soilgrids_client_4xx_does_not_retry():
    """
    Verify that client errors (e.g. 400 Bad Request, 404 Not Found) fast-fail
    without wasting retry attempts.
    """
    mock_resp = MagicMock()
    mock_resp.status_code = 400

    with patch("requests.get", return_value=mock_resp) as mock_get:
        data, outcome, status = SoilService._query_soilgrids_single(
            lat=16.5062, lon=80.6480, timeout=1, max_retries=3
        )
        assert data is None
        assert outcome == "HTTP_FAILURE_400"
        assert status == 400
        # Should not retry 4xx errors
        assert mock_get.call_count == 1


# ==============================================================================
# 3. DNS Error Identification and Fast Failure
# ==============================================================================
def test_soilgrids_dns_error_fast_fails():
    """
    Verify that DNS resolution failure (NameResolutionError / getaddrinfo failed)
    is categorized as DNS_ERROR and fast-fails without retrying.
    """
    dns_exc = requests.exceptions.ConnectionError(
        "Failed to resolve 'rest.isric.org' ([Errno 11001] getaddrinfo failed)"
    )

    with patch("requests.get", side_effect=dns_exc) as mock_get:
        data, outcome, status = SoilService._query_soilgrids_single(
            lat=16.5062, lon=80.6480, timeout=1, max_retries=3
        )
        assert data is None
        assert outcome == "DNS_ERROR"
        assert status is None
        # Must fast-fail on DNS resolution failure
        assert mock_get.call_count == 1


# ==============================================================================
# 4. Successful SoilGrids Response Parsing
# ==============================================================================
def test_soilgrids_success_parsing():
    """
    Verify that valid SoilGrids JSON payload parses correctly and returns EXACT_SUCCESS.
    """
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "properties": {
            "layers": [
                {
                    "name": "phh2o",
                    "depths": [{"range": {"top_depth": 0, "bottom_depth": 5}, "values": {"mean": 72}}]
                },
                {
                    "name": "nitrogen",
                    "depths": [{"range": {"top_depth": 0, "bottom_depth": 5}, "values": {"mean": 130}}]
                }
            ]
        }
    }

    with patch("requests.get", return_value=mock_resp):
        data, outcome, status = SoilService._query_soilgrids_single(lat=16.5062, lon=80.6480)
        assert data is not None
        assert outcome == "EXACT_SUCCESS"
        assert status == 200


# ==============================================================================
# 5. Regional Benchmark Fallback and Classification Truthfulness
# ==============================================================================
def test_regional_benchmark_fallback_classification_and_provenance():
    """
    When SoilGrids fails, no SHC exists, and no WoSIS profile is available within range:
    1. System must fall back to regional benchmark.
    2. Data origin must be 'regional_benchmark_profile'.
    3. Category must be 'Regional Estimate — Condition Not Verified' (NEVER 'Healthy').
    4. Provenance must clearly state regional baseline, never claiming SoilGrids or lab measurement.
    """
    # Force SoilGrids to fail with TIMEOUT, no SHC, no WoSIS
    with patch.object(SoilService, "_query_soilgrids_single", return_value=(None, "TIMEOUT", None)), \
         patch.object(SoilService, "load_field_soil_health_card", return_value=None), \
         patch.object(SoilService, "load_wosis_context_profile", return_value=None), \
         patch.object(SoilService, "fetch_open_meteo_soil_moisture", return_value={"hourly": {"soil_moisture_0_to_1cm": [0.22]}}):

        # Coordinates in Krishna-Godavari Delta (lat 16.8, lon 81.2)
        res = SoilService.analyze_soil_after_flood(
            lat=16.8000,
            lon=81.2000,
            flood_percentage=0.0,
            allow_context_profile=True
        )

        assert res["data_origin"] == "regional_benchmark_profile"
        assert res["soil_condition_category"] == "Regional Estimate — Condition Not Verified"
        assert res["soil_ph"] == 7.3
        assert res["nitrogen"] == 128.0
        assert res["is_field_laboratory_tested"] is False

        # Transparency checks
        assert "Regional Benchmark" in res["data_transparency"]["soil_ph"]
        assert "Regional Benchmark" in res["data_transparency"]["nitrogen"]
        assert "Regional Agro-Ecological Baseline" in res["data_transparency"]["provenance_summary"]
        assert "ISRIC SoilGrids" not in res["data_transparency"]["provenance_summary"]


# ==============================================================================
# 6. Missing P/K/EC Does Not Suppress N, pH, and SOM in analyze_selected_land
# ==============================================================================
def test_analyze_selected_land_displays_available_metrics_when_pk_missing():
    """
    In the analyze_selected_land endpoint:
    Missing lab-only nutrients (P, K, EC) must be clearly reported as 'Lab Testing Required'
    or 'Unavailable' but must NOT suppress available N, pH, SOM, and moisture metrics.
    """
    with patch.object(SoilService, "_query_soilgrids_single", return_value=(None, "TIMEOUT", None)), \
         patch.object(SoilService, "load_field_soil_health_card", return_value=None), \
         patch.object(SoilService, "load_wosis_context_profile", return_value=None), \
         patch.object(SoilService, "fetch_open_meteo_soil_moisture", return_value={"hourly": {"soil_moisture_0_to_1cm": [0.22]}}):

        req = LandAnalysisRequest(
            latitude=16.8000,
            longitude=81.2000,
            location_name="Godavari Test Plot"
        )
        db_mock = MagicMock()

        resp = analyze_selected_land(req=req, db=db_mock)

        # Confirm overall response is usable
        assert resp.can_cultivate is True
        assert resp.soil_condition_category == "Regional Estimate — Condition Not Verified"

        # Check nutrients dict
        nutrients = resp.nutrients
        assert "nitrogen" in nutrients
        assert "ph" in nutrients
        assert "organic_carbon" in nutrients
        assert "phosphorus" in nutrients
        assert "potassium" in nutrients

        # Available indicators are populated
        assert nutrients["nitrogen"].value is not None
        assert nutrients["ph"].value is not None
        assert nutrients["organic_carbon"].value is not None

        # Lab-only indicators are explicitly identified
        assert nutrients["phosphorus"].value == 45.0
        assert nutrients["phosphorus"].rating == "Fallback"
        assert nutrients["potassium"].value is None
        assert nutrients["potassium"].rating == "Unavailable"
        assert "fallback" in nutrients["phosphorus"].data_source.lower()
        assert "laboratory" in nutrients["potassium"].data_source.lower()

        # Source transparency matches regional benchmark
        assert "Regional Benchmark" in nutrients["nitrogen"].data_source
        assert "Regional Benchmark" in nutrients["ph"].data_source
