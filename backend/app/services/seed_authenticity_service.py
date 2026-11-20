"""Conservative inference for calibrated seed-image origin models."""
from __future__ import annotations

import logging
import math
from pathlib import Path
from threading import Lock
from typing import Any, Dict, Optional

from PIL import Image

logger = logging.getLogger(__name__)

MIN_CONFIDENCE_PERCENT = 85.0
MIN_CALIBRATION_SOURCE_COUNT = 30
MAX_CALIBRATION_ECE_PERCENT = 10.0
IMAGE_ORIGIN_CLASS_TO_IDX = {"camera_photo": 0, "ai_generated": 1}
MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "seed_authenticity_model.pth"
LEGACY_MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "seed_authenticity_mobilenet_v2.pth"
)
_MODEL = None
_CHECKPOINT: Optional[Dict[str, Any]] = None
_LOCK = Lock()


class SeedAuthenticityService:
    """Load a trained classifier without treating image edits as counterfeit seeds."""

    @staticmethod
    def _has_calibrated_origin_model(checkpoint: Dict[str, Any]) -> bool:
        temperature = checkpoint.get("calibration_temperature")
        calibration_count = checkpoint.get("calibration_source_count")
        calibration_ece = checkpoint.get("calibration_expected_calibration_error_percent")
        return (
            checkpoint.get("classification_task") == "camera_photo_vs_ai_generated"
            and checkpoint.get("authenticity_class_to_idx") == IMAGE_ORIGIN_CLASS_TO_IDX
            and checkpoint.get("calibration_method") == "temperature_scaling"
            and checkpoint.get("calibration_source_disjoint") is True
            and isinstance(temperature, (int, float))
            and math.isfinite(float(temperature))
            and float(temperature) > 0
            and isinstance(calibration_count, int)
            and calibration_count >= MIN_CALIBRATION_SOURCE_COUNT
            and isinstance(calibration_ece, (int, float))
            and math.isfinite(float(calibration_ece))
            and 0 <= float(calibration_ece) <= MAX_CALIBRATION_ECE_PERCENT
            and isinstance(
                checkpoint.get("validation_authenticity_accuracy_percent"),
                (int, float),
            )
            and checkpoint["validation_authenticity_accuracy_percent"] >= MIN_CONFIDENCE_PERCENT
        )

    @classmethod
    def _load(cls):
        global _MODEL, _CHECKPOINT
        if _MODEL is not None and _CHECKPOINT is not None:
            return _MODEL, _CHECKPOINT

        with _LOCK:
            if _MODEL is not None and _CHECKPOINT is not None:
                return _MODEL, _CHECKPOINT
            model_path = MODEL_PATH if MODEL_PATH.is_file() else LEGACY_MODEL_PATH
            if not model_path.is_file():
                raise FileNotFoundError(f"Seed authenticity checkpoint not found: {MODEL_PATH}")

            import torch
            from torch import nn
            from torchvision import models

            checkpoint = torch.load(model_path, map_location="cpu", weights_only=True)
            architecture = checkpoint.get("architecture", "mobilenet_v2")
            if architecture == "efficientnet_b0_dual_head":
                from app.services.seed_authenticity_model import build_seed_model

                auth_classes = checkpoint.get("authenticity_class_to_idx")
                taxonomy_classes = checkpoint.get("taxonomy_class_to_idx")
                supported_class_mappings = (
                    {"authentic": 0, "synthetic_filter_manipulated": 1},
                    IMAGE_ORIGIN_CLASS_TO_IDX,
                )
                if auth_classes not in supported_class_mappings or not isinstance(
                    taxonomy_classes, dict
                ) or len(taxonomy_classes) < 2:
                    raise ValueError("Seed checkpoint has unsupported dual-head class mappings.")
                model = build_seed_model(len(taxonomy_classes))
            elif architecture == "mobilenet_v2":
                if checkpoint.get("class_to_idx") != {"fake": 0, "genuine": 1}:
                    raise ValueError("Legacy seed checkpoint has an unsupported class mapping.")
                model = models.mobilenet_v2(weights=None)
                model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, 2)
            else:
                raise ValueError(f"Unsupported seed authenticity architecture: {architecture}")
            model.load_state_dict(checkpoint["model_state_dict"], strict=True)
            model.eval()
            checkpoint["architecture"] = architecture
            _MODEL = model
            _CHECKPOINT = checkpoint

        return _MODEL, _CHECKPOINT

    @classmethod
    def predict_image(cls, image_path: str | Path) -> Dict[str, Any]:
        try:
            model, checkpoint = cls._load()
        except FileNotFoundError as exc:
            return {
                "status": "awaiting_model_training",
                "prediction": None,
                "confidence_percent": None,
                "class_probabilities_percent": {},
                "diagnostic_rationale": (
                    "No supported seed-image model checkpoint is installed "
                    f"({exc}). Authenticity is inconclusive; no classification or confidence was produced."
                ),
            }

        import torch
        from torchvision import transforms

        input_size = int(checkpoint.get("input_size", 224))
        mean = checkpoint.get("normalization_mean", [0.485, 0.456, 0.406])
        std = checkpoint.get("normalization_std", [0.229, 0.224, 0.225])
        try:
            with Image.open(image_path) as image:
                image = image.convert("RGB")
                if checkpoint.get("architecture") == "efficientnet_b0_dual_head":
                    from app.services.seed_image_preprocessing import (
                        image_quality_diagnostics,
                        normalize_seed_image,
                    )

                    diagnostics = image_quality_diagnostics(image)
                    image = normalize_seed_image(image)
                else:
                    diagnostics = {}
                preprocessing = transforms.Compose([
                    transforms.Resize((input_size, input_size)),
                    transforms.ToTensor(),
                    transforms.Normalize(mean, std),
                ])
                tensor = preprocessing(image).unsqueeze(0)
        except (OSError, ValueError) as exc:
            return {
                "status": "invalid_image",
                "prediction": None,
                "confidence_percent": None,
                "class_probabilities_percent": {},
                "diagnostic_rationale": f"The authenticity model could not decode the uploaded image: {exc}.",
            }

        with torch.inference_mode():
            output = model(tensor)

        if checkpoint.get("architecture") == "efficientnet_b0_dual_head":
            observed = {
                "mean_saturation_percent": diagnostics["saturation_mean_percent"],
                "clipped_pixel_percent": diagnostics["clipped_pixel_percent"],
                "brightness_mean_percent": diagnostics["brightness_mean_percent"],
                "contrast_stddev": diagnostics["contrast_stddev"],
                "sharpness_laplacian_variance": diagnostics[
                    "sharpness_laplacian_variance"
                ],
            }
            if not cls._has_calibrated_origin_model(checkpoint):
                classification_task = checkpoint.get(
                    "training_scope", "unreported training scope"
                )
                if (
                    checkpoint.get("classification_task")
                    != "camera_photo_vs_ai_generated"
                    or checkpoint.get("authenticity_class_to_idx")
                    != IMAGE_ORIGIN_CLASS_TO_IDX
                ):
                    limitation = (
                        f"The installed model was trained for {classification_task}, "
                        "not camera-photo versus AI-generated-image classification."
                    )
                elif not (
                    checkpoint.get("calibration_method") == "temperature_scaling"
                    and checkpoint.get("calibration_source_disjoint") is True
                    and isinstance(
                        checkpoint.get("calibration_temperature"), (int, float)
                    )
                    and math.isfinite(float(checkpoint["calibration_temperature"]))
                    and float(checkpoint["calibration_temperature"]) > 0
                    and isinstance(checkpoint.get("calibration_source_count"), int)
                    and checkpoint["calibration_source_count"]
                    >= MIN_CALIBRATION_SOURCE_COUNT
                    and isinstance(
                        checkpoint.get(
                            "calibration_expected_calibration_error_percent"
                        ),
                        (int, float),
                    )
                    and math.isfinite(
                        float(
                            checkpoint[
                                "calibration_expected_calibration_error_percent"
                            ]
                        )
                    )
                    and 0
                    <= checkpoint[
                        "calibration_expected_calibration_error_percent"
                    ]
                    <= MAX_CALIBRATION_ECE_PERCENT
                ):
                    limitation = (
                        "The image-origin model has no valid independent temperature "
                        "calibration."
                    )
                else:
                    limitation = (
                        "The calibrated image-origin model's held-out accuracy is below "
                        f"{MIN_CONFIDENCE_PERCENT:.1f}%."
                    )
                return {
                    "status": "unsupported_or_uncalibrated_model",
                    "prediction": None,
                    "confidence_percent": None,
                    "class_probabilities_percent": {},
                    "classification_target": None,
                    "image_diagnostics": observed,
                    "model_name": "EfficientNet-B0 seed image classifier",
                    "validation_accuracy_percent": checkpoint.get(
                        "validation_authenticity_accuracy_percent"
                    ),
                    "diagnostic_rationale": (
                        "Image-origin classification is inconclusive. "
                        f"{limitation} Model scores are not reported as confidence, and image "
                        "artifacts or lighting variation are not evidence that the seeds are "
                        "counterfeit. Physical defects may be visually screened, but seed-lot "
                        "authenticity requires validated reference testing."
                    ),
                }

            temperature = float(checkpoint["calibration_temperature"])
            auth_probabilities = (
                torch.softmax(output["authenticity"] / temperature, dim=1)[0]
                .cpu()
                .tolist()
            )
            authenticity_mapping = {
                int(index): label
                for label, index in checkpoint["authenticity_class_to_idx"].items()
            }
            auth_class_probabilities = {
                authenticity_mapping[index]: round(float(probability) * 100.0, 2)
                for index, probability in enumerate(auth_probabilities)
            }
            predicted_authenticity = authenticity_mapping[
                int(max(range(len(auth_probabilities)), key=auth_probabilities.__getitem__))
            ]
            confidence = auth_class_probabilities[predicted_authenticity]
            is_actionable = confidence > MIN_CONFIDENCE_PERCENT
            prediction = (
                "AI_GENERATED" if predicted_authenticity == "ai_generated" else "CAMERA_PHOTO"
            ) if is_actionable else None
            status = "available" if is_actionable else "low_confidence"
            rationale = (
                f"The calibrated image-origin model score is {confidence:.2f}%; "
                f"classification requires strictly more than {MIN_CONFIDENCE_PERCENT:.1f}%. "
                "This assesses image origin only, not whether the photographed seed lot is "
                "genuine, counterfeit, viable, or certified."
            )
            return {
                "status": status,
                "prediction": prediction,
                "confidence_percent": confidence if is_actionable else None,
                "class_probabilities_percent": auth_class_probabilities,
                "classification_target": "image_origin",
                "image_diagnostics": observed,
                "model_name": "Calibrated EfficientNet-B0 image-origin model",
                "validation_accuracy_percent": checkpoint[
                    "validation_authenticity_accuracy_percent"
                ],
                "diagnostic_rationale": rationale,
            }

        validation_accuracy = checkpoint.get("validation_accuracy_percent")
        return {
            "status": "unsupported_or_uncalibrated_model",
            "prediction": None,
            "confidence_percent": None,
            "class_probabilities_percent": {},
            "classification_target": None,
            "model_name": "MobileNetV2 Genuine-vs-Fake seed image classifier",
            "validation_accuracy_percent": validation_accuracy,
            "diagnostic_rationale": (
                "The legacy model's genuine/fake labels are not calibrated for camera-photo "
                "versus AI-generated-image detection and cannot establish seed-lot "
                "counterfeiting. No classification or confidence is reported."
            ),
        }
