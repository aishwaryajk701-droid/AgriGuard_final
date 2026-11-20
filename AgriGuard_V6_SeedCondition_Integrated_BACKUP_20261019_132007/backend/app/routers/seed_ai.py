import os
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.image import Image
from app.models.seed import SeedAnalysis
from app.schemas.seed import SeedAnalysisResponse
from app.services.auth_service import get_current_user
from app.services.storage_service import save_uploaded_image
from app.services.seed_cv_service import SeedCVService
from app.services.seed_condition_service import SeedConditionService
import logging

router = APIRouter(prefix="/seeds", tags=["Seed AI"])

def _resolve_saved_verdict(authenticity_status: Optional[str], morph_dict: dict) -> tuple[str, Optional[bool]]:
    """
    Resolve verdict and nullable is_genuine for saved SeedAnalysis rows without
    converting NON_SEED_IMAGE, INCONCLUSIVE, or UNASSESSED results into REAL or FAKE.
    """
    saved_verdict = (
        morph_dict.get("verdict")
        or (morph_dict.get("model_predictions") or {}).get("authenticity_verdict")
    )
    status_upper = (authenticity_status or "").upper()

    if saved_verdict == "NON_SEED_IMAGE" or "NON_SEED_IMAGE" in status_upper:
        return "NON_SEED_IMAGE", None
    if saved_verdict == "UNASSESSED" or "UNASSESSED" in status_upper or "COULD NOT BE ASSESSED" in status_upper:
        return "UNASSESSED", None
    if "NO SUITABLE SEEDS DETECTED" in status_upper:
        return "NON_SEED_IMAGE", None
    if saved_verdict == "INCONCLUSIVE" or "INCONCLUSIVE" in status_upper or "VISUAL SCREENING ONLY" in status_upper:
        return "INCONCLUSIVE", None
    if saved_verdict in ("REAL", "GENUINE"):
        return "REAL", morph_dict.get("is_genuine", True)
    if saved_verdict == "FAKE":
        return "FAKE", morph_dict.get("is_genuine", False)

    if any(tok in status_upper for tok in ("FAKE", "COUNTERFEIT", "IMPURE", "DEFECTIVE", "ADULTERATED", "NOT REAL")):
        return "FAKE", False
    if "GENUINE" in status_upper or ("REAL" in status_upper and "NOT REAL" not in status_upper):
        return "REAL", True

    return "INCONCLUSIVE", None


