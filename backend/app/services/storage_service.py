import os
import uuid
from pathlib import Path
from typing import Optional
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session
from PIL import Image as PILImage
from app.config import settings
from app.models.image import Image

os.makedirs(os.path.join(settings.UPLOAD_DIR, "soil"), exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "seeds"), exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "satellite"), exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "fields"), exist_ok=True)

def save_uploaded_image(
    file: UploadFile,
    user_id: int,
    image_type: str,
    db: Session,
    field_id: Optional[int] = None,
    analysis_id: Optional[int] = None
) -> Image:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(settings.ALLOWED_IMAGE_EXTENSIONS)}"
        )

    # Subdirectory based on type
    subdir = "fields"
    if image_type in ["soil", "land"]:
        subdir = "soil"
    elif image_type == "seed":
        subdir = "seeds"
    elif image_type == "satellite":
        subdir = "satellite"

    unique_filename = f"{uuid.uuid4().hex}{ext}"
    target_dir = Path(settings.UPLOAD_DIR) / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    file_path = target_dir / unique_filename

    # Read and validate size
    contents = file.file.read()
    file_size = len(contents)
    if file_size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB"
        )
    if file_size == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    with open(file_path, "wb") as f:
        f.write(contents)

    # Verify PIL can open it (ensures valid image structure)
    try:
        with PILImage.open(file_path) as img:
            img.verify()
    except Exception as e:
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=400, detail=f"Corrupt or invalid image file: {str(e)}")

    file_url = f"/uploads/{subdir}/{unique_filename}"

    image_record = Image(
        user_id=user_id,
        field_id=field_id,
        analysis_id=analysis_id,
        image_type=image_type,
        file_path=str(file_path),
        file_url=file_url,
        original_filename=file.filename,
        file_size_bytes=file_size
    )
    db.add(image_record)
    db.commit()
    db.refresh(image_record)
    return image_record
