from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.analysis import FieldAnalysis
from app.schemas.analysis import CropRecommendationOut, FertilizerRecommendationOut, DiseaseRiskOut
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/crops", tags=["Crop Recommendation Engine"])

@router.get("/recommendations/{analysis_id}", response_model=Dict[str, List[CropRecommendationOut]])
def get_crop_recommendations(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    analysis = db.query(FieldAnalysis).filter(
        FieldAnalysis.id == analysis_id,
        FieldAnalysis.user_id == current_user.id
    ).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found")

    recommended = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if c.is_recommended]
    to_avoid = [CropRecommendationOut.model_validate(c) for c in analysis.crop_recommendations if not c.is_recommended]

    return {
        "recommended_crops": recommended,
        "crops_to_avoid": to_avoid
    }

@router.get("/fertilizers/{analysis_id}", response_model=List[FertilizerRecommendationOut])
def get_fertilizers(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    analysis = db.query(FieldAnalysis).filter(
        FieldAnalysis.id == analysis_id,
        FieldAnalysis.user_id == current_user.id
    ).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found")

    return [FertilizerRecommendationOut.model_validate(f) for f in analysis.fertilizer_recommendations]

@router.get("/risks/{analysis_id}", response_model=List[DiseaseRiskOut])
def get_disease_risks(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    analysis = db.query(FieldAnalysis).filter(
        FieldAnalysis.id == analysis_id,
        FieldAnalysis.user_id == current_user.id
    ).first()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found")

    return [DiseaseRiskOut.model_validate(r) for r in analysis.disease_risks]