@router.post("/upload-and-analyze", response_model=SeedAnalysisResponse)
async def upload_seed_and_analyze(
    seed_crop_type: str = Form("Rice"),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload or capture a seed image, store it in the database, verify whether the image
    contains suitable seed-like objects, and execute 2D visual screening and condition analysis.
    """
    # 1. Save uploaded image to disk and DB
    image_record = save_uploaded_image(
        file=file,
        user_id=current_user.id,
        image_type="seed",
        db=db
    )

    # 2. Run Computer Vision pre-screening and morphological pipeline on image file
    try:
        cv_result = SeedCVService.analyze_seed_image(
            image_path=image_record.file_path,
            seed_crop_type=seed_crop_type,
            image_url=image_record.file_url
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Computer Vision analysis failed: {str(e)}"
        )

    # Requirement 7 & 9: Only run the separate physical-condition classifier when the image
    # contains valid, unambiguous seed-like objects (no non-seed scenes, blank frames, blur, or unrelated objects).
    primary_bbox = None
    if cv_result.get("individual_seeds") and len(cv_result["individual_seeds"]) > 0:
        primary_bbox = cv_result["individual_seeds"][0].get("bounding_box")

    if cv_result.get("is_valid_seed_image", False):
        try:
            physical_condition_assessment = SeedConditionService.predict_image(
                image_record.file_path,
                seed_bbox=primary_bbox
            )
        except Exception:
            logging.getLogger(__name__).exception(
                "Physical-condition classifier unavailable; retaining existing analysis."
            )
            physical_condition_assessment = {
                "status": "unavailable",
                "task": "healthy_vs_damage_image_classification",
                "message": "Physical-condition model could not run. Existing analysis is unchanged."
            }
    elif cv_result.get("verdict") in ("NON_SEED_IMAGE", "UNASSESSED"):
        physical_condition_assessment = {
            "status": "rejected",
            "verdict": cv_result.get("verdict"),
            "task": "healthy_vs_damage_image_classification",
            "message": SeedCVService.NON_SEED_MESSAGE,
        }
    else:
        physical_condition_assessment = {
            "status": "unavailable",
            "verdict": "INCONCLUSIVE",
            "task": "healthy_vs_damage_image_classification",
            "message": (
                "Physical-condition classification was not run because the image is blurry, "
                "ambiguous, or contains unrelated non-seed objects alongside seeds."
            ),
        }

    # Pack existing features and the independent new assessment into stored JSON.
    morph_data = cv_result["morphological_features"]
    morph_data["verdict"] = cv_result.get("verdict")
    morph_data["is_genuine"] = cv_result.get("is_genuine")
    morph_data["is_valid_seed_image"] = cv_result.get("is_valid_seed_image", False)
    morph_data["model_prediction"] = cv_result.get("model_prediction", cv_result.get("verdict"))
    morph_data["physical_condition_assessment"] = physical_condition_assessment
    morph_data["quality_assessment"] = cv_result.get("quality_assessment") or morph_data.get("quality_assessment")
    morph_data["individual_seeds"] = cv_result["individual_seeds"]
    morph_data["real_seeds_count"] = cv_result["real_seeds_count"]
    morph_data["fake_seeds_count"] = cv_result["fake_seeds_count"]
    morph_data["annotated_image_url"] = cv_result.get("annotated_image_url")
    morph_data["symptoms_detected"] = cv_result.get("symptoms_detected", [])
    morph_data["fake_components"] = cv_result.get("fake_components")
    morph_data["nutritional_profile"] = cv_result.get("nutritional_profile")

    # 3. Store SeedAnalysis record in database
    seed_analysis = SeedAnalysis(
        user_id=current_user.id,
        image_id=image_record.id,
        seed_crop_type=cv_result["seed_crop_type"],
        authenticity_status=cv_result["authenticity_status"],
        confidence_score=cv_result["confidence_score"],
        physical_purity_score=cv_result["physical_purity_score"],
        viability_index=cv_result["viability_index"],
        defects_detected=json.dumps(cv_result["defects_detected"]),
        morphological_features=json.dumps(morph_data),
        recommendations=cv_result["recommendations"],
        disclaimer=cv_result["disclaimer"]
    )
    db.add(seed_analysis)
    db.commit()
    db.refresh(seed_analysis)

    image_record.analysis_id = seed_analysis.id
    db.commit()

    resolved_verdict, resolved_is_genuine = _resolve_saved_verdict(
        seed_analysis.authenticity_status, morph_data
    )

    return SeedAnalysisResponse(
        id=seed_analysis.id,
        user_id=seed_analysis.user_id,
        image_id=seed_analysis.image_id,
        seed_crop_type=seed_analysis.seed_crop_type,
        authenticity_status=seed_analysis.authenticity_status,
        verdict=cv_result.get("verdict", resolved_verdict),
        is_genuine=cv_result["is_genuine"] if "is_genuine" in cv_result else resolved_is_genuine,
        confidence_score=seed_analysis.confidence_score,
        physical_purity_score=seed_analysis.physical_purity_score,
        viability_index=seed_analysis.viability_index,
        image_suitability=cv_result.get("image_suitability") or morph_data.get("image_suitability"),
        is_valid_seed_image=cv_result.get("is_valid_seed_image", morph_data.get("is_valid_seed_image")),
        is_rejected=cv_result.get("is_rejected", morph_data.get("is_rejected", False)),
        is_mixed_image=cv_result.get("is_mixed_image", morph_data.get("is_mixed_image", False)),
        unrelated_objects_count=cv_result.get("unrelated_objects_count", morph_data.get("unrelated_objects_count", 0)),
        rejection_reason=cv_result.get("rejection_reason") or morph_data.get("rejection_reason"),
        real_seeds_count=cv_result.get("real_seeds_count", 0),
        fake_seeds_count=cv_result.get("fake_seeds_count", 0),
        total_seeds_count=cv_result.get("total_seeds_count", 0),
        individual_seeds=cv_result.get("individual_seeds", []),
        annotated_image_url=cv_result.get("annotated_image_url"),
        annotated_image_base64=cv_result.get("annotated_image_base64"),
        reference_comparison=cv_result.get("reference_comparison"),
        symptoms_detected=cv_result.get("symptoms_detected", []),
        fake_components=cv_result.get("fake_components"),
        nutritional_profile=cv_result.get("nutritional_profile"),
        defects_detected=cv_result["defects_detected"],
        morphological_features=morph_data,
        physical_condition_assessment=physical_condition_assessment,
        quality_assessment=cv_result.get("quality_assessment") or morph_data.get("quality_assessment"),
        recommendations=seed_analysis.recommendations,
        disclaimer=seed_analysis.disclaimer,
        model_prediction=cv_result.get("model_prediction", cv_result.get("verdict", resolved_verdict)),
        model_confidence_score=cv_result.get("model_confidence_score", seed_analysis.confidence_score),
        optical_seed_count=cv_result.get("optical_seed_count", cv_result.get("total_seeds_count", 0)),
        estimated_physical_purity_percent=cv_result.get("estimated_physical_purity_percent", seed_analysis.physical_purity_score),
        is_laboratory_certified=False,
        laboratory_certification_disclaimer=seed_analysis.disclaimer,
        image_url=image_record.file_url,
        created_at=seed_analysis.created_at
    )

@router.get("/history", response_model=List[SeedAnalysisResponse])
def get_seed_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    scans = (
        db.query(SeedAnalysis)
        .filter(SeedAnalysis.user_id == current_user.id)
        .order_by(SeedAnalysis.created_at.desc())
        .all()
    )
    results = []
    for s in scans:
        img = db.query(Image).filter(Image.id == s.image_id).first()
        morph_dict = json.loads(s.morphological_features) if s.morphological_features else {}
        verdict, is_genuine = _resolve_saved_verdict(s.authenticity_status, morph_dict)
        is_rejected_or_blurry = (
            verdict in ("NON_SEED_IMAGE", "UNASSESSED")
            or morph_dict.get("image_suitability") == "AMBIGUOUS_OR_BLURRY"
        )
        ref_guide = None if is_rejected_or_blurry else SeedCVService.REFERENCE_GUIDES.get(s.seed_crop_type, SeedCVService.REFERENCE_GUIDES["General Seed"])
        fake_comp = None if is_rejected_or_blurry else (morph_dict.get("fake_components") or SeedCVService.CROP_FAKE_ADULTERATION_PROFILES.get(s.seed_crop_type, SeedCVService.CROP_FAKE_ADULTERATION_PROFILES["General Seed"]))
        nutr_prof = None if is_rejected_or_blurry else (morph_dict.get("nutritional_profile") or SeedCVService.CROP_NUTRITIONAL_PROFILES.get(s.seed_crop_type, SeedCVService.CROP_NUTRITIONAL_PROFILES["General Seed"]))
        symptoms = morph_dict.get("symptoms_detected") or []

        results.append(SeedAnalysisResponse(
            id=s.id,
            user_id=s.user_id,
            image_id=s.image_id,
            seed_crop_type=s.seed_crop_type,
            authenticity_status=s.authenticity_status,
            verdict=verdict,
            is_genuine=is_genuine,
            confidence_score=s.confidence_score,
            physical_purity_score=s.physical_purity_score,
            viability_index=s.viability_index,
            image_suitability=morph_dict.get("image_suitability", verdict),
            is_valid_seed_image=morph_dict.get("is_valid_seed_image", not is_rejected_or_blurry),
            is_rejected=morph_dict.get("is_rejected", verdict in ("NON_SEED_IMAGE", "UNASSESSED")),
            is_mixed_image=morph_dict.get("is_mixed_image", False),
            unrelated_objects_count=morph_dict.get("unrelated_objects_count", 0),
            rejection_reason=morph_dict.get("rejection_reason"),
            real_seeds_count=morph_dict.get("real_seeds_count", 0),
            fake_seeds_count=morph_dict.get("fake_seeds_count", 0),
            total_seeds_count=morph_dict.get("detected_seeds_count", 0),
            individual_seeds=morph_dict.get("individual_seeds", []),
            annotated_image_url=morph_dict.get("annotated_image_url") or (img.file_url if img else None),
            reference_comparison=ref_guide,
            symptoms_detected=symptoms,
            fake_components=fake_comp,
            nutritional_profile=nutr_prof,
            defects_detected=json.loads(s.defects_detected) if s.defects_detected else [],
            morphological_features=morph_dict,
            physical_condition_assessment=morph_dict.get("physical_condition_assessment"),
            quality_assessment=morph_dict.get("quality_assessment"),
            recommendations=s.recommendations,
            disclaimer=s.disclaimer,
            model_prediction=morph_dict.get("model_prediction") or verdict,
            model_confidence_score=s.confidence_score,
            optical_seed_count=morph_dict.get("detected_seeds_count", 0),
            estimated_physical_purity_percent=s.physical_purity_score,
            is_laboratory_certified=False,
            laboratory_certification_disclaimer=s.disclaimer,
            image_url=img.file_url if img else None,
            created_at=s.created_at
        ))
    return results

@router.get("/{seed_id}", response_model=SeedAnalysisResponse)
def get_seed_detail(
    seed_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    s = (
        db.query(SeedAnalysis)
        .filter(SeedAnalysis.id == seed_id, SeedAnalysis.user_id == current_user.id)
        .first()
    )
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seed scan not found")

    img = db.query(Image).filter(Image.id == s.image_id).first()
    morph_dict = json.loads(s.morphological_features) if s.morphological_features else {}
    verdict, is_genuine = _resolve_saved_verdict(s.authenticity_status, morph_dict)
    is_rejected_or_blurry = (
        verdict in ("NON_SEED_IMAGE", "UNASSESSED")
        or morph_dict.get("image_suitability") == "AMBIGUOUS_OR_BLURRY"
    )
    ref_guide = None if is_rejected_or_blurry else SeedCVService.REFERENCE_GUIDES.get(s.seed_crop_type, SeedCVService.REFERENCE_GUIDES["General Seed"])
    fake_comp = None if is_rejected_or_blurry else (morph_dict.get("fake_components") or SeedCVService.CROP_FAKE_ADULTERATION_PROFILES.get(s.seed_crop_type, SeedCVService.CROP_FAKE_ADULTERATION_PROFILES["General Seed"]))
    nutr_prof = None if is_rejected_or_blurry else (morph_dict.get("nutritional_profile") or SeedCVService.CROP_NUTRITIONAL_PROFILES.get(s.seed_crop_type, SeedCVService.CROP_NUTRITIONAL_PROFILES["General Seed"]))
    symptoms = morph_dict.get("symptoms_detected") or []

    return SeedAnalysisResponse(
        id=s.id,
        user_id=s.user_id,
        image_id=s.image_id,
        seed_crop_type=s.seed_crop_type,
        authenticity_status=s.authenticity_status,
        verdict=verdict,
        is_genuine=is_genuine,
        confidence_score=s.confidence_score,
        physical_purity_score=s.physical_purity_score,
        viability_index=s.viability_index,
        image_suitability=morph_dict.get("image_suitability", verdict),
        is_valid_seed_image=morph_dict.get("is_valid_seed_image", not is_rejected_or_blurry),
        is_rejected=morph_dict.get("is_rejected", verdict in ("NON_SEED_IMAGE", "UNASSESSED")),
        is_mixed_image=morph_dict.get("is_mixed_image", False),
        unrelated_objects_count=morph_dict.get("unrelated_objects_count", 0),
        rejection_reason=morph_dict.get("rejection_reason"),
        real_seeds_count=morph_dict.get("real_seeds_count", 0),
        fake_seeds_count=morph_dict.get("fake_seeds_count", 0),
        total_seeds_count=morph_dict.get("detected_seeds_count", 0),
        individual_seeds=morph_dict.get("individual_seeds", []),
        annotated_image_url=morph_dict.get("annotated_image_url") or (img.file_url if img else None),
        reference_comparison=ref_guide,
        symptoms_detected=symptoms,
        fake_components=fake_comp,
        nutritional_profile=nutr_prof,
        defects_detected=json.loads(s.defects_detected) if s.defects_detected else [],
        morphological_features=morph_dict,
        physical_condition_assessment=morph_dict.get("physical_condition_assessment"),
        quality_assessment=morph_dict.get("quality_assessment"),
        recommendations=s.recommendations,
        disclaimer=s.disclaimer,
        model_prediction=morph_dict.get("model_prediction") or verdict,
        model_confidence_score=s.confidence_score,
        optical_seed_count=morph_dict.get("detected_seeds_count", 0),
        estimated_physical_purity_percent=s.physical_purity_score,
        is_laboratory_certified=False,
        laboratory_certification_disclaimer=s.disclaimer,
        image_url=img.file_url if img else None,
        created_at=s.created_at
    )

@router.delete("/{seed_id}", status_code=status.HTTP_200_OK)
def delete_seed_scan(
    seed_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    s = (
        db.query(SeedAnalysis)
        .filter(SeedAnalysis.id == seed_id, SeedAnalysis.user_id == current_user.id)
        .first()
    )
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seed scan not found")

    if s.image_id:
        img = db.query(Image).filter(Image.id == s.image_id).first()
        if img:
            try:
                if img.file_path and os.path.exists(img.file_path):
                    os.remove(img.file_path)
            except Exception:
                pass
            db.delete(img)

    db.delete(s)
    db.commit()
    return {"message": "Seed scan deleted successfully", "id": seed_id}

