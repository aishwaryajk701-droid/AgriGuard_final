import os
import shutil

if __name__ == '__main__':
    # 1. Your current messy dataset folder
    source_dir = r"D:\AgriGuard_Integrated_Extract\AgriGuard_V6_SeedCondition_Integrated\datasets\quality"
    
    # 2. The new clean folder it will create for training
    dest_dir = r"D:\AgriGuard_Clean_Dataset"

    # 3. List of your actual seed categories based on your folders
    seed_classes = ['wheat', 'rice', 'chickpea', 'moth_beans', 'other_all']

    print("Starting dataset conversion...")
    os.makedirs(dest_dir, exist_ok=True)

    for cls in seed_classes:
        class_source = os.path.join(source_dir, cls)
        class_dest = os.path.join(dest_dir, cls)
        os.makedirs(class_dest, exist_ok=True)
        
        if not os.path.exists(class_source):
            print(f"Skipping {cls} - folder not found.")
            continue

        count = 0
        # This digs through all YOLO train/test/valid folders and nested directories automatically
        for root, _, files in os.walk(class_source):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                    src_file = os.path.join(root, file)
                    # Renames the file safely to prevent overwriting
                    dest_file = os.path.join(class_dest, f"{cls}_{count}.jpg")
                    shutil.copy2(src_file, dest_file)
                    count += 1
                    
        print(f"Successfully extracted {count} images into clean '{cls}' folder.")

    print(f"\nConversion complete! Your clean dataset is ready at: {dest_dir}")