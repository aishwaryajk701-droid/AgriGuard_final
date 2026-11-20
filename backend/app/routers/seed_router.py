import io
import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms
from fastapi import APIRouter, File, UploadFile, HTTPException
from ultralytics import YOLO

router = APIRouter(prefix="/api/seed", tags=["Seed AI Pipeline"])

# --- Model Paths ---
YOLO_PATH = "app/models/ml/yolov8s.pt"
EFFNET_PATH = "app/models/ml/efficientnet_seed_model.pth"
MOBILENET_PATH = "app/models/ml/seed_condition_mobilenetv3_small.pt"

# Global Model Variables
yolo_model = None
effnet_model = None
mobilenet_model = None

# Preprocessing for PyTorch models (EfficientNet / MobileNet)
transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

@router.on_event("startup")
async def load_all_models():
    global yolo_model, effnet_model, mobilenet_model
    
    # 1. Load YOLO
    try:
        yolo_model = YOLO(YOLO_PATH)
        print("✅ YOLO Model Loaded Successfully")
    except Exception as e:
        print(f"❌ YOLO Load Error: {e}")

    # 2. Load EfficientNet (Real vs Fake / Healthy vs Damage)
    try:
        model = models.efficientnet_b0(pretrained=False)
        # Agar tumne classes customize kiye hain toh yahan number of classes match honi chahiye (e.g., 2 ya 3)
        # model.classifier[1] = nn.Linear(model.classifier[1].in_features, NUM_CLASSES)
        model.load_state_dict(torch.load(EFFNET_PATH, map_location=torch.device('cpu')))
        model.eval()
        effnet_model = model
        print("✅ EfficientNet Model Loaded Successfully")
    except Exception as e:
        print(f"❌ EfficientNet Load Error: {e}")

    # 3. Load MobileNet (Seed Condition)
    try:
        mb_net = torch.load(MOBILENET_PATH, map_location=torch.device('cpu'))
        if hasattr(mb_net, 'eval'):
            mb_net.eval()
            mobilenet_model = mb_net
        print("✅ MobileNet Model Loaded Successfully")
    except Exception as e:
        print(f"❌ MobileNet Load Error: {e}")


# --- 1. YOLO Endpoint: Detect Seeds & Bounding Boxes ---
@router.post("/detect-boxes")
async def detect_seed_boxes(file: UploadFile = File(...)):
    if not yolo_model:
        raise HTTPException(status_code=500, detail="YOLO model not loaded.")
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        results = yolo_model(image)
        
        boxes_data = []
        for result in results:
            for box in result.boxes:
                boxes_data.append({
                    "class_id": int(box.cls[0]),
                    "confidence": float(box.conf[0]),
                    "bbox": box.xyxy[0].tolist() # [x1, y1, x2, y2]
                })
        return {"status": "success", "detections": boxes_data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 2. EfficientNet Endpoint: Real vs Fake / Healthy vs Damage ---
@router.post("/classify-authenticity")
async def classify_authenticity(file: UploadFile = File(...)):
    if not effnet_model:
        raise HTTPException(status_code=500, detail="EfficientNet model not loaded.")
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        tensor = transform(image).unsqueeze(0)
        
        with torch.no_grad():
            outputs = effnet_model(tensor)
            probs = torch.nn.functional.softmax(outputs, dim=1)
            conf, pred = torch.max(probs, dim=1)
            
        return {
            "status": "success",
            "prediction_class": int(pred.item()),
            "confidence": float(conf.item()),
            "note": "Classified via EfficientNet (Real/Fake or Healthy/Damage)"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- 3. MobileNet Endpoint: Condition & Quality Check ---
@router.post("/check-condition")
async def check_condition(file: UploadFile = File(...)):
    if not mobilenet_model:
        raise HTTPException(status_code=500, detail="MobileNet model not loaded.")
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        tensor = transform(image).unsqueeze(0)
        
        with torch.no_grad():
            outputs = mobilenet_model(tensor)
            probs = torch.nn.functional.softmax(outputs, dim=1)
            conf, pred = torch.max(probs, dim=1)
            
        return {
            "status": "success",
            "condition_class": int(pred.item()),
            "confidence": float(conf.item())
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))