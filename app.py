from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from ultralytics import YOLO
from PIL import Image
import io

# 1. Initialize FastAPI app first
app = FastAPI()

# 2. Load your trained model once on startup
model = YOLO('agriguard_best.pt')

# 3. Define your seed analysis route
@app.post("/seeds/analyze")
async def analyze_seed(
    seed_crop_type: str = Form(...),
    file: UploadFile = File(...)
):
    try:
        image_bytes = await file.read()
        image = Image.open(io.BytesIO(image_bytes))
        
        # Run YOLO inference
        results = model(image)
        
        detections = []
        for r in results:
            for box in r.boxes:
                cls_id = int(box.cls[0])
                cls_name = model.names[cls_id]
                conf = float(box.conf[0])
                xyxy = box.xyxy[0].tolist()
                
                detections.append({
                    "crop_type": seed_crop_type,
                    "class": cls_name,
                    "confidence": round(conf, 2),
                    "bounding_box": xyxy
                })
                
        return {
            "success": True,
            "total_detected": len(detections),
            "detections": detections
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)