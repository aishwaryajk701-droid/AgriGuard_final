"""Train MobileNetV2 on a ZIP containing real Genuine/Fake seed labels.

Accepted layouts contain a pair of class directories named Genuine/Real and
Fake/Adulterated (or their documented synonyms) under a shared parent.
"""
from __future__ import annotations

import argparse
import random
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Dict, List, Sequence, Tuple

import torch
from PIL import Image, UnidentifiedImageError
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

CLASS_ALIASES = {
    "fake": {"fake", "adulterated", "counterfeit", "non-genuine", "nongenuine"},
    "genuine": {"genuine", "real", "authentic"},
}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
NORMALIZATION_MEAN = [0.485, 0.456, 0.406]
NORMALIZATION_STD = [0.229, 0.224, 0.225]


class LabeledSeedImages(Dataset):
    def __init__(self, samples: Sequence[Tuple[Path, int]], transform):
        self.samples = list(samples)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int):
        path, label = self.samples[index]
        try:
            with Image.open(path) as image:
                tensor = self.transform(image.convert("RGB"))
        except (OSError, UnidentifiedImageError) as exc:
            raise RuntimeError(f"Could not read labeled training image {path}: {exc}") from exc
        return tensor, label


def _safe_extract(archive_path: Path, destination: Path) -> None:
    destination_resolved = destination.resolve()
    with zipfile.ZipFile(archive_path) as archive:
        for info in archive.infolist():
            normalized_name = info.filename.replace("\\", "/")
            member = PurePosixPath(normalized_name)
            windows_member = PureWindowsPath(info.filename)
            if (
                member.is_absolute()
                or ".." in member.parts
                or windows_member.is_absolute()
                or windows_member.drive
            ):
                raise ValueError(f"Unsafe archive member path: {info.filename}")
            target = (destination / Path(*member.parts)).resolve()
            if destination_resolved not in target.parents and target != destination_resolved:
                raise ValueError(f"Archive member escapes extraction directory: {info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)


def _class_root_candidates(root: Path) -> List[Tuple[Path, Dict[str, Path]]]:
    candidates = []
    for parent in (root, *[path for path in root.rglob("*") if path.is_dir()]):
        children = {child.name.strip().lower(): child for child in parent.iterdir() if child.is_dir()}
        class_dirs: Dict[str, Path] = {}
        for label, aliases in CLASS_ALIASES.items():
            matched = [path for name, path in children.items() if name in aliases]
            if len(matched) == 1:
                class_dirs[label] = matched[0]
        if set(class_dirs) == {"fake", "genuine"}:
            candidates.append((parent, class_dirs))
    return candidates


def _discover_samples(root: Path) -> Tuple[List[Tuple[Path, int]], List[Tuple[Path, int]]]:
    candidates = _class_root_candidates(root)
    if not candidates:
        raise ValueError(
            "The extracted ZIP has no paired, explicitly labeled Genuine/Real and "
            "Fake/Adulterated class directories. Supply a genuinely labeled seed dataset; "
            "unlabeled project uploads and synthetic test fixtures are not training labels."
        )
    candidates.sort(key=lambda item: (0 if item[0].name.lower() in {"train", "training"} else 1, len(item[0].parts)))
    train_root, train_dirs = candidates[0]
    train_samples = []
    for label, class_dir in train_dirs.items():
        class_index = 0 if label == "fake" else 1
        train_samples.extend(
            (path, class_index)
            for path in class_dir.rglob("*")
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        )
    if not train_samples:
        raise ValueError("The labeled class directories contain no supported image files.")

    validation_candidates = [
        (parent, dirs) for parent, dirs in candidates
        if parent != train_root and parent.name.lower() in {"val", "valid", "validation", "test"}
    ]
    if validation_candidates:
        _, validation_dirs = validation_candidates[0]
        validation_samples = []
        for label, class_dir in validation_dirs.items():
            class_index = 0 if label == "fake" else 1
            validation_samples.extend(
                (path, class_index)
                for path in class_dir.rglob("*")
                if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
            )
    else:
        rng = random.Random(1729)
        train_samples, validation_samples = _stratified_split(train_samples, rng)

    for label, index in (("Fake", 0), ("Genuine", 1)):
        if sum(sample_label == index for _, sample_label in train_samples) < 1:
            raise ValueError(f"Training data has no {label} images.")
        if sum(sample_label == index for _, sample_label in validation_samples) < 1:
            raise ValueError(f"Validation data has no {label} images.")
    return train_samples, validation_samples


def _stratified_split(samples: Sequence[Tuple[Path, int]], rng: random.Random):
    train_samples, validation_samples = [], []
    for label in (0, 1):
        class_samples = [sample for sample in samples if sample[1] == label]
        rng.shuffle(class_samples)
        if len(class_samples) < 2:
            raise ValueError("At least two labeled images per class are required for train/validation splitting.")
        validation_count = max(1, round(len(class_samples) * 0.2))
        validation_samples.extend(class_samples[:validation_count])
        train_samples.extend(class_samples[validation_count:])
    return train_samples, validation_samples


def _train(args) -> Path:
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with tempfile.TemporaryDirectory(prefix="agriguard-seed-data-") as temp_dir:
        if args.dataset_zip:
            dataset_root = Path(temp_dir)
            _safe_extract(args.dataset_zip, dataset_root)
        else:
            dataset_root = args.dataset_dir.resolve()
            if not dataset_root.is_dir():
                raise ValueError(f"Dataset directory does not exist: {dataset_root}")
        train_samples, validation_samples = _discover_samples(dataset_root)

        train_transform = transforms.Compose([
            transforms.RandomResizedCrop(args.input_size, scale=(0.75, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(18),
            transforms.ColorJitter(brightness=0.18, contrast=0.18, saturation=0.15, hue=0.03),
            transforms.ToTensor(),
            transforms.Normalize(NORMALIZATION_MEAN, NORMALIZATION_STD),
        ])
        validation_transform = transforms.Compose([
            transforms.Resize((args.input_size, args.input_size)),
            transforms.ToTensor(),
            transforms.Normalize(NORMALIZATION_MEAN, NORMALIZATION_STD),
        ])
        train_loader = DataLoader(
            LabeledSeedImages(train_samples, train_transform),
            batch_size=args.batch_size,
            shuffle=True,
            num_workers=0,
        )
        validation_loader = DataLoader(
            LabeledSeedImages(validation_samples, validation_transform),
            batch_size=args.batch_size,
            shuffle=False,
            num_workers=0,
        )

        model = models.mobilenet_v2(weights=None)
        model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, 2)
        model.to(device)
        optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
        criterion = nn.CrossEntropyLoss()
        best_accuracy = -1.0
        best_state = None

        for epoch in range(args.epochs):
            model.train()
            for images, labels in train_loader:
                images, labels = images.to(device), labels.to(device)
                optimizer.zero_grad(set_to_none=True)
                loss = criterion(model(images), labels)
                loss.backward()
                optimizer.step()

            model.eval()
            correct = total = 0
            with torch.inference_mode():
                for images, labels in validation_loader:
                    outputs = model(images.to(device))
                    correct += int((outputs.argmax(dim=1).cpu() == labels).sum().item())
                    total += int(labels.numel())
            accuracy = 100.0 * correct / total
            print(f"Epoch {epoch + 1}/{args.epochs}: validation accuracy {accuracy:.2f}%")
            if accuracy > best_accuracy:
                best_accuracy = accuracy
                best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

        if best_state is None:
            raise RuntimeError("Training completed without a valid validation result.")
        output_path = args.output.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "architecture": "mobilenet_v2",
                "model_state_dict": best_state,
                "class_to_idx": {"fake": 0, "genuine": 1},
                "input_size": args.input_size,
                "normalization_mean": NORMALIZATION_MEAN,
                "normalization_std": NORMALIZATION_STD,
                "validation_accuracy_percent": round(best_accuracy, 2),
                "train_image_count": len(train_samples),
                "validation_image_count": len(validation_samples),
                "seed": args.seed,
            },
            output_path,
        )
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    dataset_source = parser.add_mutually_exclusive_group(required=True)
    dataset_source.add_argument("--dataset-zip", type=Path, help="ZIP of labeled seed images.")
    dataset_source.add_argument("--dataset-dir", type=Path, help="Directory of labeled seed images.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "models" / "seed_authenticity_mobilenet_v2.pth",
    )
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--input-size", type=int, default=224)
    parser.add_argument("--learning-rate", type=float, default=0.0003)
    parser.add_argument("--seed", type=int, default=1729)
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 1 or args.input_size < 32:
        parser.error("epochs, batch-size, and input-size must be positive (input-size >= 32).")
    try:
        output_path = _train(args)
    except (ValueError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    print(f"Saved trained model checkpoint to {output_path}")


if __name__ == "__main__":
    main()
