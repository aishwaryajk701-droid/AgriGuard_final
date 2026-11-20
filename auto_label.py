import os
import shutil
from PIL import Image
from transformers import pipeline

if __name__ == '__main__':
    print("Loading Zero-Shot AI on GPU...")
    # device=0 ensures it uses your NVIDIA GPU to prevent freezing
    detector = pipeline(
        model="openai/clip-vit-large-patch14", 
        task="zero-shot-image-classification", 
        device=0
    )

    source_dir = r"D:\AgriGuard_Clean_Dataset"
    final_dataset_dir = r"D:\AgriGuard_Final_Training_Data"

    # The exact descriptions the AI will use to sort the images
    candidate_labels = [
        "a photograph of a perfectly healthy, intact seed", 
        "a photograph of a damaged, broken, diseased, or discolored seed"
    ]

    for crop_name in os.listdir(source_dir):
        crop_path = os.path.join(source_dir, crop_name)
        if not os.path.isdir(crop_path): 
            continue
        
        print(f"Scanning {crop_name} images...")
        for file in os.listdir(crop_path):
            if not file.lower().endswith(('.png', '.jpg', '.jpeg')): 
                continue
            
            img_path = os.path.join(crop_path, file)
            try:
                image = Image.open(img_path).convert("RGB")
                
                # Get AI prediction
                prediction = detector(image, candidate_labels=candidate_labels)[0]['label']
                condition = "healthy" if "healthy" in prediction else "damaged"
                
                # Build destination folder (e.g., D:\...\wheat_healthy)
                final_folder = os.path.join(final_dataset_dir, f"{crop_name}_{condition}")
                os.makedirs(final_folder, exist_ok=True)
                
                # Copy image to the new sorted folder
                shutil.copy2(img_path, os.path.join(final_folder, file))
                
            except Exception as e:
                print(f"Error processing {file}: {e}")

    print(f"\nSorting complete. Your fully labeled dataset is ready at: {final_dataset_dir}")