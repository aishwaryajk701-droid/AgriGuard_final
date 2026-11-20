from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

from app.services import seed_authenticity_service
from app.services.seed_image_preprocessing import (
    image_quality_diagnostics,
    normalize_seed_image,
)
from app.services.seed_cv_service import SeedCVService
from app.services.seed_authenticity_model import build_seed_model
from scripts.train_seed_authenticity import (
    SeedImagePairs,
    _stratified_source_split,
    discover_dataset_images,
)
from scripts.prepare_seed_training_data import _safe_member_path, audit_workspace


def _write_image(path: Path, color):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (48, 48), color).save(path)


def test_preprocessing_normalizes_color_and_reports_observable_metrics():
    source = Image.fromarray(
        np.tile(np.array([[[240, 90, 25]]], dtype=np.uint8), (48, 48, 1))
    )
    normalized = normalize_seed_image(source)
    metrics = image_quality_diagnostics(source)

    assert normalized.size == source.size
    assert normalized.mode == "RGB"
    assert metrics["saturation_mean_percent"] > 0
    assert 0 <= metrics["clipped_pixel_percent"] <= 100
    assert metrics["sharpness_laplacian_variance"] >= 0


def test_visual_seed_screen_reports_conformity_without_claiming_authenticity(tmp_path):
    image_path = tmp_path / "seed.png"
    image = Image.new("RGB", (512, 512), (235, 235, 235))
    ImageDraw.Draw(image).ellipse((160, 220, 350, 290), fill=(155, 130, 85))
    image.save(image_path)

    result = SeedCVService.analyze_seed_image(str(image_path), "Rice")

    assert result["total_seeds_count"] == 1
    assert result["verdict"] == "INCONCLUSIVE"
    assert result["is_genuine"] is None
    assert result["individual_seeds"][0]["verdict"] == "VISUALLY_CONFORMING"
    assert result["individual_seeds"][0]["is_genuine"] is None
    assert result["confidence_score"] == 0.0
    assert result["fake_components"] is None
    assert result["estimated_physical_purity_percent"] is None
    assert result["morphological_features"]["estimates"]["physical_purity_percent"] is None


def test_efficientnet_model_has_binary_and_five_class_heads():
    model = build_seed_model(taxonomy_classes=5)
    model.eval()

    with torch.inference_mode():
        output = model(torch.zeros((1, 3, 64, 64)))

    assert output["authenticity"].shape == (1, 2)
    assert output["taxonomy"].shape == (1, 5)


def test_discovery_maps_nested_variety_folders_and_reports_missing_taxa(tmp_path):
    rice_root = tmp_path / "rice"
    crop_root = tmp_path / "regional"
    wheat_root = tmp_path / "wheat"
    _write_image(rice_root / "rice-1.jpg", (100, 120, 80))
    _write_image(crop_root / "SeedData" / "cocoa_data" / "Agric" / "a.jpg", (120, 80, 40))
    _write_image(crop_root / "SeedData" / "maize_data" / "Hybrid" / "b.jpg", (220, 180, 50))
    _write_image(crop_root / "SeedData" / "soyabean_data" / "Local" / "c.jpg", (80, 110, 70))
    _write_image(wheat_root / "variety-1.jpg", (190, 170, 110))

    samples, counts, missing = discover_dataset_images(rice_root, crop_root, wheat_root)

    assert len(samples) == 5
    assert counts == {"Rice": 1, "Wheat": 1, "Cocoa": 1, "Maize": 1, "Soybean": 1}
    assert set(missing) == {
        "Rice: fewer than two source images",
        "Wheat: fewer than two source images",
        "Cocoa: fewer than two source images",
        "Maize: fewer than two source images",
        "Soybean: fewer than two source images",
    }


def test_discovery_uses_original_rice_images_and_audit_maps_crop_varieties(tmp_path):
    rice_root = tmp_path / "rice"
    crop_root = tmp_path / "regional"
    wheat_root = tmp_path / "wheat"
    _write_image(rice_root / "RiceDataset" / "Rice_Image" / "Basmati" / "a.jpg", (100, 120, 80))
    _write_image(rice_root / "RiceDataset" / "Augmented_Image" / "Basmati" / "b.jpg", (100, 120, 80))
    _write_image(crop_root / "soyabean_data" / "Local" / "c.jpg", (80, 110, 70))
    _write_image(wheat_root / "Wheat" / "Akbar" / "d.jpg", (190, 170, 110))

    samples, counts, _ = discover_dataset_images(rice_root, crop_root, wheat_root)

    assert counts["Rice"] == 1
    assert all("Augmented_Image" not in str(path) for path, _ in samples)


def test_archive_member_path_rejects_traversal_and_audit_classifies_varieties(tmp_path):
    try:
        _safe_member_path(tmp_path, "../escape.jpg")
    except ValueError:
        pass
    else:
        raise AssertionError("Path traversal archive member was accepted.")

    workspace = tmp_path / "workspace"
    _write_image(workspace / "cocoa_maize_soy" / "soyabean_data" / "Local" / "seed.png", (80, 110, 70))
    report = audit_workspace(workspace, verify_images=True)

    assert report["crop_image_counts"] == {"Soybean": 1}
    assert report["variety_image_counts"]["Soybean"] == {"Local": 1}
    assert report["unmapped_image_count"] == 0


