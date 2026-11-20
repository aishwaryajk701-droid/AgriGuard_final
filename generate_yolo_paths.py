import os

def create_dataset_txts():
    base_dir = r"D:\AgriGuard_Integrated_Extract\AgriGuard_V6_SeedCondition_Integrated\datasets\quality"
    valid_extensions = ('.jpg', '.jpeg', '.png')
    
    train_images = []
    val_images = []
    
    print("Collecting all image paths for YOLO...")
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.lower().endswith(valid_extensions):
                full_path = os.path.join(root, file)
                # Check if it belongs to a train or valid split based on folder path
                path_lower = full_path.lower()
                if 'train' in path_lower:
                    train_images.append(full_path)
                elif 'valid' in path_lower or 'val' in path_lower:
                    val_images.append(full_path)

    # Save to train.txt and val.txt
    train_txt = os.path.join(base_dir, 'train.txt')
    val_txt = os.path.join(base_dir, 'val.txt')
    
    with open(train_txt, 'w') as f:
        f.write('\n'.join(train_images))
        
    with open(val_txt, 'w') as f:
        f.write('\n'.join(val_images))
        
    print(f"✅ Found {len(train_images)} training images -> saved to train.txt")
    print(f"✅ Found {len(val_images)} validation images -> saved to val.txt")

if __name__ == "__main__":
    create_dataset_txts()