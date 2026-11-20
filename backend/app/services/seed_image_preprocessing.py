"""Conservative image normalization for seed-image model inputs."""
from __future__ import annotations

from typing import Dict

import cv2
import numpy as np
from PIL import Image


def normalize_seed_image(image: Image.Image) -> Image.Image:
    """Normalize mild illumination/color variation without claiming to undo edits."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)

    means = rgb.reshape(-1, 3).mean(axis=0)
    gray_mean = float(means.mean())
    gains = np.clip(gray_mean / np.maximum(means, 1.0), 0.85, 1.18)
    balanced = np.clip(rgb.astype(np.float32) * gains, 0, 255).astype(np.uint8)

    lab = cv2.cvtColor(balanced, cv2.COLOR_RGB2LAB)
    lightness, a_channel, b_channel = cv2.split(lab)
    lightness = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8)).apply(lightness)
    normalized = cv2.cvtColor(
        cv2.merge((lightness, a_channel, b_channel)),
        cv2.COLOR_LAB2RGB,
    )

    softened = cv2.GaussianBlur(normalized, (0, 0), sigmaX=0.7)
    sharpened = cv2.addWeighted(normalized, 1.15, softened, -0.15, 0)
    return Image.fromarray(sharpened)


def image_quality_diagnostics(image: Image.Image) -> Dict[str, float]:
    """Return observable image statistics, not causal explanations of a verdict."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    clipped = np.any((rgb <= 2) | (rgb >= 253), axis=2)
    return {
        "clipped_pixel_percent": round(float(clipped.mean()) * 100.0, 2),
        "saturation_mean_percent": round(float(hsv[..., 1].mean()) / 255.0 * 100.0, 2),
        "brightness_mean_percent": round(float(hsv[..., 2].mean()) / 255.0 * 100.0, 2),
        "contrast_stddev": round(float(gray.std()), 2),
        "sharpness_laplacian_variance": round(
            float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2
        ),
    }
