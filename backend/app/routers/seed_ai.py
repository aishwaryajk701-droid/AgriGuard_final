import os
import io
import json
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from ultralytics import YOLO
from PIL import Image
import torch
import torchvision.transforms as transforms
from torchvision.models import efficientnet_b0
import torch.nn as nn

from app.database import Base, engine, get_db

router = APIRouter()

class SeedAnalysisRecord(Base):
    __tablename__ = "seed_analyses_history"
    
    id = Column(Integer, primary_key=True, index=True)
    crop_type = Column(String(100), nullable=False)
    total_detected = Column(Integer, default=0)
    purity_percentage = Column(Float, default=0.0)
    verdict = Column(String(50), nullable=False)
    image_url = Column(String(255), nullable=True)
    annotated_image_url = Column(String(255), nullable=True)
    detections = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
Base.metadata.create_all(bind=engine)

# --- PATH SETUP ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/ folder
ML_DIR = BASE_DIR / "app" / "models" / "ml"

# 1. Load Custom YOLO Model
YOLO_PATH = ML_DIR / "best_seed_model.pt"
if not YOLO_PATH.exists():
    YOLO_PATH = ML_DIR / "yolov8s.pt"

try:
    yolo_model = YOLO(str(YOLO_PATH))
    print("✅ Custom AgriGuard YOLO Model Loaded Successfully!")
except Exception as e:
    print(f"❌ YOLO Load Error: {e}")
    yolo_model = None

# --- LOAD GATEWAY CLASSIFICATION MODEL (Stage 1) ---
#GATEWAY_PATH = ML_DIR / "best.pt"
#try:
#   gateway_model = YOLO(str(GATEWAY_PATH))
#    print("✅ Gateway Classification Model Loaded Successfully!")
#except Exception as e:
#   print(f"⚠️ Gateway Model Load Warning: {e}")
#   gateway_model = None

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# 2. Load EfficientNet Classifier (Safe mode)
EFFNET_WEIGHTS_PATH = ML_DIR / "efficientnet_seed_model.pth"
effnet_model = efficientnet_b0(weights=None)
effnet_model.classifier[1] = nn.Linear(effnet_model.classifier[1].in_features, 3)

if EFFNET_WEIGHTS_PATH.exists():
    try:
        state_dict = torch.load(str(EFFNET_WEIGHTS_PATH), map_location=DEVICE)
        if isinstance(state_dict, dict) and 'model_state_dict' in state_dict:
            state_dict = state_dict['model_state_dict']
        effnet_model.load_state_dict(state_dict, strict=False)
        print("✅ EfficientNet Loaded Successfully!")
    except Exception as e:
        print(f"⚠️ EfficientNet weights warning: {e}")

effnet_model.eval()
effnet_model.to(DEVICE)

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])

CLASSES = ['invalid', 'damaged', 'healthy']

def validate_seed_batch_smart(detections, img_width, img_height, img_area):
    # Agar YOLO ne seeds dhoond liye hain, toh aage EfficientNet ko check karne do!
    if len(detections) > 0:
        return True, "VALID"

    return False, "INVALID IMAGE - NO SEEDS DETECTED"

