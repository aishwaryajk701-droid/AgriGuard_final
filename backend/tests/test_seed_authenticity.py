from app.routers.seed_ai import _authenticity_confidence
from app.services import seed_authenticity_service


def test_seed_authenticity_awaits_training_without_checkpoint(tmp_path, monkeypatch):
    monkeypatch.setattr(seed_authenticity_service, "MODEL_PATH", tmp_path / "missing.pth")
    monkeypatch.setattr(seed_authenticity_service, "_MODEL", None)
    monkeypatch.setattr(seed_authenticity_service, "_CHECKPOINT", None)

    result = seed_authenticity_service.SeedAuthenticityService.predict_image(tmp_path / "seed.jpg")

    assert result["status"] == "awaiting_model_training"
    assert result["prediction"] is None
    assert result["confidence_percent"] is None
    assert "no classification or confidence was produced" in result["diagnostic_rationale"]


def test_seed_confidence_is_hidden_unless_authenticity_model_ran():
    assert _authenticity_confidence(None) is None
    assert _authenticity_confidence({
        "status": "awaiting_model_training",
        "confidence_percent": None,
    }) is None
    assert _authenticity_confidence({
        "status": "available",
        "classification_target": "image_origin",
        "confidence_percent": 96.0,
    }) is None
    assert _authenticity_confidence({
        "status": "available",
        "classification_target": "seed_lot_authenticity",
        "confidence_percent": 85.0,
    }) is None
    assert _authenticity_confidence({
        "status": "available",
        "classification_target": "seed_lot_authenticity",
        "confidence_percent": 85.1,
    }) == 85.1
