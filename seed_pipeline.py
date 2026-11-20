import torch
import torch.nn as nn
from torchvision import transforms
from torchvision.models import efficientnet_v2_s
from PIL import Image

CLASS_NAMES = [
    'chickpea_damage', 'chickpea_healthy', 
    'invalid_dataset',  
    'moth_beans_damaged', 'moth_beans_healthy', 
    'other_all_damaged', 'other_all_healthy', 
    'rice_damaged', 'rice_healthy', 
    'wheat_damaged', 'wheat_healthy'
]

def load_classifier():
    model = efficientnet_v2_s(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(CLASS_NAMES))
    model.load_state_dict(torch.load('efficientnet_seed_model.pth', map_location=torch.device('cpu')))
    model.eval()
    return model

classifier_model = load_classifier()

transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
])

def run_agrigaurd_pipeline(image_path):
    try:
        image = Image.open(image_path).convert("RGB")
    except Exception as e:
        return {"status": "error", "message": str(e)}

    tensor_image = transform(image).unsqueeze(0)
    
    with torch.no_grad():
        outputs = classifier_model(tensor_image)
        probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
        confidence, predicted_idx = torch.max(probabilities, 0)
        
    predicted_class = CLASS_NAMES[predicted_idx.item()]
    confidence_score = round(confidence.item() * 100, 2)

    # GATEKEEPER: Catches fakes, AI generation, logos, and blurry backgrounds
    if predicted_class == 'invalid_dataset' or confidence_score < 60.0:
        return {
            "status": "rejected",
            "reason": "invalid_or_fake",
            "confidence": confidence_score,
            "message": f"❌ REJECTED: Image is identified as non-seed, AI-generated, or too noisy (Confidence: {confidence_score}%)."
        }

    parts = predicted_class.rsplit('_', 1)
    crop_type = parts[0].replace('_', ' ').title()
    condition = parts[1].title()

    return {
        "status": "accepted",
        "crop": crop_type,
        "condition": condition,
        "confidence": confidence_score,
        "message": f"✅ ACCEPTED: Real Seed Confirmed — Crop: {crop_type} | Condition: {condition} ({confidence_score}%)"
    }