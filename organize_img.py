import os
import shutil
import random

def organize_nested_folder(base_folder, train_ratio=0.8):
    valid_extensions = ('.png', '.jpg', '.jpeg')
    
    # Loop through subfolders inside real_fake_images (e.g., real, fake)
    for subfolder_name in os.listdir(base_folder):
        subfolder_path = os.path.join(base_folder, subfolder_name)
        
        if not os.path.isdir(subfolder_path):
            continue
            
        train_img_dir = os.path.join(subfolder_path, "train", "images")
        valid_img_dir = os.path.join(subfolder_path, "valid", "images")
        
        if os.path.exists(train_img_dir):
            print(f"Already organized: {subfolder_name}")
            continue
            
        # Get loose images in this subfolder
        images = [f for f in os.listdir(subfolder_path) if f.lower().endswith(valid_extensions)]
        
        if not images:
            print(f"No loose images found in {subfolder_name}")
            continue
            
        random.shuffle(images)
        split_index = int(len(images) * train_ratio)
        
        train_files = images[:split_index]
        valid_files = images[split_index:]

        os.makedirs(train_img_dir, exist_ok=True)
        os.makedirs(valid_img_dir, exist_ok=True)

        for img in train_files:
            shutil.move(os.path.join(subfolder_path, img), os.path.join(train_img_dir, img))

        for img in valid_files:
            shutil.move(os.path.join(subfolder_path, img), os.path.join(valid_img_dir, img))

        print(f"Successfully organized {subfolder_name}: {len(train_files)} train, {len(valid_files)} validation.")

if __name__ == "__main__":
    real_fake_path = r"D:\AgriGuard_Integrated_Extract\AgriGuard_V6_SeedCondition_Integrated\datasets\quality\real_fake_images"
    organize_nested_folder(real_fake_path)
    print("Done organizing real_fake_images!")