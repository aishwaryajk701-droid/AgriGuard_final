"""Safely extract and audit the requested seed image archives."""
from __future__ import annotations

import argparse
import json
import os
import stat
import zipfile
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Dict, Iterable, Tuple

from PIL import Image, UnidentifiedImageError

DOWNLOADS = Path(r"C:\Users\HP\Downloads")
DEFAULT_WORKSPACE = DOWNLOADS / "AgriGuard_Seed_Training_Workspace"
MAX_ARCHIVE_UNPACKED_BYTES = 2_000_000_000
MAX_ARCHIVE_MEMBERS = 100_000
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ARCHIVES = {
    "rice": "RiceDataset.zip",
    "cocoa_maize_soy": "Image Dataset of Local Cocoa, Maize and Soybean Se.zip",
    "wheat": "Wheat varieties dataset-20240912T042219Z-001.zip",
}


def _safe_member_path(destination: Path, member_name: str) -> Path:
    normalized = member_name.replace("\\", "/")
    posix = PurePosixPath(normalized)
    windows = PureWindowsPath(member_name)
    if (
        not normalized
        or posix.is_absolute()
        or windows.is_absolute()
        or windows.drive
        or ".." in posix.parts
    ):
        raise ValueError(f"Unsafe archive member path: {member_name!r}")
    target = (destination / Path(*posix.parts)).resolve()
    destination = destination.resolve()
    if destination not in target.parents and target != destination:
        raise ValueError(f"Archive member escapes extraction directory: {member_name!r}")
    return target


def _extract_archive(archive_path: Path, destination: Path) -> int:
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ARCHIVE_MEMBERS:
            raise ValueError(f"{archive_path.name} exceeds the archive member safety limit.")
        unpacked_size = sum(info.file_size for info in infos)
        if unpacked_size > MAX_ARCHIVE_UNPACKED_BYTES:
            raise ValueError(f"{archive_path.name} exceeds the unpacked-size safety limit.")
        if archive.testzip() is not None:
            raise ValueError(f"{archive_path.name} failed ZIP CRC verification.")

        for info in infos:
            target = _safe_member_path(destination, info.filename)
            unix_mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(unix_mode):
                raise ValueError(f"Symbolic links are not allowed in dataset archives: {info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + ".extracting")
            try:
                with archive.open(info) as source, temporary.open("wb") as output:
                    while True:
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)
                os.replace(temporary, target)
            finally:
                if temporary.exists():
                    temporary.unlink()
    return unpacked_size


def _classify_image(relative_path: Path, dataset: str) -> Tuple[str, str]:
    parts = [part.lower() for part in relative_path.parts[:-1]]
    if dataset == "rice":
        variety = relative_path.parent.name or "unmapped"
        return "Rice", variety
    if dataset == "wheat":
        variety = relative_path.parts[1] if len(relative_path.parts) > 2 else relative_path.parent.name
        return "Wheat", variety or "unmapped"

    for index, part in enumerate(parts):
        if part in {"cocoa_data", "cocoa"}:
            variety = relative_path.parts[index + 1] if index + 1 < len(relative_path.parts) else "unmapped"
            return "Cocoa", variety
        if part in {"maize_data", "maize", "corn_data"}:
            variety = relative_path.parts[index + 1] if index + 1 < len(relative_path.parts) else "unmapped"
            return "Maize", variety
        if part in {"soyabean_data", "soybean_data", "soybean", "soy_data"}:
            variety = relative_path.parts[index + 1] if index + 1 < len(relative_path.parts) else "unmapped"
            return "Soybean", variety
    return "UNMAPPED", "UNMAPPED"


def audit_workspace(workspace: Path, verify_images: bool) -> Dict[str, object]:
    crop_counts: Counter[str] = Counter()
    variety_counts: Dict[str, Counter[str]] = defaultdict(Counter)
    extension_counts: Counter[str] = Counter()
    invalid_images = []

    for dataset in ARCHIVES:
        dataset_root = workspace / dataset
        if not dataset_root.is_dir():
            continue
        for image_path in dataset_root.rglob("*"):
            if not image_path.is_file() or image_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            relative_path = image_path.relative_to(dataset_root)
            crop, variety = _classify_image(relative_path, dataset)
            crop_counts[crop] += 1
            variety_counts[crop][variety] += 1
            extension_counts[image_path.suffix.lower()] += 1
            if verify_images:
                try:
                    with Image.open(image_path) as image:
                        image.verify()
                except (OSError, UnidentifiedImageError, ValueError) as exc:
                    invalid_images.append(
                        {"path": str(image_path), "error": str(exc)}
                    )
    all_crops = ("Rice", "Maize", "Soybean", "Cocoa", "Wheat")
    missing_crops = [crop for crop in all_crops if crop_counts[crop] == 0]
    unmapped_count = crop_counts["UNMAPPED"]
    report: Dict[str, object] = {
        "workspace": str(workspace.resolve()),
        "crop_image_counts": dict(crop_counts),
        "variety_image_counts": {
            crop: dict(counts)
            for crop, counts in variety_counts.items()
        },
        "extension_counts": dict(extension_counts),
        "total_supported_images": sum(crop_counts.values()),
        "invalid_images": invalid_images,
        "missing_crops": missing_crops,
        "unmapped_image_count": unmapped_count,
        "verified_image_contents": verify_images,
        "all_five_crop_classes_verified": (
            not missing_crops and not invalid_images and unmapped_count == 0
        ),
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--downloads", type=Path, default=DOWNLOADS)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument(
        "--skip-image-decode-verification",
        action="store_true",
        help="Verify archive CRCs and image paths, but do not decode each image.",
    )
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Audit an already-extracted workspace without reopening the ZIP archives.",
    )
    args = parser.parse_args()

    args.workspace.mkdir(parents=True, exist_ok=True)
    if not args.audit_only:
        for dataset, archive_name in ARCHIVES.items():
            archive_path = args.downloads / archive_name
            if not archive_path.is_file():
                raise FileNotFoundError(f"Required dataset archive not found: {archive_path}")
            destination = args.workspace / dataset
            print(f"Extracting {archive_path} to {destination}")
            unpacked_size = _extract_archive(archive_path, destination)
            print(f"Extracted archive content size: {unpacked_size:,} bytes")

    report = audit_workspace(
        args.workspace,
        verify_images=not args.skip_image_decode_verification,
    )
    report_path = args.workspace / "dataset_audit.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "images"}, indent=2))
    print(f"Audit report saved to {report_path}")
    if not report["all_five_crop_classes_verified"]:
        raise SystemExit("Dataset audit failed: missing, invalid, or unmapped images were found.")


if __name__ == "__main__":
    main()
