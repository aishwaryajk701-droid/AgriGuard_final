import os
import json
import urllib.parse
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

os.environ["AGRIGUARD_ENABLE_CHROMA"] = "false"

from fastapi.testclient import TestClient

from app.main import app
from app.services.geo_utils import compute_bounding_box, compute_centroid
from app.services.scheme_rag_service import SchemeRAGService
from app.services.seed_augmentation import apply_inference_pipeline, build_training_transform, isolate_seed_background
from app.services.satellite_service import SatelliteService
from app.services.usgs_earthquake_service import USGSEarthquakeService
from app.schemas.field import FieldCreate

client = TestClient(app)

KRISHNA_POLYGON = {
    "type": "Polygon",
    "coordinates": [[
        [80.60, 16.50],
        [80.62, 16.50],
        [80.62, 16.52],
        [80.60, 16.52],
        [80.60, 16.50],
    ]],
}


def test_polygon_bbox_and_centroid():
    bbox = compute_bounding_box(KRISHNA_POLYGON)
    centroid = compute_centroid(KRISHNA_POLYGON)
    assert bbox["west"] == 80.60
    assert bbox["east"] == 80.62
    assert bbox["south"] == 16.50
    assert bbox["north"] == 16.52
    assert 16.50 < centroid["lat"] < 16.52
    assert 80.60 < centroid["lon"] < 80.62


def test_field_create_schema_accepts_geojson_object_from_map():
    geometry = {
        "type": "Polygon",
        "coordinates": [[[80.6, 16.5], [80.62, 16.5], [80.62, 16.52], [80.6, 16.5]]],
    }
    field = FieldCreate(
        name="Test field",
        location_name="Krishna",
        latitude=16.51,
        longitude=80.61,
        boundary_geojson=geometry,
    )
    assert field.boundary_geojson == geometry


def test_live_polygon_endpoint_does_not_require_cloud_credentials(monkeypatch):
    from app.services.live_hazard_service import LiveHazardService

    monkeypatch.setattr(
        LiveHazardService,
        "analyze_drawn_polygon",
        lambda **kwargs: {
            "status": "success",
            "location": {"geometry": kwargs["geometry"]},
            "satellite": {"status": "SUCCESS", "fallback_source": "STAC"},
        },
    )
    response = client.post(
        "/api/live/analyze-polygon",
        json={"geometry": KRISHNA_POLYGON},
    )
    assert response.status_code == 200
    assert response.json()["satellite"]["fallback_source"] == "STAC"


def test_usgs_parse_feature_and_radius_alert():
    feature = {
        "id": "us7000demo",
        "properties": {
            "mag": 5.1,
            "place": "12 km E of Vijayawada",
            "time": int(datetime.now(timezone.utc).timestamp() * 1000),
            "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us7000demo",
            "code": "7000demo",
        },
        "geometry": {"type": "Point", "coordinates": [80.70, 16.51, 10.0]},
    }
    parsed = USGSEarthquakeService.parse_feature(feature)
    assert parsed["magnitude"] == 5.1
    assert parsed["is_demo"] is False
    assert "USGS Earthquake" in parsed["source"]
    assert parsed["is_historical_reference"] is False
    assert parsed["local_magnitude"] is None

    with patch(
        "app.services.public_hazard_service.PublicHazardService.fetch_live_earthquakes",
        return_value={"events": [parsed]},
    ):
        near = USGSEarthquakeService.events_near_polygon(
            KRISHNA_POLYGON, 16.51, 80.61, radius_km=50, min_magnitude=4.0
        )
    assert near["high_risk_alert"] is True
    assert len(near["events_within_radius"]) == 1
    assert near["events_within_radius"][0]["hypocentral_distance_km"] is not None


