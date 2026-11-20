import os
import cv2
from concurrent.futures import ThreadPoolExecutor, as_completed

def process_single_image(args):
    img_path, labels_dir = args
    valid_extensions = ('.jpg', '.jpeg', '.png')
    
    if not img_path.lower().endswith(valid_extensions):
        return False
        
    try:
        image = cv2.imread(img_path)
        if image is None:
            return False

        h, w, _ = image.shape
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        label_lines = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if 30 < area < (w * h * 0.7):
                x, y, bw, bh = cv2.boundingRect(cnt)
                x_center = (x + bw / 2.0) / w
                y_center = (y + bh / 2.0) / h
                norm_w = bw / float(w)
                norm_h = bh / float(h)
                label_lines.append(f"0 {x_center:.6f} {y_center:.6f} {norm_w:.6f} {norm_h:.6f}")

        img_name = os.path.basename(img_path)
        txt_filename = os.path.splitext(img_name)[0] + ".txt"
        txt_path = os.path.join(labels_dir, txt_filename)
        
        with open(txt_path, "w") as f:
            f.write("\n".join(label_lines))
        return True
    except Exception:
        return False

def fast_generate_labels_for_real_fake(base_dir, max_workers=8):
    print(f"Scanning REAL/FAKE folder structure in: {base_dir}")
    
    tasks = []
    
    # Walk through the structure and collect all valid image tasks
    for root, dirs, files in os.walk(base_dir):
        folder_name = os.path.basename(root).upper()
        if folder_name in ['REAL', 'FAKE']:
            labels_dir = os.path.join(root, 'labels')
            os.makedirs(labels_dir, exist_ok=True)
            
            for file in files:
                if file.lower().endswith(('.jpg', '.jpeg', '.png')):
                    img_path = os.path.join(root, file)
                    tasks.append((img_path, labels_dir))

    total_images = len(tasks)
    print(f"Found {total_images} images to process. Starting multi-threaded label generation...")

    success_count = 0
    # Process images in parallel using multiple CPU threads
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(process_single_image, task) for task in tasks]
        for future in as_completed(futures):
            if future.result():
                success_count += 1

    print(f"\n🎉 Done! Successfully generated labels for {success_count} / {total_images} images.")

if __name__ == "__main__":
    real_fake_path = r"D:\AgriGuard_Integrated_Extract\AgriGuard_V6_SeedCondition_Integrated\datasets\quality\real_fake_images"
    fast_generate_labels_for_real_fake(real_fake_path, max_workers=8)