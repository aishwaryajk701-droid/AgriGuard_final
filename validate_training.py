from ultralytics import YOLO
import numpy as np

def validate_agri_model():
    print("Loading trained AgriGuard model weights...")
    model = YOLO("runs/detect/train/weights/best.pt")

    print("Running validation against dataset...")
    metrics = model.val(
        device="cpu",
        workers=0
    )

    print("\n--- Validation Results ---")
    print(f"Validation mAP50: {metrics.box.map50:.4f}")
    
    # Handle precision and recall arrays safely
    precision = np.mean(metrics.box.p) if hasattr(metrics.box.p, "__len__") else metrics.box.p
    recall = np.mean(metrics.box.r) if hasattr(metrics.box.r, "__len__") else metrics.box.r
    
    print(f"Validation Precision: {precision:.4f}")
    print(f"Validation Recall: {recall:.4f}")

if __name__ == "__main__":
    validate_agri_model()