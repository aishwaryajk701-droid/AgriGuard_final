from ultralytics import YOLO

def train_model():
    model = YOLO("yolov8n.pt")
    
    print("Starting YOLO Object Detection Training (Fast Fraction Mode)...")
    
    model.train(
        data="data.yaml",
        epochs=5,
        imgsz=416,
        batch=16,
        device="cpu",
        workers=0,          # Keep at 0 to avoid Windows multiprocessing errors
        fraction=0.1        # Uses only 10% (~10,600 images) so it finishes in minutes!
    )

if __name__ == "__main__":
    train_model()