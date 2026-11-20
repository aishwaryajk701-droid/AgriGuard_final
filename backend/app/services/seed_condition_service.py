"""Separate WheatVision healthy-vs-damage image classifier.
This model does not determine genuine/counterfeit authenticity.
"""
from pathlib import Path
from threading import Lock

_MODEL = None
_CLASSES = None
_LOCK = Lock()

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "ml" / "seed_condition_mobilenetv3_small.pt"


from typing import Optional, List, Dict, Any

class SeedConditionService:
    @classmethod
    def _load(cls):
        global _MODEL, _CLASSES
        if _MODEL is not None:
            return _MODEL, _CLASSES

        with _LOCK:
            if _MODEL is not None:
                return _MODEL, _CLASSES

            import torch
            from torch import nn
            from torchvision import models

            if not MODEL_PATH.is_file():
                raise FileNotFoundError("Physical-condition model checkpoint is missing.")

            checkpoint = torch.load(
                MODEL_PATH, map_location="cpu", weights_only=True
            )
            class_to_idx = checkpoint.get("class_to_idx")
            if not isinstance(class_to_idx, dict) or set(class_to_idx) != {"damage", "healthy"}:
                raise ValueError("Unexpected class mapping in checkpoint.")

            model = models.mobilenet_v3_small(weights=None)
            model.classifier[-1] = nn.Linear(
                model.classifier[-1].in_features, len(class_to_idx)
            )
            model.load_state_dict(checkpoint["model_state_dict"], strict=True)
            model.eval()

            _MODEL = model
            _CLASSES = {
                int(index): label for label, index in class_to_idx.items()
            }

        return _MODEL, _CLASSES

    @classmethod
    def predict_image(
        cls,
        image_path: str,
        seed_bbox: Optional[List[int]] = None,
        seed_crop_type: Optional[str] = None
    ) -> Dict[str, Any]:
        # Gating on crop type: WheatVision MobileNetV3 is trained and validated specifically for Wheat
        crop_clean = (seed_crop_type or "Wheat").strip().lower()
        if crop_clean != "wheat":
            return {
                "status": "unsupported_crop",
                "task": "healthy_vs_damage_image_classification",
                "predicted_class": None,
                "predicted_class_score_percent": None,
                "class_scores_percent": {},
                "model_name": "MobileNetV3-Small WheatVision baseline",
                "training_dataset": "WheatVision",
                "supported_crops": ["Wheat"],
                "evaluated_crop": seed_crop_type,
                "seed_isolated_crop": False,
                "crop_region": None,
                "message": (
                    f"Physical-condition classifier is trained and validated specifically for Wheat (WheatVision dataset). "
                    f"Physical condition assessment is not supported for {seed_crop_type} to prevent unvalidated classification. "
                    "2D visual morphological screening was completed."
                ),
                "score_note": "Condition model is supported for Wheat only. Authenticity is not verified from 2D images."
            }

        try:
            model, classes = cls._load()
        except FileNotFoundError as fnf:
            return {
                "status": "unavailable",
                "task": "healthy_vs_damage_image_classification",
                "predicted_class": None,
                "predicted_class_score_percent": None,
                "class_scores_percent": {},
                "model_name": "MobileNetV3-Small WheatVision baseline",
                "training_dataset": "WheatVision",
                "supported_crops": ["Wheat"],
                "seed_isolated_crop": False,
                "crop_region": None,
                "message": f"Physical-condition model file missing: {str(fnf)}. Condition classification unavailable.",
                "score_note": "Model checkpoint not found. Visual screening preserved."
            }
        except Exception as err:
            return {
                "status": "unavailable",
                "task": "healthy_vs_damage_image_classification",
                "predicted_class": None,
                "predicted_class_score_percent": None,
                "class_scores_percent": {},
                "model_name": "MobileNetV3-Small WheatVision baseline",
                "training_dataset": "WheatVision",
                "supported_crops": ["Wheat"],
                "seed_isolated_crop": False,
                "crop_region": None,
                "message": f"Physical-condition model could not run: {str(err)}.",
                "score_note": "Model execution error. Visual screening preserved."
            }

        import numpy as np
        import torch
        from PIL import Image

        try:
            with Image.open(image_path) as image:
                image = image.convert("RGB")
                img_w, img_h = image.size

                # If seed_bbox is provided and the seed is small relative to the frame
                # (e.g. from a phone camera taken from a distance), isolate the seed
                # with proportional margins to remove background clutter before inference.
                is_cropped = False
                crop_coordinates = None
                if seed_bbox and len(seed_bbox) == 4:
                    bx, by, bw, bh = seed_bbox
                    if bw > 15 and bh > 15 and (bw < img_w * 0.85 or bh < img_h * 0.85):
                        side = int(max(bw, bh) * 1.5)
                        cx = bx + bw // 2
                        cy = by + bh // 2
                        x1 = max(0, cx - side // 2)
                        y1 = max(0, cy - side // 2)
                        x2 = min(img_w, x1 + side)
                        y2 = min(img_h, y1 + side)
                        # Re-adjust x1/y1 if clamping happened at borders
                        if (x2 - x1) < side and x1 > 0:
                            x1 = max(0, x2 - side)
                        if (y2 - y1) < side and y1 > 0:
                            y1 = max(0, y2 - side)
                        if (x2 - x1) >= 20 and (y2 - y1) >= 20:
                            image = image.crop((x1, y1, x2, y2))
                            is_cropped = True
                            crop_coordinates = [int(x1), int(y1), int(x2), int(y2)]

                rgb = np.array(image)
                aug_notes = {"library": "pending"}
                try:
                    from app.services.seed_augmentation import apply_inference_pipeline

                    tensor, aug_notes = apply_inference_pipeline(rgb, isolate_background=not is_cropped)
                    if hasattr(tensor, "unsqueeze"):
                        if tensor.dim() == 3:
                            tensor = tensor.unsqueeze(0)
                    else:
                        chw = np.transpose(np.asarray(tensor), (2, 0, 1))
                        tensor = torch.from_numpy(chw).float().unsqueeze(0)
                except Exception:
                    from torchvision import transforms

                    preprocessing = transforms.Compose([
                        transforms.Resize((160, 160)),
                        transforms.ToTensor(),
                        transforms.Normalize(
                            [0.485, 0.456, 0.406],
                            [0.229, 0.224, 0.225],
                        ),
                    ])
                    tensor = preprocessing(image).unsqueeze(0)
                    aug_notes = {"library": "torchvision_fallback", "ops": ["resize_160"]}
        except Exception as img_err:
            return {
                "status": "invalid_image",
                "task": "healthy_vs_damage_image_classification",
                "predicted_class": None,
                "predicted_class_score_percent": None,
                "class_scores_percent": {},
                "model_name": "MobileNetV3-Small WheatVision baseline",
                "training_dataset": "WheatVision",
                "supported_crops": ["Wheat"],
                "seed_isolated_crop": False,
                "crop_region": None,
                "message": f"Could not open image for condition classification: {str(img_err)}.",
                "score_note": "Invalid image file."
            }

        with torch.no_grad():
            probabilities = torch.softmax(model(tensor), dim=1)[0].cpu().tolist()

        labels = {classes[i]: float(probabilities[i]) for i in range(len(probabilities))}
        predicted = max(labels, key=labels.get)

        return {
            "status": "available",
            "task": "healthy_vs_damage_image_classification",
            "predicted_class": predicted,
            "predicted_class_score_percent": round(labels[predicted] * 100, 2),
            "class_scores_percent": {
                label: round(score * 100, 2) for label, score in labels.items()
            },
            "model_name": "MobileNetV3-Small WheatVision baseline",
            "training_dataset": "WheatVision",
            "supported_crops": ["Wheat"],
            "seed_isolated_crop": is_cropped,
            "crop_region": crop_coordinates,
            "augmentation": aug_notes,
            "score_note": (
                "Model score is not a calibrated probability and does not "
                "indicate genuine/counterfeit authenticity. "
                "Albumentations field-lighting robustness (CLAHE, contrast equalization, "
                "background isolation) is applied before inference; random brightness/"
                "contrast/rotation are used in training to reduce overfitting to studio photos."
            ),
        }