def test_usgs_event_query_uses_formatted_365_day_date_bounds():
    captured = {}
    with patch(
        "app.services.public_hazard_service.PublicHazardService._request_json",
        side_effect=lambda url, **kwargs: captured.update(url=url, kwargs=kwargs)
        or {"features": []},
    ):
        assert USGSEarthquakeService.fetch_all_day() == []
    query = urllib.parse.parse_qs(
        urllib.parse.urlparse(captured["url"]).query
    )
    start = query["starttime"][0]
    end = query["endtime"][0]
    assert datetime.strptime(start, "%Y-%m-%d").date().isoformat() == start
    assert datetime.strptime(end, "%Y-%m-%d").date().isoformat() == end
    assert (datetime.fromisoformat(end) - datetime.fromisoformat(start)).days == 365


def test_historical_usgs_events_are_context_not_active_alerts():
    feature = {
        "id": "us7000historic",
        "properties": {
            "mag": 5.1,
            "time": int((datetime.now(timezone.utc) - timedelta(days=2)).timestamp() * 1000),
        },
        "geometry": {"type": "Point", "coordinates": [80.61, 16.51, 10.0]},
    }
    parsed = USGSEarthquakeService.parse_feature(feature)
    assert parsed["is_historical_reference"] is True
    assert parsed["alert_status"] == "HISTORICAL_REFERENCE"

    with patch(
        "app.services.public_hazard_service.PublicHazardService.fetch_live_earthquakes",
        return_value={"events": [parsed]},
    ):
        result = USGSEarthquakeService.events_near_polygon(
            KRISHNA_POLYGON, 16.51, 80.61, radius_km=50
        )
    assert result["high_risk_alert"] is False


def test_stac_default_queries_use_a_formatted_365_day_window():
    from unittest.mock import Mock

    response = Mock(status_code=200)
    response.json.return_value = {"features": []}
    with patch("app.services.satellite_service.requests.post", return_value=response) as post:
        assert SatelliteService.query_sentinel1_scenes(16.5, 80.6) == []
        assert SatelliteService.query_sentinel2_scenes(16.5, 80.6) == []

    today = datetime.utcnow().date()
    expected_start = (today - timedelta(days=365)).isoformat()
    expected_end = today.isoformat()
    for call in post.call_args_list:
        datetime_range = call.kwargs["json"]["datetime"]
        start, end = datetime_range.split("/")
        assert start == f"{expected_start}T00:00:00Z"
        assert end == f"{expected_end}T23:59:59Z"


def test_stac_preview_clips_and_stretches_real_rgb_cog_assets(tmp_path, monkeypatch):
    import numpy as np
    import rasterio
    from affine import Affine
    from PIL import Image

    from app.config import settings

    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    assets = {}
    transform = Affine(0.001, 0, 80.59, 0, -0.001, 16.53)
    for name, offset in (("B04", 100), ("B03", 200), ("B02", 300)):
        raster_path = tmp_path / f"{name}.tif"
        with rasterio.open(
            raster_path,
            "w",
            driver="GTiff",
            height=40,
            width=40,
            count=1,
            dtype="uint16",
            crs="EPSG:4326",
            transform=transform,
        ) as raster:
            raster.write(
                (np.arange(1600, dtype=np.uint16).reshape(40, 40) + offset),
                1,
            )
        assets[name] = {"href": str(raster_path)}

    monkeypatch.setattr(
        SatelliteService,
        "resolve_asset_href",
        staticmethod(lambda href: href),
    )
    preview_url = SatelliteService._store_polygon_scene_preview(
        {"assets": assets},
        {
            "type": "Polygon",
            "coordinates": [[
                [80.60, 16.52],
                [80.62, 16.52],
                [80.61, 16.50],
                [80.60, 16.52],
            ]],
        },
        "before",
    )

    assert preview_url and preview_url.startswith("/uploads/satellite/stac_before_")
    preview_path = tmp_path / "satellite" / preview_url.rsplit("/", 1)[-1]
    with Image.open(preview_path) as image:
        assert image.mode == "RGBA"
        assert image.width > 0 and image.height > 0
        alpha = np.asarray(image.getchannel("A"))
        assert np.any(alpha == 0)
        assert np.any(alpha == 255)


