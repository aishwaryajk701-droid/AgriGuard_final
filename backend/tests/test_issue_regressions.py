import os
from datetime import datetime

os.environ["AGRIGUARD_ENABLE_CHROMA"] = "false"

from fastapi.testclient import TestClient

from app.main import app
from app.database import get_db
from app.models.field import Field
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services.geo_utils import compute_polygon_area_hectares
from app.services.hazard_anomaly_service import HazardAnomalyService
from app.services.live_hazard_service import LiveHazardService


POLYGON = {
    "type": "Polygon",
    "coordinates": [[
        [80.60, 16.50],
        [80.62, 16.50],
        [80.62, 16.52],
        [80.60, 16.52],
        [80.60, 16.50],
    ]],
}


class FakeQuery:
    def __init__(self, field=None):
        self.field = field

    def filter(self, *_args):
        return self

    def first(self):
        return self.field


class FakeSession:
    def __init__(self, field=None):
        self.field = field

    def add(self, field):
        self.field = field

    def query(self, _model):
        return FakeQuery(self.field)

    def commit(self):
        return None

    def refresh(self, field):
        field.id = field.id or 1
        field.created_at = field.created_at or datetime.utcnow()
        field.updated_at = datetime.utcnow()

    def rollback(self):
        return None


def test_create_field_uses_polygon_area_instead_of_declared_area(monkeypatch):
    client = TestClient(app)
    db = FakeSession()
    expected_area = compute_polygon_area_hectares(POLYGON)
    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: User(id=1, email="farmer@example.test", role="FARMER"),
    )
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)

    response = client.post(
        "/api/fields",
        json={
            "name": "Test Field",
            "location_name": "Krishna",
            "latitude": 16.51,
            "longitude": 80.61,
            "boundary_geojson": {
                "type": "Feature",
                "properties": {},
                "geometry": POLYGON,
            },
            "area_hectares": 2.26,
        },
    )

    assert response.status_code == 201
    assert response.json()["area_hectares"] == expected_area


def test_update_field_synchronizes_area_when_polygon_changes(monkeypatch):
    client = TestClient(app)
    field = Field(
        id=1,
        user_id=1,
        name="Test Field",
        location_name="Krishna",
        latitude=16.51,
        longitude=80.61,
        area_hectares=2.26,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db = FakeSession(field)
    expected_area = compute_polygon_area_hectares(POLYGON)
    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: User(id=1, email="farmer@example.test", role="FARMER"),
    )
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)

    response = client.put(
        "/api/fields/1",
        json={"boundary_geojson": POLYGON, "area_hectares": 2.26},
    )

    assert response.status_code == 200
    assert response.json()["area_hectares"] == expected_area


def test_polygon_analysis_routes_return_transparent_unavailable_payload_on_failure(monkeypatch):
    client = TestClient(app)

    def fail_analysis(**_kwargs):
        raise RuntimeError("upstream unavailable")

    monkeypatch.setattr(LiveHazardService, "analyze_drawn_polygon", fail_analysis)
    monkeypatch.setattr(HazardAnomalyService, "analyze_polygon", fail_analysis)

    live_response = client.post("/api/live/analyze-polygon", json={"geometry": POLYGON})
    hazard_response = client.post("/api/hazards/analyze-polygon", json={"geometry": POLYGON})

    assert live_response.status_code == 200
    live = live_response.json()
    assert live["status"] == "DATA_UNAVAILABLE"
    assert live["telemetry"]["flood"]["flood_percentage"] is None
    assert live["satellite"]["satellite_data_available"] is False

    assert hazard_response.status_code == 200
    hazards = hazard_response.json()
    assert hazards["status"] == "DATA_UNAVAILABLE"
    assert hazards["hazards"]["flood"]["triggered"] is None
