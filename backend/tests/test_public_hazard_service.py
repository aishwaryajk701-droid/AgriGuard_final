from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers.live_hazard import router as live_hazard_router
from app.services.public_hazard_service import PublicHazardService
from app.services.satellite_service import SatelliteService

app = FastAPI()
app.include_router(live_hazard_router, prefix="/api")
client = TestClient(app)


def test_public_feed_request_retries_rate_limit_with_backoff(monkeypatch):
    rate_limited = Mock(status_code=429, headers={"Retry-After": "0"})
    successful = Mock(status_code=200, headers={})
    successful.json.return_value = {"events": []}
    requests = []

    def fake_get(*args, **kwargs):
        requests.append((args, kwargs))
        return rate_limited if len(requests) == 1 else successful

    sleeps = []
    monkeypatch.setattr("app.services.public_hazard_service.requests.get", fake_get)
    monkeypatch.setattr("app.services.public_hazard_service.time.sleep", sleeps.append)

    assert PublicHazardService._request_json("https://example.test/events") == {"events": []}
    assert len(requests) == 2
    assert len(sleeps) == 1


def test_eonet_returns_only_requested_active_hazard_categories(monkeypatch):
    monkeypatch.setattr(
        PublicHazardService,
        "_request_json",
        staticmethod(lambda *_args, **_kwargs: {
            "events": [
                {
                    "id": "EONET_1",
                    "title": "Open flood event",
                    "categories": [{"title": "Floods"}],
                    "geometry": [{
                        "date": "2026-11-10",
                        "type": "Point",
                        "coordinates": [80.61, 16.51],
                    }],
                    "link": "https://eonet.gsfc.nasa.gov/event/1",
                },
                {
                    "id": "EONET_2",
                    "title": "Closed wildfire event",
                    "categories": [{"title": "Wildfires"}],
                    "geometry": [],
                },
                {
                    "id": "EONET_3",
                    "title": "Volcanic event",
                    "categories": [{"title": "Volcanoes"}],
                    "geometry": [],
                },
            ]
        }),
    )

    result = PublicHazardService.fetch_eonet_events()

    assert result["status"] == "LIVE"
    assert result["total_events"] == 2
    assert {event["hazard_type"] for event in result["events"]} == {"flood", "volcano"}
    assert result["events"][0]["coordinates"] == [80.61, 16.51]
    assert result["events"][0]["source"] == "NASA EONET"


def test_live_usgs_query_uses_magnitude_four_and_ten_event_limit(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        PublicHazardService,
        "_request_json",
        staticmethod(lambda url, params: captured.update(url=url, params=params) or {
            "features": [{
                "id": "us7000test",
                "properties": {
                    "mag": 5.2,
                    "magType": "mw",
                    "time": 1_700_000_000_000,
                    "place": "global event",
                },
                "geometry": {"type": "Point", "coordinates": [10.0, 20.0, 5.0]},
            }]
        }),
    )

    result = PublicHazardService.fetch_live_earthquakes()

    assert captured["params"] == {
        "format": "geojson",
        "minmagnitude": 4.0,
        "limit": 10,
        "orderby": "time",
    }
    assert result["status"] == "LIVE"
    assert result["events"][0]["magnitude"] == 5.2
    assert "live M4+" in result["events"][0]["source"]


def test_open_meteo_weather_and_flood_metrics_are_parsed(monkeypatch):
    monkeypatch.setattr(
        PublicHazardService,
        "_request_json",
        staticmethod(lambda url, params: (
            {
                "hourly": {
                    "precipitation": [1.5] * 24,
                    "soil_moisture_0_to_1cm": [0.1] * 24,
                    "soil_moisture_1_to_3cm": [0.2] * 24,
                }
            }
            if "forecast" in url
            else {
                "daily": {
                    "time": ["2026-11-10", "2026-11-11"],
                    "river_discharge": [12.0, 20.0],
                }
            }
        )),
    )

    weather = PublicHazardService.fetch_weather(16.51, 80.61)
    flood = PublicHazardService.fetch_flood_data(16.51, 80.61)

    assert weather["status"] == "LIVE"
    assert weather["precipitation_24h_mm"] == 36.0
    assert weather["soil_moisture_pct"] == 15.0
    assert flood["status"] == "LIVE"
    assert flood["latest_discharge_m3_s"] == 20.0
    assert flood["maximum_discharge_m3_s"] == 20.0


def test_live_hazard_dashboard_route_reports_public_feeds(monkeypatch):
    monkeypatch.setattr(
        PublicHazardService,
        "fetch_live_dashboard",
        classmethod(lambda cls, **kwargs: {
            "status": "LIVE",
            "events": {"status": "LIVE", "events": []},
            "earthquakes": {"status": "LIVE", "events": []},
            "weather": {"status": "LIVE"},
            "hydrology": {"status": "LIVE"},
        }),
    )

    response = client.get("/api/live/hazards?lat=16.51&lon=80.61")

    assert response.status_code == 200
    assert response.json()["events"]["status"] == "LIVE"
    assert response.json()["hydrology"]["status"] == "LIVE"


def test_satellite_service_computes_polygon_sentinel2_ndvi_and_ndwi(tmp_path):
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin

    bands = {"B04": 2, "B03": 4, "B08": 6}
    assets = {}
    for band_name, value in bands.items():
        path = tmp_path / f"{band_name}.tif"
        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            height=2,
            width=2,
            count=1,
            dtype="uint16",
            transform=from_origin(80.6, 16.52, 0.01, 0.01),
            crs="EPSG:4326",
        ) as dataset:
            dataset.write(np.full((2, 2), value, dtype=np.uint16), 1)
        assets[band_name] = {"href": str(path)}

    result = SatelliteService.calculate_optical_indices(
        {"id": "sentinel-test", "assets": assets},
        {
            "type": "Polygon",
            "coordinates": [[
                [80.60, 16.50],
                [80.62, 16.50],
                [80.62, 16.52],
                [80.60, 16.52],
                [80.60, 16.50],
            ]],
        },
    )

    assert result["status"] == "LIVE"
    assert result["ndvi_mean"] == 0.5
    assert abs(result["ndwi_mean"] - (-0.2)) < 1e-6
    assert result["item_id"] == "sentinel-test"