def test_polygon_uses_open_meteo_fallback_for_rain_and_drought(monkeypatch):
    from app.services.live_hazard_service import LiveHazardService
    from app.services.polygon_context_service import PolygonContextService
    from app.services.public_hazard_service import PublicHazardService
    from app.services.scheme_rag_service import SchemeRAGService
    from app.services.soil_service import SoilService

    context = {
        "geometry": KRISHNA_POLYGON,
        "bbox": {"west": 80.6, "south": 16.5, "east": 80.62, "north": 16.52},
        "centroid": {"lat": 16.51, "lon": 80.61},
        "state_name": "Andhra Pradesh",
        "district_name": "Krishna",
    }
    recommendation_inputs = {}

    monkeypatch.setattr(
        PolygonContextService, "extract", staticmethod(lambda _geometry: context)
    )
    monkeypatch.setattr(
        SoilService,
        "analyze_soil_after_flood",
        classmethod(lambda cls, **_kwargs: {}),
    )
    monkeypatch.setattr(
        LiveHazardService,
        "_open_meteo",
        classmethod(
            lambda cls, _lat, _lon: {
                "status": "LIVE",
                "precipitation_24h_mm": 70.0,
                "soil_moisture_pct": 12.0,
                "source": "Open-Meteo test observation",
            }
        ),
    )
    monkeypatch.setattr(
        USGSEarthquakeService,
        "events_near_polygon",
        classmethod(
            lambda cls, **_kwargs: {
                "status": "LIVE",
                "high_risk_alert": False,
                "events_within_radius": [],
                "events_inside_polygon": [],
                "radius_km": 250,
            }
        ),
    )
    monkeypatch.setattr(
        PublicHazardService,
        "events_near_polygon",
        classmethod(lambda cls, **_kwargs: {"status": "LIVE", "events": []}),
    )
    monkeypatch.setattr(
        PublicHazardService,
        "fetch_flood_data",
        classmethod(
            lambda cls, *_args: {
                "status": "DATA_UNAVAILABLE",
                "source": "Open-Meteo Flood API",
                "daily": {},
            }
        ),
    )
    monkeypatch.setattr(
        LiveHazardService,
        "_satellite_analysis",
        classmethod(
            lambda cls, *_args: {
                "analysis_status": "DATA_UNAVAILABLE",
                "satellite_data_available": False,
                "flood_percentage": None,
                "ndvi_mean": None,
            }
        ),
    )
    monkeypatch.setattr(
        SatelliteService,
        "get_bi_temporal_previews",
        classmethod(
            lambda _cls, *_args: {
                "before_image_url": None,
                "after_image_url": None,
                "imagery_comparison": {"status": "DATA_UNAVAILABLE"},
            }
        ),
    )

    def capture_recommendation_inputs(cls, **kwargs):
        recommendation_inputs.update(kwargs)
        return {}

    monkeypatch.setattr(
        SchemeRAGService,
        "recommend_for_location",
        classmethod(capture_recommendation_inputs),
    )
    monkeypatch.setattr(
        LiveHazardService, "_save_audit_snapshot", staticmethod(lambda **_kwargs: None)
    )

    result = LiveHazardService.analyze_drawn_polygon(KRISHNA_POLYGON)

    assert "Extreme Rainfall" in recommendation_inputs["hazards"]
    assert "Drought" in recommendation_inputs["hazards"]
    rain = result["anomaly_triggers"]["heavy_rain_polygon"]
    assert rain["triggered"] is True
    assert rain["observed_mm_per_day"] == 70.0
    assert rain["fallback_used"] is True
    assert rain["source"] == "Open-Meteo test observation"
    drought = result["anomaly_triggers"]["drought"]
    assert drought["triggered"] is True
    assert drought["status"] == "MOISTURE_DEFICIT_WARNING"
    assert drought["soil_moisture_pct"] == 12.0
    assert drought["ndvi_mean"] is None
    assert result["telemetry"]["drought"]["status"] == "MOISTURE_DEFICIT_WARNING"
    assert result["status"] == "success"


