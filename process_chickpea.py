import os
import shutil
import torch
from PIL import Image
from transformers import pipeline

def classify_and_store_chickpeas():
    # 1. Path where you extracted your chickpea dataset ZIP file
    # (Update this path if you extracted it somewhere else, e.g., in your Downloads folder)
    source_extracted_dir = r"C:\Users\HP\Downloads\chickpea seeds.v8i.yolov8" 
    
    # If the folder is inside Downloads, change it to something like:
    # source_extracted_dir = r"C:\Users\HP\Downloads\chickpea seeds"

    # 2. Exact target directories requested
    healthy_dest = r"D:\AgriGuard_Final_Training_Data\chickpea_healthy"
    damaged_dest = r"D:\AgriGuard_Final_Training_Data\chickpea_damage"

    os.makedirs(healthy_dest, exist_ok=True)
    os.makedirs(damaged_dest, exist_ok=True)

    print("Loading Zero-Shot Vision Model (CLIP) on GPU/CPU...")
    device_id = 0 if torch.cuda.is_available() else -1
    classifier = pipeline(
        "zero-shot-image-classification", 
        model="openai/clip-vit-large-patch14", 
        device=device_id
    )

    # Define zero-shot text prompts for inspection
    candidate_labels = [
        "a macro photograph of a healthy, whole, undamaged chickpea seed",
        "a macro photograph of a damaged, cracked, broken, stained, or defective chickpea seed"
    ]

    if not os.path.exists(source_extracted_dir):
        print(f"Error: Source directory not found at '{source_extracted_dir}'. Please verify where you extracted your ZIP file.")
        return

    print(f"Scanning images inside {source_extracted_dir}...")
    
    image_extensions = ('.png', '.jpg', '.jpeg', '.webp')
    processed_count = 0
    healthy_count = 0
    damaged_count = 0

    # Walk through all subfolders (train, valid, test) to find images
    for root, _, files in os.walk(source_extracted_dir):
        # Skip label folders if any exist
        if "labels" in root.lower():
            continue
            
        for file in files:
            if not file.lower().endswith(image_extensions):
                continue

            img_path = os.path.join(root, file)
            
            try:
                image = Image.open(img_path).convert("RGB")
                
                # Run Zero-Shot Classification
                results = classifier(image, candidate_labels=candidate_labels)
                top_prediction = results[0]['label']
                
                # Route based on model prediction
                if "healthy" in top_prediction.lower():
                    target_path = os.path.join(healthy_dest, file)
                    shutil.copy2(img_path, target_path)
                    healthy_count += 1
                else:
                    target_path = os.path.join(damaged_dest, file)
                    shutil.copy2(img_path, target_path)
                    damaged_count += 1
                    
                processed_count += 1
                if processed_count % 50 == 0:
                    print(f"Processed {processed_count} images so far...")
                    
            except Exception as e:
                print(f"Skipping file {file} due to error: {e}")

    print("\n--- Processing Complete! ---")
    print(f"Total Images Processed: {processed_count}")
    print(f"Saved to Healthy Folder: {healthy_count} -> {healthy_dest}")
    print(f"Saved to Damaged Folder: {damaged_count} -> {damaged_dest}")

if __name__ == '__main__':
    classify_and_store_chickpeas()