from ultralytics import YOLO

def train_full_model():
    # Load YOLOv8 Nano model
    model = YOLO("yolov8n.pt")
    
    print("Starting Full AgriGuard YOLO Training...")
    
    # Train on the complete dataset for proper convergence
    model.train(
        data="data.yaml",
        epochs=15,          # Full epochs for actual learning
        imgsz=416,          # Balanced image size for CPU efficiency
        batch=16,           # Safe batch size
        device="cpu",       # Local CPU execution
        workers=0           # Prevent Windows multiprocessing freezing
        # fraction argument removed so it uses 100% of your dataset
    )
    
    print("Full training complete! New 'best.pt' weights are ready.")

if __name__ == "__main__":
    train_full_model()