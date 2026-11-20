import os
import cv2

def generate_labels_for_nested(base_dir):
    valid_extensions = ('.jpg', '.jpeg', '.png')
    print(f"Generating YOLO labels for nested folders in: {base_dir}")
    
    generated_count = 0
    
    for root, dirs, files in os.walk(base_dir):
        # Target any folder named 'images'
        if os.path.basename(root).lower() == 'images':
            images_dir = root
            parent_dir = os.path.dirname(images_dir)
            labels_dir = os.path.join(parent_dir, 'labels')
            os.makedirs(labels_dir, exist_ok=True)
            
            image_files = [f for f in files if f.lower().endswith(valid_extensions)]
            if not image_files:
                continue
                
            for img_name in image_files:
                img_path = os.path.join(images_dir, img_name)
                image = cv2.imread(img_path)
                if image is None:
                    continue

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

                txt_filename = os.path.splitext(img_name)[0] + ".txt"
                txt_path = os.path.join(labels_dir, txt_filename)
                
                with open(txt_path, "w") as f:
                    f.write("\n".join(label_lines))
                generated_count += 1

            rel_path = os.path.relpath(labels_dir, base_dir)
            print(f"✅ Generated labels in: {rel_path}")

    print(f"\n🎉 Finished! Successfully generated labels for {generated_count} images in real_fake_images.")

if __name__ == "__main__":
    real_fake_path = r"D:\AgriGuard_Integrated_Extract\AgriGuard_V6_SeedCondition_Integrated\datasets\quality\real_fake_images"
    generate_labels_for_nested(real_fake_path)