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
    def predict_image(cls, image_path: str, seed_bbox: Optional[List[int]] = None):
        import torch
        from PIL import Image
        from torchvision import transforms

        model, classes = cls._load()
        preprocessing = transforms.Compose([
            transforms.Resize((160, 160)),
            transforms.ToTensor(),
            transforms.Normalize(
                [0.485, 0.456, 0.406],
                [0.229, 0.224, 0.225],
            ),
        ])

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

            tensor = preprocessing(image).unsqueeze(0)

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
            "seed_isolated_crop": is_cropped,
            "crop_region": crop_coordinates,
            "score_note": (
                "Model score is not a calibrated probability and does not "
                "indicate genuine/counterfeit authenticity."
            ),
        }
