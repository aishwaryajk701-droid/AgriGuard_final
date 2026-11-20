import csv
import random
import sys
from pathlib import Path
from datetime import datetime, timezone

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / 'backend'))
from app.services.seed_condition_service import SeedConditionService

DATASET = Path(r"D:\AgriGuard_Seed_Test\test\images")
OUT = Path(r"D:\AgriGuard_Seed_Test\seed_condition_sample_results.csv")
SAMPLE_PER_CLASS = 20
RANDOM_SEED = 20261017

random.seed(RANDOM_SEED)
rows = []

for label in ("healthy", "damage"):
    folder = DATASET / label
    images = sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    )
    if len(images) < SAMPLE_PER_CLASS:
        raise RuntimeError(f"Not enough images in {folder}: {len(images)}")

    for image_path in random.sample(images, SAMPLE_PER_CLASS):
        row = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "image_path": str(image_path),
            "folder_label": label,
            "predicted_class": "",
            "score_percent": "",
            "status": "",
            "error": "",
            "match": "",
        }
        try:
            result = SeedConditionService.predict_image(str(image_path))
            row["status"] = result.get("status", "")
            row["predicted_class"] = result.get("predicted_class", "")
            row["score_percent"] = result.get("predicted_class_score_percent", "")
            row["match"] = (
                str(row["predicted_class"] == label)
                if row["status"] == "available" else ""
            )
            if row["status"] != "available":
                row["error"] = str(result.get("message", "Prediction unavailable"))
        except Exception as exc:
            row["status"] = "error"
            row["error"] = f"{type(exc).__name__}: {exc}"
        rows.append(row)
        print(f"{label}: {image_path.name} -> {row['predicted_class'] or row['status']}")

OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

valid = [r for r in rows if r["status"] == "available" and r["match"] != ""]
correct = sum(r["match"] == "True" for r in valid)
print("\nImages selected:", len(rows))
print("Successful predictions:", len(valid))
print("Prediction errors/unavailable:", len(rows) - len(valid))
print("Correct among successful predictions:", correct, "/", len(valid))
print("Agreement among successful predictions:", f"{100*correct/len(valid):.1f}%" if valid else "N/A")
print("CSV evidence saved:", OUT)
print("Note: this is a small preliminary sample, not a validated accuracy benchmark.")

