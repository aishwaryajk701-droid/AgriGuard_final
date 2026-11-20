import torch
from torchvision import transforms
from PIL import Image
import torch.nn as nn
from torchvision.models import mobilenet_v3_small

# Your exact 11 classes matching training
CLASS_NAMES = [
    'chickpea_damage', 'chickpea_healthy', 
    'invalid_dataset',  
    'moth_beans_damaged', 'moth_beans_healthy', 
    'other_all_damaged', 'other_all_healthy', 
    'rice_damaged', 'rice_healthy', 
    'wheat_damaged', 'wheat_healthy'
]

def test_image(image_path):
    # Load model
    model = mobilenet_v3_small(weights=None)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(CLASS_NAMES))
    model.load_state_dict(torch.load('seed_condition_model.pth', map_location=torch.device('cpu')))
    model.eval()

    # Preprocessing
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    
    try:
        image = Image.open(image_path).convert("RGB")
    except Exception as e:
        print(f"Error loading image: {e}")
        return

    tensor_image = transform(image).unsqueeze(0)
    
    # Predict
    with torch.no_grad():
        outputs = model(tensor_image)
        probabilities = torch.nn.functional.softmax(outputs[0], dim=0)
        confidence, predicted_idx = torch.max(probabilities, 0)
        
    predicted_class = CLASS_NAMES[predicted_idx.item()]
    confidence_score = round(confidence.item() * 100, 2)
    
    print(f"\n--- Testing: {image_path} ---")
    print(f"Raw Model Prediction: {predicted_class} ({confidence_score}%)")

    # --- STRICT GATEKEEPER LOGIC ---
    # Rule 1: If confidence is below 55%, the model is guessing -> REJECT IT
    # Rule 2: If it explicitly hits the 'invalid_dataset' class -> REJECT IT
    if confidence_score < 55.0 or predicted_class == 'invalid_dataset':
        print("❌ REJECTED BY GATEKEEPER:")
        print("   Reason: Image is either invalid, a logo, a non-seed object, or the photo background is too unclear/noisy.")
        print("   Action: Please upload a clear, close-up photo of a crop seed.")
    else:
        # Separate crop name and condition
        parts = predicted_class.rsplit('_', 1)
        crop_type = parts[0].replace('_', ' ').title()
        condition = parts[1].title()
        
        print("✅ ACCEPTED AS VALID SEED:")
        print(f"   -> Crop Type: {crop_type}")
        print(f"   -> Condition: {condition}")
        print(f"   -> Confidence: {confidence_score}%")

# Test your images here:
test_image("test_1.jpeg")  # Your chickpea notebook photo
test_image("test_2.png")   # Your AgriGuard logo