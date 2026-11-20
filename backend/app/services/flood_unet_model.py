"""
AgriGuard V6 — Production Flood Segmentation U-Net Module
File: backend/app/services/flood_unet_model.py

Defines the exact ImprovedResidualSARUNet architecture, weights loader,
and preprocessing pipeline corresponding to checkpoint:
evidence_audit_20261018_124600/experimental_flood_segmentation_unet_20261019_230000/improved_best_flood_unet_weights.pth
"""

import os
import logging
from typing import Optional, Dict, Any, Tuple
import numpy as np

logger = logging.getLogger(__name__)

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    HAS_TORCH = True
except ImportError:
    torch = None
    nn = None
    F = None
    HAS_TORCH = False

# Module-level cached model singleton
_CACHED_UNET_MODEL = None
_CACHED_WEIGHTS_PATH = None


if HAS_TORCH:
    class ResBlock(nn.Module):
        def __init__(self, in_ch: int, out_ch: int):
            super().__init__()
            self.conv = nn.Sequential(
                nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1, bias=False),
                nn.BatchNorm2d(out_ch),
                nn.ReLU(inplace=True),
                nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1, bias=False),
                nn.BatchNorm2d(out_ch)
            )
            self.shortcut = nn.Sequential()
            if in_ch != out_ch:
                self.shortcut = nn.Sequential(
                    nn.Conv2d(in_ch, out_ch, kernel_size=1, bias=False),
                    nn.BatchNorm2d(out_ch)
                )
            self.relu = nn.ReLU(inplace=True)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return self.relu(self.conv(x) + self.shortcut(x))

    class SEBlock(nn.Module):
        def __init__(self, channels: int, reduction: int = 8):
            super().__init__()
            self.fc = nn.Sequential(
                nn.AdaptiveAvgPool2d(1),
                nn.Flatten(),
                nn.Linear(channels, max(channels // reduction, 4)),
                nn.ReLU(inplace=True),
                nn.Linear(max(channels // reduction, 4), channels),
                nn.Sigmoid()
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            b, c, _, _ = x.shape
            w = self.fc(x).view(b, c, 1, 1)
            return x * w

    class ImprovedResidualSARUNet(nn.Module):
        def __init__(self, in_channels: int = 3, out_channels: int = 1):
            super().__init__()
            # Encoder
            self.enc1 = ResBlock(in_channels, 24)
            self.pool1 = nn.MaxPool2d(2)
            self.enc2 = ResBlock(24, 48)
            self.pool2 = nn.MaxPool2d(2)
            self.enc3 = ResBlock(48, 96)
            self.pool3 = nn.MaxPool2d(2)

            # Bottleneck with Channel Attention
            self.bottleneck = ResBlock(96, 192)
            self.se = SEBlock(192)

            # Decoder
            self.up3 = nn.ConvTranspose2d(192, 96, kernel_size=2, stride=2)
            self.dec3 = ResBlock(192, 96)
            self.up2 = nn.ConvTranspose2d(96, 48, kernel_size=2, stride=2)
            self.dec2 = ResBlock(96, 48)
            self.up1 = nn.ConvTranspose2d(48, 24, kernel_size=2, stride=2)
            self.dec1 = ResBlock(48, 24)

            # Final classification head
            self.final_conv = nn.Conv2d(24, out_channels, kernel_size=1)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            e1 = self.enc1(x)
            e2 = self.enc2(self.pool1(e1))
            e3 = self.enc3(self.pool2(e2))

            b = self.bottleneck(self.pool3(e3))
            b = self.se(b)

            d3 = self.up3(b)
            d3 = self.dec3(torch.cat([d3, e3], dim=1))

            d2 = self.up2(d3)
            d2 = self.dec2(torch.cat([d2, e2], dim=1))

            d1 = self.up1(d2)
            d1 = self.dec1(torch.cat([d1, e1], dim=1))

            logits = self.final_conv(d1)
            return logits
else:
    class ImprovedResidualSARUNet:
        pass


def get_flood_unet_model(weights_path: Optional[str] = None) -> Tuple[Optional[Any], Optional[str]]:
    """
    Returns the cached singleton instance of ImprovedResidualSARUNet with loaded weights.
    Returns (model, error_message).
    """
    global _CACHED_UNET_MODEL, _CACHED_WEIGHTS_PATH

    if not HAS_TORCH:
        return None, "PyTorch library is not installed in the environment."

    if weights_path is None:
        from app.config import settings
        weights_path = getattr(settings, "FLOOD_UNET_WEIGHTS_PATH", None)

    if not weights_path or not os.path.isfile(weights_path):
        return None, f"MODEL_WEIGHTS_NOT_FOUND: Checkpoint file does not exist at '{weights_path}'"

    # Reuse cached model if weights path is identical
    if _CACHED_UNET_MODEL is not None and _CACHED_WEIGHTS_PATH == weights_path:
        return _CACHED_UNET_MODEL, None

    try:
        model = ImprovedResidualSARUNet(in_channels=3, out_channels=1)
        state_dict = torch.load(weights_path, map_location="cpu")
        model.load_state_dict(state_dict)
        model.eval()
        _CACHED_UNET_MODEL = model
        _CACHED_WEIGHTS_PATH = weights_path
        logger.info(f"Loaded ImprovedResidualSARUNet weights from {weights_path}")
        return model, None
    except Exception as e:
        logger.error(f"Failed to load ImprovedResidualSARUNet weights: {e}")
        return None, f"WEIGHTS_LOAD_FAILED: {str(e)}"


def run_flood_unet_inference(
    vv_db: np.ndarray,
    vh_db: np.ndarray,
    valid_mask: Optional[np.ndarray] = None,
    threshold: float = 0.350,
    weights_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Executes full production inference with ImprovedResidualSARUNet.
    Ensures identical 3-channel feature construction, padding for non-modulo-8
    farm raster windows, and strict valid pixel masking.
    """
    model, load_err = get_flood_unet_model(weights_path)
    if model is None:
        return {
            "success": False,
            "reason": load_err,
            "water_mask": None,
            "probabilities": None
        }

    if not isinstance(vv_db, np.ndarray) or not isinstance(vh_db, np.ndarray):
        return {
            "success": False,
            "reason": "INVALID_INPUT_TYPE: vv_db and vh_db must be NumPy ndarrays.",
            "water_mask": None,
            "probabilities": None
        }

    if vv_db.shape != vh_db.shape:
        return {
            "success": False,
            "reason": f"DIMENSION_MISMATCH: vv_db {vv_db.shape} != vh_db {vh_db.shape}",
            "water_mask": None,
            "probabilities": None
        }

    h, w = vv_db.shape
    if h == 0 or w == 0:
        return {
            "success": False,
            "reason": "EMPTY_WINDOW: Input raster window has zero dimensions.",
            "water_mask": None,
            "probabilities": None
        }

    # 1. Identical 3-Channel Feature Preprocessing
    # Channel 0: VV in [-35.0, 5.0] dB -> [0.0, 1.0]
    vv_norm = np.clip((vv_db - (-35.0)) / 40.0, 0.0, 1.0)
    vv_norm[~np.isfinite(vv_db)] = 0.0

    # Channel 1: VH in [-45.0, -5.0] dB -> [0.0, 1.0]
    vh_norm = np.clip((vh_db - (-45.0)) / 40.0, 0.0, 1.0)
    vh_norm[~np.isfinite(vh_db)] = 0.0

    # Channel 2: Cross-Polar Difference (VH - VV) in [-25.0, 5.0] dB -> [0.0, 1.0]
    ratio = np.full(vv_db.shape, np.nan, dtype=np.float32)
    both_finite = np.isfinite(vv_db) & np.isfinite(vh_db)
    ratio[both_finite] = vh_db[both_finite] - vv_db[both_finite]
    ratio_norm = np.clip((ratio - (-25.0)) / 30.0, 0.0, 1.0)
    ratio_norm[~np.isfinite(ratio)] = 0.0

    img_np = np.stack([vv_norm, vh_norm, ratio_norm], axis=0).astype(np.float32)  # (3, H, W)
    img_tensor = torch.from_numpy(img_np).unsqueeze(0)  # (1, 3, H, W)

    # 2. Model Forward Pass: Single Pass (H, W <= 512) vs Memory-Bounded Tiled Windowing (H, W > 512 up to 2048)
    if h <= 512 and w <= 512:
        pad_h = (8 - (h % 8)) % 8
        pad_w = (8 - (w % 8)) % 8
        padded = False

        if pad_h > 0 or pad_w > 0:
            padded = True
            img_tensor = F.pad(img_tensor, (0, pad_w, 0, pad_h), mode="replicate")

        with torch.no_grad():
            logits = model(img_tensor)
            probs_tensor = torch.sigmoid(logits)
            if padded:
                probs_tensor = probs_tensor[:, :, :h, :w]
            probs = probs_tensor[0, 0].cpu().numpy()
    else:
        # Safe memory-bounded tiled windowing (512x512 with 64-pixel overlap for seamless edge blending)
        probs = np.zeros((h, w), dtype=np.float32)
        weight = np.zeros((h, w), dtype=np.float32)
        tile_size = 512
        stride = 448  # 64 px overlap

        with torch.no_grad():
            for r0 in range(0, h, stride):
                r1 = min(h, r0 + tile_size)
                for c0 in range(0, w, stride):
                    c1 = min(w, c0 + tile_size)
                    sub_tensor = img_tensor[:, :, r0:r1, c0:c1]
                    sub_h = r1 - r0
                    sub_w = c1 - c0
                    pad_sub_h = (8 - (sub_h % 8)) % 8
                    pad_sub_w = (8 - (sub_w % 8)) % 8
                    padded_sub = False
                    if pad_sub_h > 0 or pad_sub_w > 0:
                        padded_sub = True
                        sub_tensor = F.pad(sub_tensor, (0, pad_sub_w, 0, pad_sub_h), mode="replicate")

                    sub_logits = model(sub_tensor)
                    sub_probs = torch.sigmoid(sub_logits)
                    if padded_sub:
                        sub_probs = sub_probs[:, :, :sub_h, :sub_w]
                    sub_arr = sub_probs[0, 0].cpu().numpy()

                    probs[r0:r1, c0:c1] += sub_arr
                    weight[r0:r1, c0:c1] += 1.0

        weight = np.maximum(weight, 1.0)
        probs = probs / weight

    # 4. Strict Valid Pixel Masking
    if valid_mask is not None:
        eval_mask = (valid_mask == 1) & both_finite
    else:
        eval_mask = both_finite

    water_mask = eval_mask & (probs > threshold)

    return {
        "success": True,
        "reason": None,
        "water_mask": water_mask,
        "probabilities": probs,
        "eval_mask": eval_mask,
        "threshold": threshold,
        "model_name": "ImprovedResidualSARUNet"
    }