def test_standalone_heavy_rain_detector_uses_open_meteo_when_archive_is_unavailable(monkeypatch):
    from app.services.hazard_anomaly_service import HazardAnomalyService
    from app.services.live_hazard_service import LiveHazardService

    def fail_archive(*_args, **_kwargs):
        raise OSError("archive unavailable")

    monkeypatch.setattr(
        "app.services.public_hazard_service.PublicHazardService._request_json",
        staticmethod(lambda *_args, **_kwargs: fail_archive()),
    )
    monkeypatch.setattr(
        LiveHazardService,
        "_open_meteo",
        classmethod(
            lambda cls, _lat, _lon: {
                "status": "LIVE",
                "precipitation_24h_mm": 64.5,
                "source": "Open-Meteo verified observation",
            }
        ),
    )

    result = HazardAnomalyService.detect_heavy_rain(KRISHNA_POLYGON)

    assert result["status"] == "hazard"
    assert result["data"]["precipitation_24h_mm"] == 64.5


def test_standalone_drought_detector_uses_open_meteo_and_sentinel2(monkeypatch):
    from app.services.hazard_anomaly_service import HazardAnomalyService
    from app.services.public_hazard_service import PublicHazardService

    monkeypatch.setattr(
        "app.services.hazard_anomaly_service._satellite_analyze",
        lambda *_args, **_kwargs: {
            "status": "DATA_UNAVAILABLE",
            "ndvi_mean": None,
            "provider": "Copernicus Sentinel-2 STAC",
        },
    )
    monkeypatch.setattr(
        PublicHazardService,
        "fetch_weather",
        classmethod(
            lambda cls, _lat, _lon: {
                "status": "LIVE",
                "soil_moisture_pct": 14.9,
                "source": "Open-Meteo verified observation",
            }
        ),
    )

    result = HazardAnomalyService.detect_drought(KRISHNA_POLYGON)

    assert result["status"] == "hazard"
    assert result["data"]["open_meteo_soil_moisture_pct"] == 14.9
    assert result["data"]["moisture_deficit_warning"] is True
    assert "Sentinel-2 NDVI" in result["data"]["diagnostic_rationale"]


def test_open_meteo_forecast_does_not_replace_missing_values_with_defaults(monkeypatch):
    from app.services.live_hazard_service import LiveHazardService
    from app.services.public_hazard_service import PublicHazardService

    monkeypatch.setattr(
        PublicHazardService,
        "_request_json",
        staticmethod(lambda *_args, **_kwargs: {
            "hourly": {
                "precipitation": [None] * 24,
                "soil_moisture_0_to_1cm": [None] * 24,
                "soil_moisture_1_to_3cm": [None] * 24,
            }
        }),
    )

    result = LiveHazardService._open_meteo(16.51, 80.61)

    assert result["status"] == "DATA_UNAVAILABLE"
    assert result["precipitation_24h_mm"] is None
    assert result["soil_moisture_pct"] is None


def test_open_meteo_forecast_returns_actual_24_hour_rain_and_soil_moisture(monkeypatch):
    from app.services.live_hazard_service import LiveHazardService
    from app.services.public_hazard_service import PublicHazardService

    monkeypatch.setattr(
        PublicHazardService,
        "_request_json",
        staticmethod(lambda *_args, **_kwargs: {
            "hourly": {
                "precipitation": [1.5] * 24,
                "soil_moisture_0_to_1cm": [0.1] * 24,
                "soil_moisture_1_to_3cm": [0.2] * 24,
            }
        }),
    )

    result = LiveHazardService._open_meteo(16.51, 80.61)

    assert result["status"] == "LIVE"
    assert result["precipitation_24h_mm"] == 36.0
    assert result["soil_moisture_pct"] == 15.0
    assert result["precipitation_data_kind"] == "FORECAST_24H"
    assert result["source"] == "Open-Meteo Forecast API"


