import os
import hashlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

def get_file_hash(filepath):
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            # Read in chunks for memory efficiency
            while chunk := f.read(8192):
                hasher.update(chunk)
        return filepath, hasher.hexdigest()
    except Exception:
        return filepath, None

def fast_clean_duplicates(base_dir, max_workers=8):
    valid_extensions = ('.jpg', '.jpeg', '.png')
    
    print(f"Scanning 119k+ files in: {base_dir}...")
    
    # Step 1: Group files by size first (instant filter)
    size_dict = defaultdict(list)
    for root, _, files in os.walk(base_dir):
        for file in files:
            if file.lower().endswith(valid_extensions):
                path = os.path.join(root, file)
                try:
                    size = os.path.getsize(path)
                    size_dict[size].append(path)
                except Exception:
                    continue

    # Filter out sizes that only have 1 file (no duplicates possible)
    potential_dupes = [paths for size, paths in size_dict.items() if len(paths) > 1]
    total_to_check = sum(len(p) for p in potential_dupes)
    print(f"Found {total_to_check} files with matching sizes to verify.")

    # Step 2: Hash files in parallel using multiple threads
    duplicates_to_delete = []
    
    for paths in potential_dupes:
        hash_dict = {}
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(get_file_hash, p) for p in paths]
            for future in as_completed(futures):
                path, file_hash = future.result()
                if not file_hash:
                    continue
                if file_hash in hash_dict:
                    # Duplicate found! Mark for deletion
                    duplicates_to_delete.append(path)
                else:
                    hash_dict[file_hash] = path

    print(f"Found {len(duplicates_to_delete)} duplicate images. Deleting them now...")

    # Step 3: Delete duplicates and their matching labels safely
    deleted_count = 0
    for img_path in duplicates_to_delete:
        try:
            if os.path.exists(img_path):
                os.remove(img_path)
                deleted_count += 1
                
                # Remove matching label if it exists
                if 'images' in img_path:
                    labels_path = img_path.replace('images', 'labels')
                    txt_path = os.path.splitext(labels_path)[0] + '.txt'
                    if os.path.exists(txt_path):
                        os.remove(txt_path)
        except Exception:
            continue

    print(f"\n✅ Fast Cleanup Complete! Successfully removed {deleted_count} duplicate files.")

if __name__ == "__main__":
    real_fake_path = r"D:\AgriGuard_Integrated_Extract\AgriGuard_V6_SeedCondition_Integrated\datasets\quality\real_fake_images"
    fast_clean_duplicates(real_fake_path, max_workers=8)