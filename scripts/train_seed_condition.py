"""Retrain MobileNetV3-Small seed condition with albumentations field-photo augmentations.

Expected layout:
    data/seed_condition/healthy/*.jpg
    data/seed_condition/damage/*.jpg
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.seed_augmentation import build_training_transform, isolate_seed_background


def load_folder(root: Path):
    samples = []
    for label, name in enumerate(("damage", "healthy")):
        folder = root / name
        if not folder.is_dir():
            continue
        for path in folder.glob("*"):
            if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                samples.append((path, label))
    return samples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--out", type=Path, default=ROOT / "backend" / "app" / "models" / "ml" / "seed_condition_mobilenetv3_small.pt")
    args = parser.parse_args()

    samples = load_folder(args.data_dir)
    if len(samples) < 8:
        raise SystemExit("Need images under data-dir/healthy and data-dir/damage.")

    import torch
    from torch import nn
    from torch.utils.data import DataLoader, Dataset
    from torchvision import models

    transform = build_training_transform()

    class SeedFolder(Dataset):
        def __len__(self):
            return len(samples)

        def __getitem__(self, idx):
            path, label = samples[idx]
            with Image.open(path) as img:
                rgb = np.array(img.convert("RGB"))
            rgb = isolate_seed_background(rgb)
            tensor = transform(image=rgb)["image"]
            return tensor, torch.tensor(label, dtype=torch.long)

    loader = DataLoader(SeedFolder(), batch_size=16, shuffle=True, drop_last=False)
    model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, 2)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    loss_fn = nn.CrossEntropyLoss()
    model.train()
    for epoch in range(args.epochs):
        running = 0.0
        n = 0
        for xb, yb in loader:
            opt.zero_grad()
            logits = model(xb)
            loss = loss_fn(logits, yb)
            loss.backward()
            opt.step()
            running += float(loss.item()) * len(xb)
            n += len(xb)
        print(f"epoch {epoch + 1}/{args.epochs} loss={running / max(n, 1):.4f}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "class_to_idx": {"damage": 0, "healthy": 1},
            "augmentation": "albumentations field-lighting (brightness, contrast, rotation, background replace)",
        },
        args.out,
    )
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