def test_dataset_pairs_real_and_synthetic_labels_after_polygon_source_split(tmp_path):
    source = tmp_path / "cocoa" / "variety" / "seed.jpg"
    _write_image(source, (140, 90, 40))
    dataset = SeedImagePairs([(source, 3)], input_size=32, training=False, seed=9)

    authentic_image, authentic_label, authentic_taxon = dataset[0]
    manipulated_image, manipulated_label, manipulated_taxon = dataset[1]

    assert authentic_image.shape == (3, 32, 32)
    assert manipulated_image.shape == (3, 32, 32)
    assert authentic_label.item() == 0
    assert manipulated_label.item() == 1
    assert authentic_taxon.item() == manipulated_taxon.item() == 3


def test_stratified_split_keeps_each_source_image_on_only_one_side(tmp_path):
    samples = []
    for class_index in range(5):
        for item_index in range(5):
            path = tmp_path / str(class_index) / f"{item_index}.jpg"
            samples.append((path, class_index))

    training, validation = _stratified_source_split(samples, 0.2, seed=7)

    assert set(path for path, _ in training).isdisjoint(path for path, _ in validation)
    assert {label for _, label in training} == set(range(5))
    assert {label for _, label in validation} == set(range(5))


def test_unvalidated_filter_model_cannot_classify_image_origin_or_seed_authenticity(
    tmp_path, monkeypatch
):
    image_path = tmp_path / "seed.jpg"
    _write_image(image_path, (180, 100, 45))

    class FakeModel:
        def __call__(self, tensor):
            assert tensor.shape == (1, 3, 32, 32)
            return {
                "authenticity": torch.tensor([[0.1, 2.0]]),
                "taxonomy": torch.tensor([[0.0, 0.1, 0.2, 2.5, 0.3]]),
            }

    checkpoint = {
        "architecture": "efficientnet_b0_dual_head",
        "authenticity_class_to_idx": {
            "authentic": 0,
            "synthetic_filter_manipulated": 1,
        },
        "taxonomy_class_to_idx": {
            "Rice": 0,
            "Maize": 1,
            "Soybean": 2,
            "Cocoa": 3,
            "Wheat": 4,
        },
        "input_size": 32,
        "normalization_mean": [0.485, 0.456, 0.406],
        "normalization_std": [0.229, 0.224, 0.225],
        "validation_authenticity_accuracy_percent": 75.0,
    }
    monkeypatch.setattr(
        seed_authenticity_service.SeedAuthenticityService,
        "_load",
        classmethod(lambda cls: (FakeModel(), checkpoint)),
    )

    result = seed_authenticity_service.SeedAuthenticityService.predict_image(image_path)

    assert result["status"] == "unsupported_or_uncalibrated_model"
    assert result["prediction"] is None
    assert result["confidence_percent"] is None
    assert result["classification_target"] is None
    assert result["class_probabilities_percent"] == {}
    assert "not evidence that the seeds are counterfeit" in result["diagnostic_rationale"]


def test_calibrated_image_origin_prediction_requires_more_than_85_percent(
    tmp_path, monkeypatch
):
    image_path = tmp_path / "seed.jpg"
    _write_image(image_path, (180, 100, 45))

    class FakeModel:
        def __init__(self, logits):
            self.logits = logits

        def __call__(self, tensor):
            return {
                "authenticity": self.logits,
                "taxonomy": torch.tensor([[0.0, 0.1, 0.2, 2.5, 0.3]]),
            }

    checkpoint = {
        "architecture": "efficientnet_b0_dual_head",
        "authenticity_class_to_idx": {"camera_photo": 0, "ai_generated": 1},
        "taxonomy_class_to_idx": {
            "Rice": 0,
            "Maize": 1,
            "Soybean": 2,
            "Cocoa": 3,
            "Wheat": 4,
        },
        "classification_task": "camera_photo_vs_ai_generated",
        "training_scope": "camera_photo_vs_ai_generated",
        "calibration_method": "temperature_scaling",
        "calibration_temperature": 1.0,
        "calibration_source_disjoint": True,
        "calibration_source_count": 120,
        "calibration_expected_calibration_error_percent": 5.0,
        "validation_authenticity_accuracy_percent": 90.0,
        "input_size": 32,
        "normalization_mean": [0.485, 0.456, 0.406],
        "normalization_std": [0.229, 0.224, 0.225],
    }

    monkeypatch.setattr(
        seed_authenticity_service.SeedAuthenticityService,
        "_load",
        classmethod(
            lambda cls: (FakeModel(torch.tensor([[0.1, 3.0]])), checkpoint)
        ),
    )
    high_confidence = seed_authenticity_service.SeedAuthenticityService.predict_image(
        image_path
    )

    assert high_confidence["status"] == "available"
    assert high_confidence["prediction"] == "AI_GENERATED"
    assert high_confidence["classification_target"] == "image_origin"
    assert high_confidence["confidence_percent"] > 85.0

    monkeypatch.setattr(
        seed_authenticity_service.SeedAuthenticityService,
        "_load",
        classmethod(
            lambda cls: (FakeModel(torch.tensor([[0.0, 1.734601]])), checkpoint)
        ),
    )
    threshold_confidence = seed_authenticity_service.SeedAuthenticityService.predict_image(
        image_path
    )

    assert threshold_confidence["status"] == "low_confidence"
    assert threshold_confidence["prediction"] is None
    assert threshold_confidence["confidence_percent"] is None


def test_invalid_image_returns_explicit_failure(tmp_path, monkeypatch):
    path = tmp_path / "invalid.jpg"
    path.write_text("not an image", encoding="utf-8")
    monkeypatch.setattr(
        seed_authenticity_service.SeedAuthenticityService,
        "_load",
        classmethod(lambda cls: (None, {})),
    )

    result = seed_authenticity_service.SeedAuthenticityService.predict_image(path)

    assert result["status"] == "invalid_image"
    assert result["confidence_percent"] is None
    assert result["prediction"] is None
