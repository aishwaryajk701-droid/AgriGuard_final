"""Train a dual-head seed classifier with synthetic filter-manipulation negatives.

The binary head learns authentic-source versus synthetically manipulated photos.
It is not a counterfeit-seed classifier and cannot establish genetic purity,
certification, chemical composition, or viability.
"""
from __future__ import annotations

import argparse
import io
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import torch
from PIL import Image, ImageEnhance, ImageFilter, UnidentifiedImageError
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

from app.services.seed_authenticity_model import build_seed_model
from app.services.seed_image_preprocessing import normalize_seed_image

TAXONOMY = ("Rice", "Maize", "Soybean", "Cocoa", "Wheat")
TAXONOMY_TO_INDEX = {name: index for index, name in enumerate(TAXONOMY)}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
AUTHENTIC_DATASET = {
    "rice": Path(
        r"C:\Users\HP\Downloads\AgriGuard_Seed_Training_Workspace\rice"
    ),
    "cocoa_maize_soy": Path(
        r"C:\Users\HP\Downloads\AgriGuard_Seed_Training_Workspace\cocoa_maize_soy"
    ),
    "wheat": Path(
        r"C:\Users\HP\Downloads\AgriGuard_Seed_Training_Workspace\wheat"
    ),
}
NORMALIZATION_MEAN = (0.485, 0.456, 0.406)
NORMALIZATION_STD = (0.229, 0.224, 0.225)
MANIPULATION_LABELS = (
    "color_saturation",
    "contrast_brightness",
    "gaussian_smoothing",
    "resize_smoothing",
    "jpeg_recompression",
    "unsharp_halo",
)


