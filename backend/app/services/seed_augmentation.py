"""Albumentations field-lighting robustness for Seed AI training and inference."""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def isolate_seed_background(image: np.ndarray) -> np.ndarray:
    """
    Suppress soil/hand/table background so the seed occupies the frame.
    Uses HSV + largest-contour masking; falls back to the original image.
    """
    try:
        import cv2
    except Exception:
        return image

    if image is None or image.size == 0:
        return image
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    seed_mask = ((sat > 35) & (val > 40) & (val < 245)).astype(np.uint8) * 255
    kernel = np.ones((5, 5), np.uint8)
    seed_mask = cv2.morphologyEx(seed_mask, cv2.MORPH_OPEN, kernel)
    seed_mask = cv2.morphologyEx(seed_mask, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(seed_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return image
    largest = max(contours, key=cv2.contourArea)
    if cv2.contourArea(largest) < 80:
        return image
    mask = np.zeros(seed_mask.shape, dtype=np.uint8)
    cv2.drawContours(mask, [largest], -1, 255, thickness=-1)
    mask = cv2.dilate(mask, kernel, iterations=1)
    bg = np.full_like(image, 32)
    isolated = np.where(mask[:, :, None] == 255, image, bg)
    x, y, w, h = cv2.boundingRect(largest)
    pad = int(max(w, h) * 0.15)
    x1, y1 = max(0, x - pad), max(0, y - pad)
    x2, y2 = min(image.shape[1], x + w + pad), min(image.shape[0], y + h + pad)
    crop = isolated[y1:y2, x1:x2]
    return crop if crop.size else image


def _replace_background_image(image: np.ndarray, **kwargs) -> np.ndarray:
    return RandomBackgroundReplace(p=1.0)(image)


class RandomBackgroundReplace:
    """Replace low-saturation background pixels with random soil-like colours."""

    def __init__(self, p: float = 0.5):
        self.p = p

    def __call__(self, image: np.ndarray, **kwargs) -> np.ndarray:
        if np.random.rand() > self.p:
            return image
        hsv_like = image.astype(np.float32)
        sat = hsv_like.std(axis=2)
        bg = sat < 18.0
        soil = np.stack(
            [
                np.random.randint(70, 140, size=image.shape[:2]),
                np.random.randint(50, 110, size=image.shape[:2]),
                np.random.randint(20, 70, size=image.shape[:2]),
            ],
            axis=-1,
        ).astype(np.uint8)
        out = image.copy()
        out[bg] = soil[bg]
        return out


def _safe_op(factory):
    try:
        return factory()
    except Exception:
        return None


def build_training_transform(image_size: int = 160):
    import albumentations as A

    candidates = [
        lambda: A.Rotate(limit=35, border_mode=0, p=0.85),
        lambda: A.RandomBrightnessContrast(brightness_limit=0.4, contrast_limit=0.4, p=0.9),
        lambda: A.HueSaturationValue(hue_shift_limit=12, sat_shift_limit=25, val_shift_limit=20, p=0.5),
        lambda: A.CLAHE(clip_limit=3.0, tile_grid_size=(8, 8), p=0.45),
        lambda: A.GaussNoise(p=0.35),
        lambda: A.MotionBlur(blur_limit=5, p=0.2),
        lambda: A.CoarseDropout(
            num_holes_range=(1, 6),
            hole_height_range=(8, 28),
            hole_width_range=(8, 28),
            fill=20,
            p=0.4,
        ),
        lambda: A.CoarseDropout(max_holes=6, max_height=28, max_width=28, fill_value=20, p=0.4),
        lambda: A.Lambda(image=_replace_background_image, p=0.45),
    ]
    ops = [op for factory in candidates if (op := _safe_op(factory)) is not None]
    # Keep only one CoarseDropout if both constructors succeeded.
    dropout_seen = False
    deduped = []
    for op in ops:
        if op.__class__.__name__ == "CoarseDropout":
            if dropout_seen:
                continue
            dropout_seen = True
        deduped.append(op)
    deduped.extend(
        [
            A.Resize(image_size, image_size),
            A.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            _to_tensor(),
        ]
    )
    return A.Compose(deduped)


def build_inference_transform(image_size: int = 160):
    import albumentations as A

    return A.Compose(
        [
            A.CLAHE(clip_limit=2.0, tile_grid_size=(8, 8), p=1.0),
            A.Resize(image_size, image_size),
            A.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
            _to_tensor(),
        ]
    )


def _to_tensor():
    try:
        from albumentations.pytorch import ToTensorV2

        return ToTensorV2()
    except Exception:
        import albumentations as A

        return A.ToTensorV2() if hasattr(A, "ToTensorV2") else A.NoOp()


def apply_inference_pipeline(
    rgb_image: np.ndarray,
    isolate_background: bool = True,
) -> Tuple[Any, Dict[str, Any]]:
    """
    Deterministic field-photo robustness before MobileNetV3 inference.
    Random brightness/contrast/rotation belong to training; inference uses
    CLAHE + mild lighting equalization + optional background isolation.
    """
    notes = {
        "library": "albumentations",
        "background_isolation": False,
        "ops": ["CLAHE", "resize_160", "imagenet_normalize"],
    }
    image = rgb_image
    if isolate_background:
        isolated = isolate_seed_background(rgb_image)
        if isolated is not None and isolated.size:
            image = isolated
            notes["background_isolation"] = True
            notes["ops"] = ["background_isolation"] + notes["ops"]
    transform = build_inference_transform()
    out = transform(image=image)
    return out["image"], notes