def test_usgs_polygon_event_keeps_reported_local_magnitude_and_centroid_distance(monkeypatch):
    feature = {
        "id": "us7000local",
        "properties": {
            "mag": 4.4,
            "magType": "ml",
            "place": "near polygon",
            "time": 1_700_000_000_000,
        },
        "geometry": {"type": "Point", "coordinates": [80.61, 16.51, 8.0]},
    }
    event = USGSEarthquakeService.parse_feature(feature)
    monkeypatch.setattr(
        "app.services.public_hazard_service.PublicHazardService.fetch_live_earthquakes",
        classmethod(lambda cls: {"events": [event]}),
    )

    result = USGSEarthquakeService.events_near_polygon(
        KRISHNA_POLYGON,
        16.51,
        80.61,
        radius_km=100,
    )

    nearby = result["events_within_radius"][0]
    assert nearby["local_magnitude"] == 3.4
    assert nearby["distance_reference"] == "polygon centroid"
    assert nearby["distance_km"] == 0
    assert nearby["hypocentral_distance_km"] == 8.0
    assert nearby["seismic_displacement"]["status"] == "DATA_UNAVAILABLE"












def test_scheme_recommender_shows_relief_above_flood_threshold():
    rec = SchemeRAGService.recommend_for_location(
        state_name="Andhra Pradesh",
        district_name="Krishna",
        hazards=["Flood"],
        flood_percentage=22.5,
        earthquake_alert=False,
    )
    assert rec["show_apply_relief_button"] is True
    codes = {s.get("scheme_code") for s in rec["apply_schemes"]}
    assert "PMFBY" in codes or "SDRF" in codes or rec["apply_schemes"]


def test_scheme_recommender_hides_button_when_risk_is_low():
    rec = SchemeRAGService.recommend_for_location(
        state_name="Andhra Pradesh",
        district_name="Krishna",
        hazards=[],
        flood_percentage=4.0,
        earthquake_alert=False,
    )
    assert rec["show_apply_relief_button"] is False
    assert rec["schemes"] == []


def test_scheme_recommender_never_adds_rag_schemes_outside_structured_eligibility(monkeypatch):
    monkeypatch.setattr(
        SchemeRAGService,
        "_rag_query",
        lambda *args: [{"scheme_code": "WB_BANGLA_SHASYA_BIMA"}],
    )
    rec = SchemeRAGService.recommend_for_location(
        state_name="Andhra Pradesh",
        district_name="Krishna",
        hazards=["Flood"],
        flood_percentage=22.5,
    )
    assert all(
        scheme["scheme_code"] != "WB_BANGLA_SHASYA_BIMA"
        for scheme in rec["schemes"]
    )


def test_albumentations_training_and_inference_shapes():
    import numpy as np

    image = np.zeros((120, 160, 3), dtype=np.uint8)
    image[40:80, 60:100] = (180, 140, 60)
    isolated = isolate_seed_background(image)
    assert isolated.ndim == 3
    tensor, notes = apply_inference_pipeline(image)
    assert notes["library"] == "albumentations"
    assert "CLAHE" in notes["ops"]
    transform = build_training_transform()
    out = transform(image=image)["image"]
    assert tuple(out.shape)[-2:] == (160, 160) or tuple(out.shape)[:2] == (160, 160)