def _image_paths(root: Path) -> List[Path]:
    return sorted(
        path for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def discover_dataset_images(
    rice_root: Path,
    cocoa_maize_soy_root: Path,
    wheat_root: Path,
) -> Tuple[List[Tuple[Path, int]], Dict[str, int], List[str]]:
    """Discover supported local images and report missing taxonomy categories."""
    samples: List[Tuple[Path, int]] = []
    counts: Counter[str] = Counter()
    missing_roots = []

    for crop_name, root in (("Rice", rice_root), ("Wheat", wheat_root)):
        if not root.is_dir():
            missing_roots.append(f"{crop_name}: {root}")
            continue
        rice_image_roots = (
            [path for path in root.rglob("Rice_Image") if path.is_dir()]
            if crop_name == "Rice"
            else []
        )
        image_root = rice_image_roots[0] if rice_image_roots else root
        if len(rice_image_roots) > 1:
            raise ValueError(
                f"Multiple Rice_Image source roots found under {root}; specify a single curated Rice dataset root."
            )
        for image_path in _image_paths(image_root):
            samples.append((image_path, TAXONOMY_TO_INDEX[crop_name]))
            counts[crop_name] += 1

    if not cocoa_maize_soy_root.is_dir():
        missing_roots.append(f"Cocoa/Maize/Soybean: {cocoa_maize_soy_root}")
    else:
        aliases = {
            "cocoa": "Cocoa",
            "cocoa_data": "Cocoa",
            "maize": "Maize",
            "maize_data": "Maize",
            "corn": "Maize",
            "soy": "Soybean",
            "soybean": "Soybean",
            "soy_data": "Soybean",
            "soybean_data": "Soybean",
            "soyabean": "Soybean",
            "soyabean_data": "Soybean",
        }
        for image_path in _image_paths(cocoa_maize_soy_root):
            crop_name = next(
                (
                    aliases[part.lower()]
                    for part in image_path.relative_to(cocoa_maize_soy_root).parts[:-1]
                    if part.lower() in aliases
                ),
                None,
            )
            if crop_name:
                samples.append((image_path, TAXONOMY_TO_INDEX[crop_name]))
                counts[crop_name] += 1

    missing_classes = [
        crop_name for crop_name in TAXONOMY if counts[crop_name] < 2
    ]
    return samples, dict(counts), missing_roots + [
        f"{name}: fewer than two source images" for name in missing_classes
    ]


def _manipulate_image(image: Image.Image, rng: random.Random) -> Image.Image:
    mode = rng.choice(MANIPULATION_LABELS)
    if mode == "color_saturation":
        image = ImageEnhance.Color(image).enhance(rng.uniform(1.45, 2.0))
    elif mode == "contrast_brightness":
        image = ImageEnhance.Contrast(image).enhance(rng.uniform(1.35, 1.8))
        image = ImageEnhance.Brightness(image).enhance(rng.uniform(0.7, 1.3))
    elif mode == "gaussian_smoothing":
        image = image.filter(ImageFilter.GaussianBlur(radius=rng.uniform(1.0, 2.4)))
    elif mode == "resize_smoothing":
        width, height = image.size
        reduced = image.resize(
            (max(16, width // 5), max(16, height // 5)),
            Image.Resampling.BILINEAR,
        )
        image = reduced.resize((width, height), Image.Resampling.BILINEAR)
    elif mode == "jpeg_recompression":
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=rng.randint(28, 55))
        buffer.seek(0)
        with Image.open(buffer) as recompressed:
            image = recompressed.convert("RGB").copy()
    else:
        blurred = image.filter(ImageFilter.GaussianBlur(radius=1.0))
        image = Image.blend(
            ImageEnhance.Sharpness(image).enhance(1.8),
            blurred,
            alpha=0.15,
        )
    return image


class SeedImagePairs(Dataset):
    """Split source images first, then create paired real/synthetic examples."""

    def __init__(
        self,
        samples: Sequence[Tuple[Path, int]],
        input_size: int,
        training: bool,
        seed: int = 1729,
    ):
        self.samples = list(samples)
        self.training = training
        self.seed = seed
        self.transform = transforms.Compose([
            transforms.Resize((input_size, input_size)),
            transforms.ToTensor(),
            transforms.Normalize(NORMALIZATION_MEAN, NORMALIZATION_STD),
        ])

    def __len__(self) -> int:
        return len(self.samples) * 2

    def __getitem__(self, index: int):
        sample_index, manipulated = divmod(index, 2)
        path, taxonomy_label = self.samples[sample_index]
        try:
            with Image.open(path) as image:
                image = normalize_seed_image(image.convert("RGB"))
        except (OSError, UnidentifiedImageError, ValueError) as exc:
            raise RuntimeError(f"Could not decode seed image {path}: {exc}") from exc

        if manipulated:
            rng = random.Random() if self.training else random.Random(self.seed + sample_index)
            image = _manipulate_image(image, rng)
        elif self.training:
            if random.random() < 0.5:
                image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if random.random() < 0.4:
                image = image.rotate(random.uniform(-12, 12), resample=Image.Resampling.BILINEAR)
            if random.random() < 0.25:
                image = ImageEnhance.Brightness(image).enhance(random.uniform(0.94, 1.06))

        return (
            self.transform(image),
            torch.tensor(manipulated, dtype=torch.long),
            torch.tensor(taxonomy_label, dtype=torch.long),
        )


def _stratified_source_split(
    samples: Sequence[Tuple[Path, int]],
    validation_fraction: float,
    seed: int,
) -> Tuple[List[Tuple[Path, int]], List[Tuple[Path, int]]]:
    rng = random.Random(seed)
    training, validation = [], []
    for taxonomy_label in range(len(TAXONOMY)):
        class_samples = [sample for sample in samples if sample[1] == taxonomy_label]
        if len(class_samples) < 2:
            raise ValueError(
                f"Taxonomy class {TAXONOMY[taxonomy_label]} requires at least two source images."
            )
        rng.shuffle(class_samples)
        validation_count = max(1, round(len(class_samples) * validation_fraction))
        validation.extend(class_samples[:validation_count])
        training.extend(class_samples[validation_count:])
    return training, validation


def _run_epoch(model, loader, device, optimizer=None, taxonomy_weights=None):
    training = optimizer is not None
    model.train(training)
    auth_correct = taxonomy_correct = total = 0
    auth_loss_total = taxonomy_loss_total = 0.0
    authenticity_criterion = nn.CrossEntropyLoss()
    taxonomy_criterion = nn.CrossEntropyLoss(weight=taxonomy_weights)
    context = torch.enable_grad() if training else torch.inference_mode()
    with context:
        for images, authenticity_labels, taxonomy_labels in loader:
            images = images.to(device)
            authenticity_labels = authenticity_labels.to(device)
            taxonomy_labels = taxonomy_labels.to(device)
            outputs = model(images)
            authenticity_loss = authenticity_criterion(
                outputs["authenticity"], authenticity_labels
            )
            taxonomy_loss = taxonomy_criterion(outputs["taxonomy"], taxonomy_labels)
            loss = authenticity_loss + taxonomy_loss
            if training:
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
            batch_size = int(images.shape[0])
            auth_loss_total += float(authenticity_loss.item()) * batch_size
            taxonomy_loss_total += float(taxonomy_loss.item()) * batch_size
            auth_correct += int(
                (outputs["authenticity"].argmax(dim=1) == authenticity_labels).sum().item()
            )
            taxonomy_correct += int(
                (outputs["taxonomy"].argmax(dim=1) == taxonomy_labels).sum().item()
            )
            total += batch_size
    if total == 0:
        raise RuntimeError("Training or validation loader produced no images.")
    return {
        "authenticity_accuracy": auth_correct / total,
        "taxonomy_accuracy": taxonomy_correct / total,
        "authenticity_loss": auth_loss_total / total,
        "taxonomy_loss": taxonomy_loss_total / total,
    }


def train(args) -> Path:
    samples, counts, missing = discover_dataset_images(
        args.rice_root,
        args.cocoa_maize_soy_root,
        args.wheat_root,
    )
    print("Discovered authentic-source images by crop:")
    for crop_name in TAXONOMY:
        print(f"  {crop_name}: {counts.get(crop_name, 0)}")
    if missing:
        raise ValueError(
            "Training requires source images for all five taxonomy classes and at least two "
            "images per class. Missing data: " + "; ".join(missing)
        )

    train_samples, validation_samples = _stratified_source_split(
        samples,
        args.validation_fraction,
        args.seed,
    )
    train_loader = DataLoader(
        SeedImagePairs(train_samples, args.input_size, True, args.seed),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0,
    )
    validation_loader = DataLoader(
        SeedImagePairs(validation_samples, args.input_size, False, args.seed),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
    )

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_class_counts = Counter(label for _, label in train_samples)
    train_sample_count = len(train_samples)
    taxonomy_weights = torch.tensor(
        [
            train_sample_count / (len(TAXONOMY) * train_class_counts[index])
            for index in range(len(TAXONOMY))
        ],
        dtype=torch.float32,
        device=device,
    )
    model = build_seed_model(len(TAXONOMY), pretrained=args.pretrained).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    best_score = -1.0
    best_state = None
    best_metrics = None

    for epoch in range(args.epochs):
        training_metrics = _run_epoch(
            model, train_loader, device, optimizer, taxonomy_weights
        )
        validation_metrics = _run_epoch(
            model, validation_loader, device, taxonomy_weights=taxonomy_weights
        )
        score = (
            validation_metrics["authenticity_accuracy"]
            + validation_metrics["taxonomy_accuracy"]
        ) / 2
        print(
            f"Epoch {epoch + 1}/{args.epochs} "
            f"train_loss={training_metrics['authenticity_loss'] + training_metrics['taxonomy_loss']:.4f} "
            f"val_authenticity_accuracy={validation_metrics['authenticity_accuracy']:.3f} "
            f"val_taxonomy_accuracy={validation_metrics['taxonomy_accuracy']:.3f}"
        )
        if score > best_score:
            best_score = score
            best_metrics = validation_metrics
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in model.state_dict().items()
            }

    if best_state is None or best_metrics is None:
        raise RuntimeError("Training finished without a valid checkpoint candidate.")
    output_path = args.output.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    torch.save(
        {
            "architecture": "efficientnet_b0_dual_head",
            "model_state_dict": best_state,
            "authenticity_class_to_idx": {
                "authentic": 0,
                "synthetic_filter_manipulated": 1,
            },
            "taxonomy_class_to_idx": TAXONOMY_TO_INDEX,
            "input_size": args.input_size,
            "normalization_mean": NORMALIZATION_MEAN,
            "normalization_std": NORMALIZATION_STD,
            "validation_authenticity_accuracy_percent": round(
                best_metrics["authenticity_accuracy"] * 100, 2
            ),
            "validation_taxonomy_accuracy_percent": round(
                best_metrics["taxonomy_accuracy"] * 100, 2
            ),
            "training_scope": "authentic-source versus synthetic image-filter manipulation",
            "source_image_count": len(samples),
            "training_source_image_count": len(train_samples),
            "validation_source_image_count": len(validation_samples),
            "training_source_image_counts": {
                TAXONOMY[index]: train_class_counts[index]
                for index in range(len(TAXONOMY))
            },
            "synthetic_manipulations": list(MANIPULATION_LABELS),
            "seed": args.seed,
        },
        temporary_path,
    )
    temporary_path.replace(output_path)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rice-root", type=Path, default=AUTHENTIC_DATASET["rice"])
    parser.add_argument(
        "--cocoa-maize-soy-root",
        type=Path,
        default=AUTHENTIC_DATASET["cocoa_maize_soy"],
    )
    parser.add_argument("--wheat-root", type=Path, default=AUTHENTIC_DATASET["wheat"])
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "models" / "seed_authenticity_model.pth",
    )
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--input-size", type=int, default=224)
    parser.add_argument("--learning-rate", type=float, default=0.0001)
    parser.add_argument("--validation-fraction", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=1729)
    parser.add_argument("--pretrained", action="store_true")
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Report available crop classes without starting training.",
    )
    args = parser.parse_args()
    if (
        args.epochs < 1
        or args.batch_size < 1
        or args.input_size < 32
        or not 0.05 <= args.validation_fraction <= 0.5
    ):
        parser.error("Invalid epochs, batch size, input size, or validation fraction.")

    if args.audit_only:
        _, counts, missing = discover_dataset_images(
            args.rice_root,
            args.cocoa_maize_soy_root,
            args.wheat_root,
        )
        for crop_name in TAXONOMY:
            print(f"{crop_name}: {counts.get(crop_name, 0)} source images")
        if missing:
            print("TRAINING BLOCKED: " + "; ".join(missing))
        return

    try:
        output_path = train(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Saved dual-head EfficientNet checkpoint to {output_path}")


if __name__ == "__main__":
    main()
