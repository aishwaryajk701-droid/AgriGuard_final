from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.image import Image
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/images", tags=["Images"])

@router.get("")
def get_user_images(
    field_id: Optional[int] = Query(None),
    image_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Image).filter(Image.user_id == current_user.id)
    if field_id is not None:
        query = query.filter(Image.field_id == field_id)
    if image_type:
        query = query.filter(Image.image_type == image_type)
        
    images = query.order_by(Image.created_at.desc()).all()
    return [
        {
            "id": img.id,
            "field_id": img.field_id,
            "image_type": img.image_type,
            "file_url": img.file_url,
            "original_filename": img.original_filename,
            "file_size_bytes": img.file_size_bytes,
            "created_at": img.created_at
        }
        for img in images
    ]