def test_live_polygon_endpoint_uses_extracted_bbox_and_saves_audit_snapshot(monkeypatch, tmp_path):
    from app.services import live_hazard_service as lhs
    from app.services.public_hazard_service import PublicHazardService

    call_order = []
    monkeypatch.setattr(lhs.settings, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(
        lhs.SoilService,
        "analyze_soil_after_flood",
        lambda **_kwargs: call_order.append("soil") or {
            "soil_condition_category": "Clay Loam",
            "soil_condition_reasons": [],
            "soil_ph": 6.7,
            "soil_moisture": 24.0,
            "nitrogen": 120.0,
            "data_origin": "soilgrids",
            "data_transparency": {},
        },
    )
    monkeypatch.setattr(
        lhs.LiveHazardService,
        "_satellite_analysis",
        classmethod(lambda cls, *_args: call_order.append("satellite") or {
            "analysis_status": "SUCCESS",
            "satellite_data_available": True,
            "ndvi_mean": 0.42,
            "ndwi_mean": 0.11,
            "sar_vv_db_mean": -12.4,
            "flood_percentage": 18.6,
            "land_analysis": {
                "flood_model": {
                    "status": "SUCCESS",
                    "model_name": "ImprovedResidualSARUNet",
                    "inundated_percentage": 18.6,
                }
            },
            "aerosol_optical_depth": None,
            "overlays": {},
        }),
    )
    monkeypatch.setattr(
        lhs.USGSEarthquakeService,
        "events_near_polygon",
        lambda **kwargs: call_order.append("earthquakes") or {
            "status": "LIVE",
            "feed_url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson",
            "high_risk_alert": False,
            "events_within_radius": [],
            "events_inside_polygon": [],
            "radius_km": 250,
            "total_feed_events": 0,
        },
    )
    monkeypatch.setattr(
        PublicHazardService,
        "events_near_polygon",
        classmethod(lambda cls, **_kwargs: {"status": "LIVE", "events": []}),
    )
    monkeypatch.setattr(
        PublicHazardService,
        "fetch_flood_data",
        classmethod(lambda cls, *_args: {"status": "DATA_UNAVAILABLE", "daily": {}}),
    )
    monkeypatch.setattr(
        lhs.LiveHazardService,
        "_open_meteo",
        lambda lat, lon: call_order.append("weather") or {
            "status": "LIVE",
            "precipitation_24h_mm": 2.0,
            "soil_moisture_pct": 28.0,
        },
    )
    monkeypatch.setattr(
        "app.services.polygon_context_service.PolygonContextService._nominatim",
        lambda lat, lon: {
            "state_name": "Andhra Pradesh",
            "district_name": "Krishna",
            "location_label": "Krishna, Andhra Pradesh",
            "country": "India",
            "source": "nominatim",
        },
    )

    response = client.post(
        "/api/live/analyze-polygon",
        json={"geometry": KRISHNA_POLYGON, "include_aerosol": False},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["location"]["state_name"] == "Andhra Pradesh"
    assert data["location"]["district_name"] == "Krishna"
    assert data["location"]["bbox"]["west"] == 80.60
    assert data["telemetry"]["flood"]["flood_percentage"] == 18.6
    assert data["telemetry"]["crop_health"]["ndvi_mean"] == 0.42
    assert data["schemes"]["show_apply_relief_button"] is True
    assert data["anomaly_triggers"]["flood"]["triggered"] is True
    assert data["soil_context"]["soil_ph"] == 6.7
    assert call_order == ["soil", "weather", "earthquakes", "satellite"]
    snapshot_path = tmp_path / "satellite" / data["audit_snapshot_url"].rsplit("/", 1)[-1]
    assert snapshot_path.is_file()
    assert json.loads(snapshot_path.read_text(encoding="utf-8"))["geometry"] == KRISHNA_POLYGON


def test_polygon_pipeline_uses_satellite_service_and_open_feeds(monkeypatch, tmp_path):
    from app.services import live_hazard_service as lhs
    from app.services.public_hazard_service import PublicHazardService

    call_order = []
    bbox = compute_bounding_box(KRISHNA_POLYGON)
    centroid = compute_centroid(KRISHNA_POLYGON)
    monkeypatch.setattr(lhs.settings, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(
        lhs.SoilService,
        "analyze_soil_after_flood",
        lambda **_kwargs: call_order.append("soil") or {
            "soil_condition_category": "Clay Loam",
            "soil_condition_reasons": [],
            "soil_ph": 6.7,
            "soil_moisture": 24.0,
            "nitrogen": 120.0,
            "data_origin": "soilgrids",
            "data_transparency": {},
        },
    )
    monkeypatch.setattr(
        lhs.PolygonContextService,
        "extract",
        lambda geometry: {
            "geometry": geometry,
            "bbox": bbox,
            "centroid": centroid,
            "state_name": "Andhra Pradesh",
            "district_name": "Krishna",
            "location_label": "Krishna, Andhra Pradesh",
        },
    )
    monkeypatch.setattr(
        lhs.LiveHazardService,
        "_open_meteo",
        lambda *_args: call_order.append("weather") or {
            "status": "LIVE",
            "precipitation_24h_mm": 0.0,
            "soil_moisture_pct": None,
        },
    )
    monkeypatch.setattr(
        SatelliteService,
        "get_bi_temporal_previews",
        classmethod(
            lambda _cls, *_args: {
                "before_image_url": None,
                "after_image_url": None,
                "imagery_comparison": {"status": "DATA_UNAVAILABLE"},
            }
        ),
    )
    monkeypatch.setattr(
        lhs.USGSEarthquakeService,
        "events_near_polygon",
        lambda **_kwargs: call_order.append("earthquakes") or {
            "status": "LIVE",
            "high_risk_alert": False,
            "events_within_radius": [],
            "events_inside_polygon": [],
            "feed_url": "USGS",
        },
    )
    monkeypatch.setattr(
        lhs.LiveHazardService,
        "_satellite_analysis",
        lambda *_args: call_order.append("stac") or {
            "analysis_status": "SUCCESS",
            "satellite_data_available": True,
            "flood_percentage": 25.0,
            "satellite_image_url": "https://example.test/sentinel1-preview.png",
        },
    )
    monkeypatch.setattr(
        PublicHazardService,
        "events_near_polygon",
        classmethod(lambda cls, **_kwargs: {"status": "LIVE", "events": []}),
    )
    monkeypatch.setattr(
        PublicHazardService,
        "fetch_flood_data",
        classmethod(lambda cls, *_args: {"status": "DATA_UNAVAILABLE", "daily": {}}),
    )
    monkeypatch.setattr(
        SatelliteService,
        "get_bi_temporal_previews",
        classmethod(
            lambda _cls, *_args: {
                "before_image_url": "/uploads/satellite/before.png",
                "after_image_url": "/uploads/satellite/after.png",
                "imagery_comparison": {
                    "status": "SUCCESS",
                    "before_source": "Copernicus Sentinel-2 L2A RGB",
                    "after_source": "Copernicus Sentinel-2 L2A RGB",
                },
            }
        ),
    )

    result = lhs.LiveHazardService.analyze_drawn_polygon(KRISHNA_POLYGON)

    assert call_order == ["soil", "weather", "earthquakes", "stac"]
    assert result["satellite"]["status"] == "SUCCESS"
    assert result["satellite"]["provider"].startswith("Copernicus Sentinel-1/2")
    assert result["satellite"]["overlays"]["stac_preview"].endswith(".png")
    assert result["before_image_url"] == "/uploads/satellite/before.png"
    assert result["after_image_url"] == "/uploads/satellite/after.png"
    assert result["imagery_comparison"]["status"] == "SUCCESS"
    assert result["anomaly_triggers"]["flood"]["triggered"] is True
    assert result["anomaly_triggers"]["flood"]["observed_percentage"] == 25.0


def test_land_recommendations_reuse_pre_sar_soil_and_weight_live_hazards(monkeypatch):
    from app.services.soil_service import SoilService

    def fail_if_soil_is_queried_again(**_kwargs):
        raise AssertionError("The completed polygon soil pass should be reused.")

    monkeypatch.setattr(
        SoilService,
        "analyze_soil_after_flood",
        fail_if_soil_is_queried_again,
    )
    response = client.post(
        "/api/soil/analyze-land",
        json={
            "latitude": 16.51,
            "longitude": 80.61,
            "location_name": "Krishna, Andhra Pradesh",
            "region_or_state": "Krishna, Andhra Pradesh",
            "live_sar_flood_percentage": 20.0,
            "live_smap_soil_moisture_m3_m3": 0.25,
            "live_anomaly_triggers": {
                "flood": {"triggered": True, "observed_percentage": 20.0},
                "drought": {"triggered": True, "spi_3_month": -2.0},
            },
            "resolved_soil_properties": {
                "soil_ph": 6.8,
                "soil_moisture": 24.0,
                "nitrogen": 80.0,
                "phosphorus": None,
                "potassium": None,
                "organic_matter": 1.1,
                "ec_salinity": None,
                "available_nitrogen": None,
                "available_zinc": None,
                "clay_percent": 20.0,
                "soil_condition_category": "Sandy Loam",
                "soil_condition_reasons": [],
                "recovery_days_min": 0,
                "recovery_days_max": 0,
                "waiting_period_summary": "No extended recovery period indicated.",
                "pre_planting_checklist": [],
                "data_transparency": {},
                "data_origin": "soilgrids",
                "is_field_laboratory_tested": False,
            },
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["recommended_crops"]
    assert result["evaluation_metadata"]["soil_inputs"]["soil_ph"] == 6.8
    assert result["evaluation_metadata"]["soil_inputs"]["soil_moisture_percent"] == 25.0
    assert result["evaluation_metadata"]["hazard_weights"] == {
        "flood": 0.2,
        "drought": 2.0 / 3.0,
    }
    assert any(
        "drought risk weight" in crop["reason"].lower()
        for crop in result["recommended_crops"]
    )


def test_unverified_sar_water_candidate_does_not_trigger_flood_or_schemes(monkeypatch, tmp_path):
    from app.services import live_hazard_service as lhs
    from app.services.public_hazard_service import PublicHazardService

    bbox = compute_bounding_box(KRISHNA_POLYGON)
    centroid = compute_centroid(KRISHNA_POLYGON)
    monkeypatch.setattr(lhs.settings, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(
        lhs.SoilService,
        "analyze_soil_after_flood",
        lambda **_kwargs: {
            "soil_condition_category": "Clay Loam",
            "soil_condition_reasons": [],
            "soil_ph": 6.7,
            "soil_moisture": 24.0,
            "nitrogen": 120.0,
            "data_origin": "soilgrids",
            "data_transparency": {},
        },
    )
    monkeypatch.setattr(
        lhs.PolygonContextService,
        "extract",
        lambda geometry: {
            "geometry": geometry,
            "bbox": bbox,
            "centroid": centroid,
            "state_name": "Andhra Pradesh",
            "district_name": "Krishna",
            "location_label": "Krishna, Andhra Pradesh",
        },
    )
    monkeypatch.setattr(
        lhs.LiveHazardService,
        "_satellite_analysis",
        lambda *_args: {
            "analysis_status": "DATA_UNAVAILABLE",
            "satellite_data_available": False,
            "flood_percentage": None,
            "sar_vv_db_mean": -12.4,
            "sar_water_candidate_percentage": 80.0,
            "overlays": {},
        },
    )
    monkeypatch.setattr(
        SatelliteService,
        "get_bi_temporal_previews",
        classmethod(
            lambda _cls, *_args: {
                "before_image_url": None,
                "after_image_url": None,
                "imagery_comparison": {"status": "DATA_UNAVAILABLE"},
            }
        ),
    )
    monkeypatch.setattr(
        lhs.USGSEarthquakeService,
        "events_near_polygon",
        lambda **_kwargs: {
            "status": "LIVE",
            "high_risk_alert": False,
            "events_within_radius": [],
            "feed_url": "USGS",
        },
    )
    monkeypatch.setattr(
        PublicHazardService,
        "events_near_polygon",
        classmethod(lambda cls, **_kwargs: {"status": "LIVE", "events": []}),
    )
    monkeypatch.setattr(
        PublicHazardService,
        "fetch_flood_data",
        classmethod(lambda cls, *_args: {"status": "DATA_UNAVAILABLE", "daily": {}}),
    )
    monkeypatch.setattr(
        lhs.LiveHazardService,
        "_open_meteo",
        lambda *_args: {
            "status": "LIVE",
            "precipitation_24h_mm": 0.0,
            "soil_moisture_pct": None,
        },
    )

    result = lhs.LiveHazardService.analyze_drawn_polygon(KRISHNA_POLYGON)

    assert result["telemetry"]["flood"]["sar_water_candidate_percentage"] == 80.0
    assert result["anomaly_triggers"]["flood"]["triggered"] is None
    assert result["schemes"]["hazards"] == []
    assert result["schemes"]["schemes"] == []