@router.post("/analyze")
async def analyze_seed(
    seed_crop_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        image_bytes = await file.read()
        
        upload_dir = BASE_DIR / "uploads" / "seeds"
        upload_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{int(datetime.utcnow().timestamp())}_{file.filename}"
        file_path = upload_dir / filename
        with open(file_path, "wb") as f:
            f.write(image_bytes)
        
        image_url = f"/uploads/seeds/{filename}"

        original_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        width, height = original_image.size
        img_area = width * height



        detections = []
        has_invalid_object = False
        invalid_classes = ['person', 'book', 'donut', 'cell phone', 'bottle', 'cup', 'chair', 'laptop', 'car', 'id card']
        annotated_image_url = image_url

        if yolo_model:
            # Naya code:
            results = yolo_model(original_image, conf=0.65, iou=0.45, imgsz=640)

            valid_detections = []
        for box in results[0].boxes:
            box_coords = box.xyxy[0].tolist() # [xmin, ymin, xmax, ymax]
            width = box_coords[2] - box_coords[0]
            height = box_coords[3] - box_coords[1]
            
            # Image ka total size (apne image ki width x height yahan likhein, jaise 640 x 480)
            img_area = 640 * 480
            box_area = width * height
            
            # Agar box poori image ke 25% se bada hai, toh ignore kar do
            if box_area < (0.25 * img_area):
                valid_detections.append(box)

        # Agar koi valid seed box nahi mila toh error return karo
        if len(valid_detections) == 0:
            return {
                "success": False,
                "verdict": "ERROR: INVALID IMAGE - Please upload a clear photo of seeds."
            }

            annotated_img = results[0].plot()
            annotated_filename = f"annotated_{filename}"
            annotated_path = upload_dir / annotated_filename
            Image.fromarray(annotated_img[..., ::-1]).save(annotated_path)
            annotated_image_url = f"/uploads/seeds/{annotated_filename}"
            
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    cls_name = yolo_model.names[cls_id].lower()
                    
                    if cls_name in invalid_classes:
                        has_invalid_object = True
                        break
                    
                    conf = float(box.conf[0])
                    xyxy = box.xyxy[0].tolist()
                    xmin, ymin, xmax, ymax = map(int, xyxy)
                    
                    xmin, max_x = max(0, xmin), min(width, xmax)
                    ymin, max_y = max(0, ymin), min(height, ymax)
                    
                    if max_x <= xmin or max_y <= ymin:
                        continue

                    box_area = (max_x - xmin) * (max_y - ymin)
                    if box_area > (0.9 * img_area):
                        continue

                    seed_crop = original_image.crop((xmin, ymin, max_x, max_y))
                    
                    input_tensor = transform(seed_crop).unsqueeze(0).to(DEVICE)
                    with torch.no_grad():
                        outputs = effnet_model(input_tensor)
                        probabilities = torch.nn.functional.softmax(outputs, dim=1)
                        conf_score, pred_idx = torch.max(probabilities, dim=1)
                        
                        pred_class = CLASSES[pred_idx.item()]
                        confidence_val = float(conf_score.item())
                        print(f"Index: {pred_idx.item()}, Class: {pred_class}, Prob: {confidence_val}")
                    
                    # 3 classes ke hisaab se condition set karein
                    if pred_class == 'healthy':
                        seed_condition = "Healthy / High Quality"
                    elif pred_class == 'damaged':
                        seed_condition = "Damaged Seed"
                    else:
                        seed_condition = "Invalid / Foreign Object"
                    
                    detections.append({
                        "crop_type": seed_crop_type,
                        "class": pred_class,
                        "confidence": round(conf, 2),
                        "bounding_box": [xmin, ymin, max_x, max_y],
                        "seed_condition": seed_condition,
                        "classification_confidence": round(confidence_val, 2)
                    })

        if not detections and not has_invalid_object:
            input_tensor = transform(original_image).unsqueeze(0).to(DEVICE)
            with torch.no_grad():
                outputs = effnet_model(input_tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1) if outputs.shape[1] > 1 else torch.sigmoid(outputs)
                pred_prob, pred_idx = torch.max(probabilities, dim=1) if outputs.shape[1] > 1 else (probabilities[0][0], (probabilities[0][0] > 0.5).long())
            
            is_real = float(pred_prob) > 0.5 if outputs.shape[1] == 1 else int(pred_idx) == 1
            seed_status = "Real / High Quality" if is_real else "Fake / Defective"
            
            detections.append({
                "crop_type": seed_crop_type,
                "class": "seed_kernel",
                "confidence": 0.95,
                "bounding_box": [0, 0, width, height],
                "seed_condition": seed_status,
                "classification_confidence": round(float(pred_prob), 2)
            })

        if has_invalid_object or not detections:
            return {
                "success": True,
                "total_detected": 0,
                "total_kernels": 0,
                "visually_conforming": 0,
                "conforming_count": 0,
                "defect_flags": 1,
                "defective_count": 0,
                "optical_conformity": 0.0,
                "purity_percentage": 0.0,
                "verdict": "INVALID IMAGE - NOT A SEED",
                "detections": []
            }

        # 🛠️ Smart Validation Check (Indentation properly inside the function now)
        is_valid, reason = validate_seed_batch_smart(detections, width, height, img_area)

        if not is_valid:
            return {
                "success": True,
                "total_detected": 0,
                "total_kernels": 0,
                "visually_conforming": 0,
                "conforming_count": 0,
                "defect_flags": 0,
                "defective_count": 0,
                "optical_conformity": 0.0,
                "purity_percentage": 0.0,
                "verdict": reason,
                "annotated_image_url": annotated_image_url,
                "detections": []
            }

        total_count = len(detections)
        real_count = sum(1 for d in detections if "Real" in d["seed_condition"] or "Healthy" in d["seed_condition"])
        defect_count = total_count - real_count
        
        # 🛑 Corrected Logic: Agar detections hain, toh image valid hai! Bas quality check hogi.
        if total_count == 0:
            purity_score = 0.0
            verdict_text = "INVALID IMAGE - NO SEEDS DETECTED"
        else:
            purity_score = round((real_count / total_count) * 100, 1)
            if real_count > 0:
                verdict_text = "AUTHENTICITY VERIFIED" if purity_score >= 50 else "REVIEW REQUIRED - HIGH DEFECTS"
            else:
                verdict_text = "DEFECTIVE / DAMAGED SEED DETECTED" # Image invalid nahi hai, seed damaged hai!

        db_record = SeedAnalysisRecord(
            crop_type=seed_crop_type,
            total_detected=total_count,
            purity_percentage=purity_score,
            verdict=verdict_text,
            image_url=image_url,
            annotated_image_url=annotated_image_url,
            detections=json.dumps(detections)
        )
        db.add(db_record)
        db.commit()
        db.refresh(db_record)

        return {
            "success": True,
            "total_detected": total_count,
            "total_kernels": total_count,
            "visually_conforming": real_count,
            "conforming_count": real_count,
            "defect_flags": defect_count,
            "defective_count": defect_count,
            "optical_conformity": purity_score,
            "purity_percentage": purity_score,
            "verdict": verdict_text,
            "annotated_image_url": annotated_image_url,
            "detections": detections
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history")
async def get_seed_history(db: Session = Depends(get_db)):
    try:
        records = db.query(SeedAnalysisRecord).order_by(SeedAnalysisRecord.created_at.desc()).all()
        history_list = []
        for r in records:
            try:
                parsed_detections = json.loads(r.detections) if r.detections else []
            except Exception:
                parsed_detections = []

            history_list.append({
                "id": r.id,
                "crop_type": r.crop_type,
                "total_detected": r.total_detected,
                "purity_percentage": r.purity_percentage,
                "verdict": r.verdict,
                "image_url": r.image_url,
                "detections": parsed_detections,
                "created_at": r.created_at.isoformat() if r.created_at else None
            })
        return {"success": True, "history": history_list}
    except Exception as e:
        return {"success": True, "history": []}