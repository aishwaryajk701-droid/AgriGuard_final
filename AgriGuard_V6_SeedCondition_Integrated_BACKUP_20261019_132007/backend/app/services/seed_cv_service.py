import os
import json
import base64
import logging
from typing import Dict, Any, List, Tuple, Optional
import cv2
import numpy as np

try:
    import joblib
except ImportError:
    joblib = None

logger = logging.getLogger(__name__)

ML_MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "ml", "seed_classifier_gb.joblib")
_ml_classifier_instance = None

def get_trained_ml_classifier():
    """Load the trained benchmark ML model if available."""
    global _ml_classifier_instance
    if _ml_classifier_instance is None and joblib is not None:
        if os.path.exists(ML_MODEL_PATH):
            try:
                _ml_classifier_instance = joblib.load(ML_MODEL_PATH)
                logger.info("Successfully loaded ML seed classifier from %s", ML_MODEL_PATH)
            except Exception as e:
                logger.warning("Could not load ML seed classifier: %s", e)
    return _ml_classifier_instance


_face_cascades = None
_eye_cascade = None

def _get_face_cascades():
    """Load OpenCV Haar cascades for human face detection if available."""
    global _face_cascades
    if _face_cascades is None:
        _face_cascades = []
        haar_dir = getattr(cv2.data, "haarcascades", "")
        if haar_dir:
            for xml_name in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml"):
                xml_path = os.path.join(haar_dir, xml_name)
                if os.path.exists(xml_path):
                    cascade = cv2.CascadeClassifier(xml_path)
                    if not cascade.empty():
                        _face_cascades.append(cascade)
    return _face_cascades


def _get_eye_cascade():
    """Load OpenCV Haar eye cascade for secondary face feature verification."""
    global _eye_cascade
    if _eye_cascade is None:
        haar_dir = getattr(cv2.data, "haarcascades", "")
        if haar_dir:
            xml_path = os.path.join(haar_dir, "haarcascade_eye.xml")
            if os.path.exists(xml_path):
                cascade = cv2.CascadeClassifier(xml_path)
                if not cascade.empty():
                    _eye_cascade = cascade
    return _eye_cascade


class SeedCVService:
    """
    2D Computer Vision Screening Pipeline for Seed Morphometry and Visual Anomaly Detection.

    Important Scientific Scope:
    - Measures observable 2D contour geometry (aspect ratio, solidity, circularity) and
      uncalibrated pixel color/texture statistics on segmented particles.
    - Never declares seeds genuine or counterfeit solely from 2D visual thresholds;
      returns an explicit INCONCLUSIVE authenticity verdict when particles are segmented,
      or UNASSESSED when no particles can be segmented.
    - Does not infer plastic/polymer composition, chemical adulteration, manufacturing methods,
      health hazards, nutritional content, or biological germination viability from 2D images.
    """

    # Baseline 2D morphological parameters for visual screening by crop type
    VARIETY_PROFILES = {
        "Rice": {
            "target_aspect_ratio": 3.0,
            "aspect_ratio_range": (1.6, 4.6),
            "min_solidity": 0.42,
            "min_circularity": 0.18,
            "max_circularity": 0.75,
            "target_hue": (8, 30),
        },
        "Wheat": {
            "target_aspect_ratio": 2.0,
            "aspect_ratio_range": (1.3, 3.2),
            "min_solidity": 0.78,
            "min_circularity": 0.38,
            "max_circularity": 0.85,
            "target_hue": (8, 45),
        },
        "Maize": {
            "target_aspect_ratio": 1.25,
            "aspect_ratio_range": (0.9, 1.85),
            "min_solidity": 0.78,
            "min_circularity": 0.50,
            "max_circularity": 0.95,
            "target_hue": (10, 50),
        },
        "Soybean": {
            "target_aspect_ratio": 1.15,
            "aspect_ratio_range": (0.85, 1.45),
            "min_solidity": 0.80,
            "min_circularity": 0.60,
            "max_circularity": 0.98,
            "target_hue": (12, 50),
        },
        "Chickpea / Gram": {
            "target_aspect_ratio": 1.35,
            "aspect_ratio_range": (0.95, 1.85),
            "min_solidity": 0.76,
            "min_circularity": 0.45,
            "max_circularity": 0.90,
            "target_hue": (5, 45),
        },
        "Mustard": {
            "target_aspect_ratio": 1.05,
            "aspect_ratio_range": (0.85, 1.35),
            "min_solidity": 0.80,
            "min_circularity": 0.70,
            "max_circularity": 0.99,
            "target_hue": (0, 35),
        },
        "General Seed": {
            "target_aspect_ratio": 1.8,
            "aspect_ratio_range": (0.8, 5.0),
            "min_solidity": 0.75,
            "min_circularity": 0.25,
            "max_circularity": 0.99,
            "target_hue": (0, 180),
        }
    }

    # Visual screening reference guides (2D appearance criteria only; not proof of authenticity)
    REFERENCE_GUIDES = {
        "Rice": {
            "crop": "Paddy / Rice",
            "real_title": "Visual Reference: Conforming Paddy / Rice Appearance",
            "real_description": "Expected 2D visual profile for intact paddy/rice grains under diffuse lighting. Visual conformity alone does not prove genetic authenticity or germination viability.",
            "real_hallmarks": [
                "Elongated spindle contour with aspect ratio typically between 1.6 and 4.6",
                "Intact outer boundary without severe concavities or broken halves",
                "Consistent warm amber-to-cream surface hue across the sample",
                "Requires accredited ISTA laboratory testing to verify germination and genetic purity"
            ],
            "fake_title": "Visual Reference: Visually Flagged / Non-Conforming Particles",
            "fake_description": "Observable 2D visual anomalies that warrant manual physical inspection and laboratory testing. Image anomalies do not prove counterfeit origin.",
            "fake_warning_signs": [
                "Fragmented or cleaved contours with low solidity indicating possible breakage",
                "Aspect ratio outside typical paddy/rice baseline range",
                "Strong surface color deviation relative to the crop baseline or sample median",
                "High interior texture roughness or irregular boundary geometry"
            ]
        },
        "Wheat": {
            "crop": "Wheat",
            "real_title": "Visual Reference: Conforming Wheat Appearance",
            "real_description": "Expected 2D visual profile for intact wheat kernels. Visual conformity alone does not confirm varietal certification or seed viability.",
            "real_hallmarks": [
                "Oval contour with aspect ratio typically between 1.3 and 3.2",
                "High contour solidity (>= 0.78) without deep boundary fractures",
                "Consistent golden-tan surface coloration under uniform illumination",
                "Requires accredited laboratory testing to verify germination and seed health"
            ],
            "fake_title": "Visual Reference: Visually Flagged / Non-Conforming Particles",
            "fake_description": "Observable 2D visual anomalies that warrant physical inspection and laboratory verification.",
            "fake_warning_signs": [
                "Irregular or shriveled 2D contour boundaries with reduced solidity",
                "Broken or chipped kernel fragments",
                "Localized dark discoloration or strong hue deviation from sample median",
                "Foreign particle shapes outside expected wheat aspect-ratio limits"
            ]
        },
        "Maize": {
            "crop": "Maize / Corn",
            "real_title": "Visual Reference: Conforming Maize Kernel Appearance",
            "real_description": "Expected 2D visual profile for intact maize kernels. 2D images cannot distinguish F1 hybrid seed from F2 grain without laboratory testing.",
            "real_hallmarks": [
                "Broad wedge-to-rounded contour with aspect ratio typically between 0.9 and 1.85",
                "Smooth, high-solidity outer boundary without chipped corners",
                "Consistent yellow-to-orange surface hue across segmented kernels",
                "Requires genetic and laboratory germination testing for hybrid certification"
            ],
            "fake_title": "Visual Reference: Visually Flagged / Non-Conforming Particles",
            "fake_description": "Observable 2D visual anomalies requiring physical and laboratory inspection.",
            "fake_warning_signs": [
                "Fractured or incomplete kernel contours with low solidity",
                "Pronounced surface color variation or dark blotches",
                "High surface texture variance suggesting wrinkling or surface damage",
                "Particle dimensions outside typical maize kernel aspect-ratio bounds"
            ]
        },
        "Soybean": {
            "crop": "Soybean",
            "real_title": "Visual Reference: Conforming Soybean Appearance",
            "real_description": "Expected 2D visual profile for intact soybean seeds. Visual appearance cannot verify oil/protein content or germination capacity.",
            "real_hallmarks": [
                "Sub-spherical contour with aspect ratio typically between 0.85 and 1.45",
                "High circularity and solidity indicating a smooth, unsplit outline",
                "Uniform cream-to-yellow surface tone across the sample",
                "Requires accredited laboratory testing to establish viability and purity"
            ],
            "fake_title": "Visual Reference: Visually Flagged / Non-Conforming Particles",
            "fake_description": "Observable 2D visual anomalies requiring physical and laboratory inspection.",
            "fake_warning_signs": [
                "Split or irregular outlines with reduced solidity and circularity",
                "Elevated interior texture variance from wrinkled or damaged seed coats",
                "Abnormal dark or discolored surface patches",
                "Non-globular foreign particles outside expected aspect-ratio bounds"
            ]
        },
        "Chickpea / Gram": {
            "crop": "Chickpea / Gram",
            "real_title": "Visual Reference: Conforming Chickpea Appearance",
            "real_description": "Expected 2D visual profile for intact chickpea seeds. Visual screening cannot establish varietal purity or absence of chemical residues.",
            "real_hallmarks": [
                "Angular-globular contour with aspect ratio typically between 0.95 and 1.85",
                "Intact contour solidity (>= 0.76) without split cotyledon fragments",
                "Uniform tan-to-brown surface coloration",
                "Requires laboratory testing to confirm germination and physical purity"
            ],
            "fake_title": "Visual Reference: Visually Flagged / Non-Conforming Particles",
            "fake_description": "Observable 2D visual anomalies requiring physical and laboratory inspection.",
            "fake_warning_signs": [
                "Broken halves or notched contours reducing solidity",
                "Surface color outliers deviating from the sample median",
                "Excessive surface roughness or irregular boundary circularity",
                "Particles with aspect ratios outside typical chickpea bounds"
            ]
        },
        "Mustard": {
            "crop": "Mustard / Rapeseed",
            "real_title": "Visual Reference: Conforming Mustard Seed Appearance",
            "real_description": "Expected 2D visual profile for intact mustard seeds. Standard photographs cannot reliably identify toxic weed seed species without microscopic/laboratory taxonomy.",
            "real_hallmarks": [
                "Nearly spherical 2D contour with aspect ratio between 0.85 and 1.35",
                "High circularity (>= 0.70) and solidity (>= 0.80)",
                "Consistent dark brown-to-reddish-black surface appearance",
                "Requires accredited laboratory purity and botanical examination"
            ],
            "fake_title": "Visual Reference: Visually Flagged / Non-Conforming Particles",
            "fake_description": "Observable 2D visual anomalies requiring microscopic and laboratory inspection.",
            "fake_warning_signs": [
                "Irregular, non-spherical contours with low circularity or solidity",
                "Crushed or fragmented particle outlines",
                "Unusual brightness or hue variation across segmented particles",
                "Elongated chaff or debris outside spherical aspect-ratio limits"
            ]
        },
        "General Seed": {
            "crop": "General Certified Seed",
            "real_title": "Visual Reference: Conforming Seed Appearance",
            "real_description": "Baseline 2D contour and color consistency for general seed screening. Authenticity and viability cannot be confirmed from an image.",
            "real_hallmarks": [
                "Consistent contour aspect ratio and solidity across segmented particles",
                "Intact particle boundaries without severe fragmentation",
                "Uniform surface hue and brightness distribution",
                "Requires accredited laboratory testing for certification"
            ],
            "fake_title": "Visual Reference: Visually Flagged / Non-Conforming Particles",
            "fake_description": "Observable 2D visual anomalies requiring manual and laboratory inspection.",
            "fake_warning_signs": [
                "Low contour solidity from broken or chipped particles",
                "High interior texture variance or irregular circularity",
                "Color or brightness outliers relative to the sample median",
                "Extreme aspect ratios outside baseline screening bounds"
            ]
        }
    }

    # Reference nutritional metadata (explicitly marked as unmeasured literature reference)
    _UNMEASURED_NUTRITION_NOTE = (
        "Not measured from image: 2D optical screening cannot determine biochemical composition. "
        "Consult accredited laboratory proximate analysis for actual nutrient values."
    )
    _UNMEASURED_VIABILITY_NOTE = (
        "Unavailable from 2D image: biological embryo viability and germination capacity cannot be "
        "established optically and require accredited laboratory testing (e.g., ISTA germination or Tetrazolium test)."
    )

    CROP_NUTRITIONAL_PROFILES = {
        crop_key: {
            "crop": crop_label,
            "headline": f"{crop_label} - Biochemical & Viability Data Unavailable from 2D Image",
            "proteins": "Not measured from 2D image (requires laboratory protein assay).",
            "carbohydrates": "Not measured from 2D image (requires laboratory carbohydrate analysis).",
            "fats_lipids": "Not measured from 2D image (requires laboratory lipid extraction).",
            "dietary_fiber": "Not measured from 2D image (requires laboratory fiber analysis).",
            "vitamins_minerals": "Not measured from 2D image (requires laboratory elemental/vitamin assay).",
            "embryo_vitality": "Unavailable from 2D image: biological embryo viability cannot be confirmed optically; accredited laboratory germination testing is required.",
            "macronutrient_distribution": {
                "Measurement Status": "Unavailable from 2D Image",
                "Required Method": "Laboratory Proximate Analysis"
            }
        }
        for crop_key, crop_label in [
            ("Rice", "Paddy / Rice"),
            ("Wheat", "Wheat"),
            ("Maize", "Maize / Corn"),
            ("Soybean", "Soybean"),
            ("Chickpea / Gram", "Chickpea / Gram"),
            ("Mustard", "Mustard / Rapeseed"),
            ("General Seed", "General Certified Seed"),
        ]
    }

    # Adulteration profile placeholder (explicitly removes unsupported claims of plastic, dyes, toxins, or manufacturing methods)
    CROP_FAKE_ADULTERATION_PROFILES = {
        crop_key: {
            "crop": crop_label,
            "alert_title": f"Visual Screening Limitation - Material Composition Unverified ({crop_label})",
            "components_used": [
                "Material composition (such as synthetic polymers, chemical dyes, mineral fillers, or foreign species) cannot be determined from a 2D photograph.",
                "Flagged particles indicate only 2D contour, aspect-ratio, color, or surface-texture deviations under current lighting and background conditions."
            ],
            "manufacturing_method": None,
            "health_hazards": None,
            "household_tests": []
        }
        for crop_key, crop_label in [
            ("Rice", "Paddy / Rice"),
            ("Wheat", "Wheat"),
            ("Maize", "Maize / Corn"),
            ("Soybean", "Soybean"),
            ("Chickpea / Gram", "Chickpea / Gram"),
            ("Mustard", "Mustard / Rapeseed"),
            ("General Seed", "General Certified Seed"),
        ]
    }

    NON_SEED_MESSAGE = "No suitable seeds detected. Please upload a clear image of seeds."

    @classmethod
    def _build_rejected_response(
        cls,
        seed_crop_type: str,
        image_url: Optional[str],
        verdict: str,
        rejection_reason: str,
        disclaimer_text: str,
        unavailable_lab_measurements: Dict[str, str],
        quality_assessment: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Build a clean response for rejected images (NON_SEED_IMAGE or UNASSESSED)
        without any seed authenticity, seed variety, damage, or viability conclusions.
        """
        status_msg = cls.NON_SEED_MESSAGE
        morphology = {
            "detected_seeds_count": 0,
            "real_seeds_count": 0,
            "fake_seeds_count": 0,
            "unrelated_objects_count": 0,
            "average_aspect_ratio": 0.0,
            "average_circularity": 0.0,
            "average_solidity": 0.0,
            "average_surface_hue": 0.0,
            "texture_roughness_variance": 0.0,
            "broken_particles_count": 0,
            "wrinkled_particles_count": 0,
            "color_outliers_count": 0,
            "dimension_outliers_count": 0,
            "clarity": f"Rejected ({verdict}: {rejection_reason})",
            "variety_baseline": None,
            "verdict": verdict,
            "is_genuine": None,
            "is_valid_seed_image": False,
            "image_suitability": verdict,
            "rejection_reason": rejection_reason,
            "observed_visual_features": {
                "segmented_particle_count": 0,
                "visually_conforming_count": 0,
                "visually_flagged_count": 0,
                "status": "rejected_no_suitable_seeds",
                "reason": rejection_reason,
            },
            "model_predictions": {
                "authenticity_verdict": verdict,
                "note": cls.NON_SEED_MESSAGE,
            },
            "estimates": {
                "optical_conformity_ratio_percent": None,
                "heuristic_segmentation_quality_score": None,
                "note": "Image rejected prior to seed-condition analysis; numeric scores are set to 0.0 for schema compatibility.",
            },
            "unavailable_laboratory_measurements": unavailable_lab_measurements,
        }
        if quality_assessment is None:
            quality_assessment = {
                "is_quality_acceptable": False,
                "issues": [f"Image rejected ({verdict}): {rejection_reason}"],
                "guidance": ["Ensure the camera is pointed at genuine seed samples placed on a plain background."],
                "metrics": {
                    "mean_brightness": 0.0,
                    "sharpness_laplacian": 0.0,
                    "max_gradient": 0.0,
                    "overexposed_ratio": 0.0,
                    "underexposed_ratio": 0.0,
                    "seed_count": 0,
                    "unrelated_count": 0,
                }
            }
        morphology["quality_assessment"] = quality_assessment
        return {
            "seed_crop_type": seed_crop_type,
            "authenticity_status": status_msg,
            "verdict": verdict,
            "is_genuine": None,
            "is_valid_seed_image": False,
            "confidence_score": 0.0,
            "physical_purity_score": 0.0,
            "viability_index": 0.0,
            "viability_metric_type": "Not applicable (image rejected: no suitable seeds detected)",
            "is_laboratory_certified": False,
            "laboratory_testing_required": cls.NON_SEED_MESSAGE,
            "real_seeds_count": 0,
            "fake_seeds_count": 0,
            "total_seeds_count": 0,
            "individual_seeds": [],
            "defects_detected": [cls.NON_SEED_MESSAGE],
            "morphological_features": morphology,
            "quality_assessment": quality_assessment,
            "recommendations": cls.NON_SEED_MESSAGE,
            "disclaimer": disclaimer_text,
            "annotated_image_url": image_url,
            "annotated_image_base64": None,
            "reference_comparison": None,
            "symptoms_detected": [cls.NON_SEED_MESSAGE],
            "fake_components": None,
            "nutritional_profile": None,
            "model_prediction": verdict,
            "model_confidence_score": 0.0,
            "optical_seed_count": 0,
            "estimated_physical_purity_percent": 0.0,
            "laboratory_certification_disclaimer": disclaimer_text,
        }

    @classmethod
    def _build_blurry_or_ambiguous_response(
        cls,
        seed_crop_type: str,
        image_url: Optional[str],
        reason_detail: str,
        lap_var: float,
        disclaimer_text: str,
        unavailable_lab_measurements: Dict[str, str],
        quality_assessment: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Build an explicit INCONCLUSIVE response when an image is blurry or contains
        ambiguous objects that cannot be confidently identified as seeds.
        """
        status_msg = "INCONCLUSIVE - Image Too Blurry or Ambiguous for Confident Seed Identification"
        rec_msg = (
            "The uploaded image is blurry or ambiguous, so objects cannot be confidently identified as seeds. "
            "Please upload a sharp, well-focused top-down photograph of separated seeds on a plain, high-contrast surface."
        )
        defect_msg = (
            f"Image is blurry or ambiguous ({reason_detail}); seed-condition and visual screening conclusions cannot be drawn."
        )
        morphology = {
            "detected_seeds_count": 0,
            "real_seeds_count": 0,
            "fake_seeds_count": 0,
            "unrelated_objects_count": 0,
            "average_aspect_ratio": 0.0,
            "average_circularity": 0.0,
            "average_solidity": 0.0,
            "average_surface_hue": 0.0,
            "texture_roughness_variance": round(lap_var, 2),
            "broken_particles_count": 0,
            "wrinkled_particles_count": 0,
            "color_outliers_count": 0,
            "dimension_outliers_count": 0,
            "clarity": f"Inconclusive ({reason_detail})",
            "variety_baseline": None,
            "verdict": "INCONCLUSIVE",
            "is_genuine": None,
            "is_valid_seed_image": False,
            "image_suitability": "AMBIGUOUS_OR_BLURRY",
            "observed_visual_features": {
                "segmented_particle_count": 0,
                "visually_conforming_count": 0,
                "visually_flagged_count": 0,
                "laplacian_sharpness_variance": round(lap_var, 2),
                "status": "blurry_or_ambiguous_image",
                "reason": reason_detail,
            },
            "model_predictions": {
                "authenticity_verdict": "INCONCLUSIVE",
                "note": "Image is blurry or ambiguous; authenticity, variety, and seed condition cannot be guessed.",
            },
            "estimates": {
                "optical_conformity_ratio_percent": None,
                "heuristic_segmentation_quality_score": None,
                "note": "Scores set to 0.0 for schema compatibility because image is blurry or ambiguous.",
            },
            "unavailable_laboratory_measurements": unavailable_lab_measurements,
        }
        if quality_assessment is None:
            quality_assessment = {
                "is_quality_acceptable": False,
                "issues": [f"Image blurry/ambiguous: {reason_detail}"],
                "guidance": ["Hold camera steady: Tap screen to focus and ensure adequate light before shooting."],
                "metrics": {
                    "mean_brightness": 0.0,
                    "sharpness_laplacian": round(lap_var, 2),
                    "max_gradient": 0.0,
                    "overexposed_ratio": 0.0,
                    "underexposed_ratio": 0.0,
                    "seed_count": 0,
                    "unrelated_count": 0,
                }
            }
        morphology["quality_assessment"] = quality_assessment
        return {
            "seed_crop_type": seed_crop_type,
            "authenticity_status": status_msg,
            "verdict": "INCONCLUSIVE",
            "is_genuine": None,
            "is_valid_seed_image": False,
            "confidence_score": 0.0,
            "physical_purity_score": 0.0,
            "viability_index": 0.0,
            "viability_metric_type": "Unavailable (image is blurry or ambiguous)",
            "is_laboratory_certified": False,
            "laboratory_testing_required": rec_msg,
            "real_seeds_count": 0,
            "fake_seeds_count": 0,
            "total_seeds_count": 0,
            "individual_seeds": [],
            "defects_detected": [defect_msg],
            "morphological_features": morphology,
            "quality_assessment": quality_assessment,
            "recommendations": rec_msg,
            "disclaimer": disclaimer_text,
            "annotated_image_url": image_url,
            "annotated_image_base64": None,
            "reference_comparison": None,
            "symptoms_detected": [
                defect_msg,
                "No seed authenticity, variety, damage, or viability conclusions are guessed for blurry or ambiguous images.",
            ],
            "fake_components": None,
            "nutritional_profile": None,
            "model_prediction": "INCONCLUSIVE",
            "model_confidence_score": 0.0,
            "optical_seed_count": 0,
            "estimated_physical_purity_percent": 0.0,
            "laboratory_certification_disclaimer": disclaimer_text,
        }

    @classmethod
    def analyze_seed_image(
        cls,
        image_path: str,
        seed_crop_type: str = "Rice",
        image_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute 2D OpenCV morphological and colorimetric screening on the seed image.
        1. Pre-screens image suitability (rejecting non-seed images such as faces, landscapes,
           buildings, vehicles, or unrelated objects with NON_SEED_IMAGE, and blank images with UNASSESSED).
        2. Returns INCONCLUSIVE without guessing when the image is blurry, ambiguous, or contains
           a mixture of seed candidates and unrelated objects.
        3. Preserves the OpenCV seed-detection and per-seed contour screening algorithm on valid seed images.
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found at {image_path}")

        # 1. Load image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError("Failed to decode image file via OpenCV")

        h, w = img.shape[:2]
        max_dim = 1200
        if max(h, w) > max_dim:
            scale = max_dim / float(max(h, w))
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
            h, w = img.shape[:2]

        annotated_img = img.copy()
        total_image_area = float(h * w)

        disclaimer_text = (
            "IMPORTANT NOTICE & SCIENTIFIC LIMITATION: This 2D computer-vision screening measures only external contour geometry, "
            "surface color, and texture variation under uncalibrated lighting. It cannot determine seed authenticity, counterfeit origin, "
            "plastic/chemical composition, nutritional content, genetic purity, or biological germination viability, and does NOT substitute "
            "for accredited ISTA/AOSA laboratory seed testing."
        )

        unavailable_lab_measurements = {
            "seed_authenticity_and_counterfeit_status": "Unavailable from 2D image (cannot verify genetic origin or synthetic/adulterant material composition)",
            "germination_viability": "Unavailable from 2D image (viability_index set to 0.0; requires ISTA standard germination or Tetrazolium testing)",
            "gravimetric_physical_purity": "Unavailable from 2D image (requires weighed separation of pure seed, other seed, and inert matter)",
            "chemical_or_polymer_adulteration": "Unavailable from 2D image (cannot detect plastic resins, waxes, dyes, or toxins optically)",
            "nutritional_and_biochemical_composition": "Unavailable from 2D image (requires proximate laboratory assay)"
        }

        # 2. Color space conversion
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

        # ----------------------------------------------------
        # STEP 2A: PRE-CHECK FOR HUMAN FACES (PORTRAITS / SELFIES)
        # ----------------------------------------------------
        eye_cascade = _get_eye_cascade()
        for cascade in _get_face_cascades():
            try:
                faces = cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(max(40, w // 8), max(40, h // 8))
                )
                for (fx, fy, fw, fh) in faces:
                    face_area_ratio = (fw * fh) / float(total_image_area)
                    if face_area_ratio >= 0.04:
                        face_roi = gray[fy:fy+fh, fx:fx+fw]
                        eyes = eye_cascade.detectMultiScale(face_roi, scaleFactor=1.1, minNeighbors=6) if eye_cascade else []
                        if len(eyes) >= 1 or face_area_ratio >= 0.40:
                            return cls._build_rejected_response(
                                seed_crop_type=seed_crop_type,
                                image_url=image_url,
                                verdict="NON_SEED_IMAGE",
                                rejection_reason="Human face / portrait detected instead of seeds",
                                disclaimer_text=disclaimer_text,
                                unavailable_lab_measurements=unavailable_lab_measurements,
                            )
            except Exception as face_err:
                logger.debug("Face cascade check skipped: %s", face_err)

        # 3. Clean background polarity detection & thresholding
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)

        bh = max(10, h // 20)
        bw_border = max(10, w // 20)
        corners = [
            gray[:bh, :bw_border],
            gray[:bh, -bw_border:],
            gray[-bh:, :bw_border],
            gray[-bh:, -bw_border:]
        ]
        corner_means = [float(np.mean(c)) for c in corners]
        bg_val = float(np.mean(corner_means))
        bg_spread = float(np.max(corner_means) - np.min(corner_means))

        # Check image brightness, glare, and dynamic range
        gray_range = float(np.ptp(blurred))
        mean_brightness = float(np.mean(gray))
        p90_brightness = float(np.percentile(gray, 90))
        p10_brightness = float(np.percentile(gray, 10))
        overexposed_ratio = float(np.mean(gray >= 250))
        underexposed_ratio = float(np.mean(gray <= 15))

        if gray_range < 15.0:
            quality_assessment = {
                "is_quality_acceptable": False,
                "issues": ["Blank or uniform frame with insufficient contrast."],
                "guidance": ["Place seeds on a clean, solid background with sufficient visual contrast and even lighting."],
                "metrics": {
                    "mean_brightness": round(mean_brightness, 1),
                    "sharpness_laplacian": 0.0,
                    "max_gradient": 0.0,
                    "overexposed_ratio": round(overexposed_ratio, 3),
                    "underexposed_ratio": round(underexposed_ratio, 3),
                    "seed_count": 0,
                    "unrelated_count": 0,
                }
            }
            return cls._build_rejected_response(
                seed_crop_type=seed_crop_type,
                image_url=image_url,
                verdict="UNASSESSED",
                rejection_reason="Blank or uniform image with 0 detectable seed contours",
                disclaimer_text=disclaimer_text,
                unavailable_lab_measurements=unavailable_lab_measurements,
                quality_assessment=quality_assessment,
            )

        # ----------------------------------------------------
        # STEP 3A: PRE-CHECK FOR NON-SEED SCENES (LANDSCAPES, BUILDINGS, FOLIAGE)
        # ----------------------------------------------------
        border_strip = max(10, min(h, w) // 12)
        border_mask = np.zeros((h, w), dtype=np.uint8)
        border_mask[:border_strip, :] = 255
        border_mask[-border_strip:, :] = 255
        border_mask[:, :border_strip] = 255
        border_mask[:, -border_strip:] = 255

        border_gray = gray[border_mask == 255]
        border_hsv = hsv[border_mask == 255]
        border_std = float(np.std(border_gray))
        border_p90_p10 = float(np.percentile(border_gray, 90) - np.percentile(border_gray, 10))
        border_sat_mean = float(np.mean(border_hsv[:, 1]))

        # Fraction of pixels with saturated green/cyan/blue hues typical of foliage, grass, sky, or water scenes
        green_blue_scene_ratio = float(
            np.mean((hsv[:, :, 0] >= 35) & (hsv[:, :, 0] <= 135) & (hsv[:, :, 1] > 45))
        )

        center_val = float(np.mean(gray[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4]))
        thresh_flag = cv2.THRESH_BINARY_INV if bg_val > center_val else cv2.THRESH_BINARY
        thresh_val, binary = cv2.threshold(blurred, 0, 255, thresh_flag + cv2.THRESH_OTSU)
        if bg_val > 135 and border_std < 25.0 and thresh_val < bg_val - 45:
            _, binary_bg = cv2.threshold(blurred, int(bg_val - 38), 255, cv2.THRESH_BINARY_INV)
            binary = cv2.bitwise_or(binary, binary_bg)
        fg_ratio = float(np.count_nonzero(binary)) / total_image_area

        if (
            bg_spread > 90.0
            or border_p90_p10 > 105.0
            or border_std > 44.0
            or (green_blue_scene_ratio > 0.35 and border_sat_mean > 50.0)
            or (fg_ratio > 0.88 and (border_std > 30.0 or green_blue_scene_ratio > 0.20))
        ):
            return cls._build_rejected_response(
                seed_crop_type=seed_crop_type,
                image_url=image_url,
                verdict="NON_SEED_IMAGE",
                rejection_reason="Non-uniform scene, landscape, building, or foliage background detected",
                disclaimer_text=disclaimer_text,
                unavailable_lab_measurements=unavailable_lab_measurements,
            )

        # ----------------------------------------------------
        # STEP 3B: SHARPNESS / BLUR CHECK (Requirement 10: Blurry -> INCONCLUSIVE)
        # ----------------------------------------------------
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        lap_var = float(laplacian.var())
        gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        grad_max = float(np.max(np.hypot(gx, gy)))

        fg_mask = binary > 0
        if np.count_nonzero(fg_mask) > 100:
            effective_lap_var = float(laplacian[fg_mask].var())
        else:
            effective_lap_var = lap_var

        is_blurry = (
            (effective_lap_var < 18.0 and grad_max < 220.0)
            or (lap_var < 8.0 and grad_max < 200.0)
            or grad_max < 80.0
            or effective_lap_var < 4.0
        )

        if is_blurry:
            quality_assessment = {
                "is_quality_acceptable": False,
                "issues": [f"Image is out of focus or blurry (Laplacian variance: {effective_lap_var:.1f})."],
                "guidance": ["Hold camera steady: Tap screen to focus on the seed before capturing."],
                "metrics": {
                    "mean_brightness": round(mean_brightness, 1),
                    "sharpness_laplacian": round(effective_lap_var, 1),
                    "max_gradient": round(grad_max, 1),
                    "overexposed_ratio": round(overexposed_ratio, 3),
                    "underexposed_ratio": round(underexposed_ratio, 3),
                    "seed_count": 0,
                    "unrelated_count": 0,
                }
            }
            return cls._build_blurry_or_ambiguous_response(
                seed_crop_type=seed_crop_type,
                image_url=image_url,
                reason_detail=f"low focus sharpness (Laplacian variance={lap_var:.1f}, fg variance={effective_lap_var:.1f}, max edge gradient={grad_max:.1f})",
                lap_var=effective_lap_var,
                disclaimer_text=disclaimer_text,
                unavailable_lab_measurements=unavailable_lab_measurements,
                quality_assessment=quality_assessment,
            )

        # ----------------------------------------------------
        # STEP 4: EXTRACT EXTERNAL CONTOURS & SEPARATE SEED CANDIDATES FROM UNRELATED OBJECTS
        # ----------------------------------------------------
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, k_close, iterations=2)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, k_open, iterations=1)

        contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        min_seed_area = max(80.0, total_image_area * 0.0003)
        max_seed_area = total_image_area * 0.45

        candidate_seed_contours = []
        unrelated_contours = []

        for c in contours:
            area = float(cv2.contourArea(c))
            if area < min_seed_area:
                continue

            perimeter = float(cv2.arcLength(c, True))
            if perimeter <= 0:
                continue

            bx, by, bw_b, bh_b = cv2.boundingRect(c)
            circularity = float((4.0 * np.pi * area) / (perimeter * perimeter))
            hull = cv2.convexHull(c)
            hull_area = float(cv2.contourArea(hull))
            solidity = area / hull_area if hull_area > 0 else 1.0

            (_, _), (rw, rh), _ = cv2.minAreaRect(c)
            short_side = max(1.0, min(rw, rh))
            long_side = max(rw, rh)
            aspect_ratio = float(long_side / short_side)
            rect_extent = float(area / max(1.0, rw * rh))
            approx = cv2.approxPolyDP(c, 0.03 * perimeter, True)

            is_oversized = (
                area > max_seed_area
                or bw_b > w * 0.98
                or bh_b > h * 0.98
            )
            is_non_seed_shape = (
                solidity < 0.42
                or circularity < 0.12
                or aspect_ratio > 6.0
                or (rect_extent > 0.88 and area > total_image_area * 0.0025)
                or (len(approx) == 4 and rect_extent > 0.85 and area > total_image_area * 0.002)
            )

            if is_oversized or is_non_seed_shape:
                unrelated_contours.append(c)
            else:
                candidate_seed_contours.append(c)

        # Check for relative size outliers when multiple objects are present (e.g., coin or cap among seeds)
        if len(candidate_seed_contours) >= 3:
            sorted_areas = sorted([float(cv2.contourArea(c)) for c in candidate_seed_contours])
            med_seed_area = float(np.median(sorted_areas[:-1]))
            filtered_candidates = []
            for c in candidate_seed_contours:
                c_area = float(cv2.contourArea(c))
                if c_area > max(med_seed_area * 5.0, total_image_area * 0.025):
                    unrelated_contours.append(c)
                else:
                    filtered_candidates.append(c)
            candidate_seed_contours = filtered_candidates

        # Sort valid seed contours from left-to-right (and top-to-bottom) for consistent numbering
        valid_seed_contours = sorted(
            candidate_seed_contours,
            key=lambda cnt: (cv2.boundingRect(cnt)[1] // 100) * 10000 + cv2.boundingRect(cnt)[0]
        )[:25]

        unrelated_count = len(unrelated_contours)
        total_unrelated_area = float(sum(cv2.contourArea(c) for c in unrelated_contours))
        total_seed_area = float(sum(cv2.contourArea(c) for c in valid_seed_contours))

        # If only unrelated non-seed objects are present and no valid seeds are detected
        if len(valid_seed_contours) == 0 and unrelated_count > 0:
            quality_assessment = {
                "is_quality_acceptable": False,
                "issues": [f"Detected {unrelated_count} non-seed/foreign object(s) with no valid seeds."],
                "guidance": ["Place one seed against a plain background: Remove foreign objects, coins, or clutter."],
                "metrics": {
                    "mean_brightness": round(mean_brightness, 1),
                    "sharpness_laplacian": round(effective_lap_var, 1),
                    "max_gradient": round(grad_max, 1),
                    "overexposed_ratio": round(overexposed_ratio, 3),
                    "underexposed_ratio": round(underexposed_ratio, 3),
                    "seed_count": 0,
                    "unrelated_count": unrelated_count,
                }
            }
            return cls._build_rejected_response(
                seed_crop_type=seed_crop_type,
                image_url=image_url,
                verdict="NON_SEED_IMAGE",
                rejection_reason=f"Detected {unrelated_count} non-seed / unrelated object(s) and no suitable seed sample",
                disclaimer_text=disclaimer_text,
                unavailable_lab_measurements=unavailable_lab_measurements,
                quality_assessment=quality_assessment,
            )

        # If 0 objects of any kind were segmented
        if len(valid_seed_contours) == 0:
            quality_assessment = {
                "is_quality_acceptable": False,
                "issues": ["No seed contours could be segmented from the background."],
                "guidance": ["Place seed on a contrasting background with adequate lighting."],
                "metrics": {
                    "mean_brightness": round(mean_brightness, 1),
                    "sharpness_laplacian": round(effective_lap_var, 1),
                    "max_gradient": round(grad_max, 1),
                    "overexposed_ratio": round(overexposed_ratio, 3),
                    "underexposed_ratio": round(underexposed_ratio, 3),
                    "seed_count": 0,
                    "unrelated_count": 0,
                }
            }
            return cls._build_rejected_response(
                seed_crop_type=seed_crop_type,
                image_url=image_url,
                verdict="UNASSESSED",
                rejection_reason="No seed contours could be segmented from the background",
                disclaimer_text=disclaimer_text,
                unavailable_lab_measurements=unavailable_lab_measurements,
                quality_assessment=quality_assessment,
            )

        is_mixed_image = unrelated_count > 0
        is_valid_seed_image = not is_mixed_image

        # Annotate any unrelated objects in orange/amber on the image so mixed-object scans are visually clear
        for u_idx, u_cnt in enumerate(unrelated_contours, start=1):
            ux, uy, uw, uh = cv2.boundingRect(u_cnt)
            u_color = (0, 140, 255)  # Orange in BGR
            cv2.rectangle(annotated_img, (ux, uy), (ux + uw, uy + uh), u_color, 2)
            u_label = f"UNRELATED OBJ #{u_idx}"
            (utw, uth), _ = cv2.getTextSize(u_label, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
            uy1 = max(0, uy - uth - 7)
            uy2 = max(uth + 7, uy)
            ux2 = min(w, ux + utw + 8)
            cv2.rectangle(annotated_img, (ux, uy1), (ux2, uy2), (0, 110, 230), -1)
            cv2.putText(
                annotated_img,
                u_label,
                (ux + 4, uy2 - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        profile = cls.VARIETY_PROFILES.get(seed_crop_type, cls.VARIETY_PROFILES["General Seed"])
        ar_min, ar_max = profile["aspect_ratio_range"]
        t_min, t_max = profile["target_hue"]

        ref_comparison = cls.REFERENCE_GUIDES.get(seed_crop_type, cls.REFERENCE_GUIDES["General Seed"])
        fake_profile = cls.CROP_FAKE_ADULTERATION_PROFILES.get(seed_crop_type, cls.CROP_FAKE_ADULTERATION_PROFILES["General Seed"])
        nutr_profile = cls.CROP_NUTRITIONAL_PROFILES.get(seed_crop_type, cls.CROP_NUTRITIONAL_PROFILES["General Seed"])

        defects_list: List[str] = []
        individual_seeds: List[Dict[str, Any]] = []
        real_seeds_count = 0
        fake_seeds_count = 0

        aspect_ratios: List[float] = []
        circularities: List[float] = []
        solidities: List[float] = []
        mean_hues: List[float] = []
        mean_vals: List[float] = []
        texture_variances: List[float] = []

        broken_count = 0
        wrinkled_count = 0
        discolored_count = 0
        dim_outlier_count = 0

        # Pre-pass: measure color distribution across candidate contours
        temp_hues = []
        temp_vals = []
        for cnt in valid_seed_contours:
            c_mask = np.zeros(gray.shape, dtype=np.uint8)
            cv2.drawContours(c_mask, [cnt], -1, 255, -1)
            mean_c = cv2.mean(hsv, mask=c_mask)
            temp_hues.append(mean_c[0])
            temp_vals.append(mean_c[2])

        lot_med_hue = float(np.median(temp_hues)) if temp_hues else 25.0
        lot_mean_val = float(np.mean(temp_vals)) if temp_vals else 100.0

        ml_clf = get_trained_ml_classifier()

        # 5. Analyze and annotate each segmented seed candidate particle
        for idx, cnt in enumerate(valid_seed_contours, start=1):
            x, y, bw, bh = cv2.boundingRect(cnt)
            area = cv2.contourArea(cnt)
            perimeter = cv2.arcLength(cnt, True)
            if perimeter == 0:
                continue

            circularity = float((4 * np.pi * area) / (perimeter * perimeter))
            circularities.append(circularity)

            rect = cv2.minAreaRect(cnt)
            (_, _), (rw, rh), _ = rect
            short_side = max(1.0, min(rw, rh))
            long_side = max(rw, rh)
            aspect_ratio = float(long_side / short_side)
            aspect_ratios.append(aspect_ratio)

            hull = cv2.convexHull(cnt)
            hull_area = cv2.contourArea(hull)
            solidity = float(area) / hull_area if hull_area > 0 else 1.0
            solidities.append(solidity)

            # Optional auxiliary ML shape classification (experimental UCI wheat geometry reference only)
            ml_variety_name = None
            ml_variety_conf = None
            if ml_clf is not None:
                try:
                    scale_factor = 5.5 / max(1.0, long_side)
                    norm_area = max(5.0, area * (scale_factor ** 2))
                    norm_perim = max(5.0, perimeter * scale_factor)
                    norm_compactness = circularity
                    norm_len = long_side * scale_factor
                    norm_wid = short_side * scale_factor
                    norm_asym = float(aspect_ratio * 1.5)
                    norm_groove = float(norm_len * 0.85)

                    feat_vec = np.array([[norm_area, norm_perim, norm_compactness, norm_len, norm_wid, norm_asym, norm_groove]], dtype=np.float64)
                    pred_class = int(ml_clf.predict(feat_vec)[0])
                    pred_probs = ml_clf.predict_proba(feat_vec)[0]
                    ml_variety_conf = round(float(np.max(pred_probs)) * 100.0, 1)
                    variety_map = {1: "UCI-Kama-Geometry", 2: "UCI-Rosa-Geometry", 3: "UCI-Canadian-Geometry"}
                    ml_variety_name = variety_map.get(pred_class, f"Class-{pred_class}")
                except Exception as ml_err:
                    logger.debug("ML single-seed inference error: %s", ml_err)

            mask = np.zeros(gray.shape, dtype=np.uint8)
            cv2.drawContours(mask, [cnt], -1, 255, -1)

            mean_c = cv2.mean(hsv, mask=mask)
            hue = float(mean_c[0])
            sat = float(mean_c[1])
            val = float(mean_c[2])
            mean_hues.append(hue)
            mean_vals.append(val)

            eroded_mask = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), iterations=1)
            if np.count_nonzero(eroded_mask) > 15:
                seed_lap = laplacian[eroded_mask == 255]
                tex_var = float(np.var(seed_lap))
            else:
                tex_var = 45.0
            texture_variances.append(tex_var)

            # ----------------------------------------------------
            # PER-PARTICLE 2D VISUAL CONFORMITY SCREENING
            # (Evaluates observable 2D anomalies only; does NOT establish authenticity)
            # ----------------------------------------------------
            is_chipped = solidity < (profile["min_solidity"] - 0.04)
            is_wrinkled = (tex_var > 950.0 and solidity < 0.80) or (circularity < profile["min_circularity"] - 0.15 and solidity < 0.73)

            is_crop_color_mismatch = (
                seed_crop_type != "General Seed"
                and sat > 50
                and (hue < max(0, t_min - 5) or hue > t_max + 10)
            )
            is_discolored = (
                is_crop_color_mismatch
                or (val < 25 and lot_mean_val > 70)
                or (abs(hue - lot_med_hue) > 35 and sat > 50)
            )

            if seed_crop_type == "Rice":
                is_dim_outlier = (aspect_ratio < 1.25) or (aspect_ratio > 4.8)
            else:
                is_dim_outlier = (aspect_ratio < ar_min * 0.75) or (aspect_ratio > ar_max * 1.30)

            if is_chipped:
                is_visually_conforming = False
                defect_label = "Irregular Contour / Possible Chipping (Visual)"
                short_label = "Contour"
                broken_count += 1
            elif is_discolored:
                is_visually_conforming = False
                defect_label = "Surface Color Deviation (Visual)"
                short_label = "Color"
                discolored_count += 1
            elif is_wrinkled:
                is_visually_conforming = False
                defect_label = "Surface Texture / Shape Irregularity (Visual)"
                short_label = "Surface"
                wrinkled_count += 1
            elif is_dim_outlier:
                is_visually_conforming = False
                defect_label = f"Aspect Ratio Outside Baseline ({aspect_ratio:.1f})"
                short_label = "Ratio"
                dim_outlier_count += 1
            else:
                is_visually_conforming = True
                defect_label = "Visually Conforming Contour (Authenticity Unverified)"
                short_label = "Conforming"

            # Heuristic 2D contour solidity score (not a calibrated authenticity probability)
            seed_score = round(min(99.0, max(50.0, solidity * 100.0)), 1)

            if is_visually_conforming:
                real_seeds_count += 1
                box_color = (40, 210, 50)    # Green in BGR (visually conforming)
                badge_bg = (30, 180, 40)
                badge_text = f"#{idx} CONFORMING"
                particle_verdict = "CONFORMING"
            else:
                fake_seeds_count += 1
                box_color = (40, 40, 240)    # Red in BGR (visually flagged)
                badge_bg = (30, 30, 220)
                badge_text = f"#{idx} FLAGGED ({short_label})"
                particle_verdict = "FLAGGED"

            individual_seeds.append({
                "id": idx,
                "verdict": particle_verdict,
                "is_genuine": bool(is_visually_conforming),
                "defect_type": defect_label,
                "confidence": seed_score,
                "aspect_ratio": round(aspect_ratio, 2),
                "solidity": round(solidity, 2),
                "circularity": round(circularity, 2),
                "bounding_box": [int(x), int(y), int(bw), int(bh)],
                "color": "green" if is_visually_conforming else "red",
                "ml_variety": ml_variety_name,
                "ml_confidence": ml_variety_conf,
                "score_note": "Uncalibrated 2D contour solidity index; not an authenticity probability."
            })

            # ----------------------------------------------------
            # VISUAL ANNOTATION ON IMAGE
            # ----------------------------------------------------
            cv2.rectangle(annotated_img, (x, y), (x + bw, y + bh), box_color, 2)

            corner_len = min(12, bw // 3, bh // 3)
            if corner_len > 3:
                cv2.line(annotated_img, (x, y), (x + corner_len, y), box_color, 3)
                cv2.line(annotated_img, (x, y), (x, y + corner_len), box_color, 3)
                cv2.line(annotated_img, (x + bw, y + bh), (x + bw - corner_len, y + bh), box_color, 3)
                cv2.line(annotated_img, (x + bw, y + bh), (x + bw, y + bh - corner_len), box_color, 3)

            font_scale = 0.42
            font_thick = 1
            (tw, th), _ = cv2.getTextSize(badge_text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thick)

            badge_y1 = max(0, y - th - 7)
            badge_y2 = max(th + 7, y)
            badge_x2 = min(w, x + tw + 8)

            cv2.rectangle(annotated_img, (x, badge_y1), (badge_x2, badge_y2), badge_bg, -1)
            cv2.putText(
                annotated_img,
                badge_text,
                (x + 4, badge_y2 - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                font_scale,
                (255, 255, 255),
                font_thick,
                cv2.LINE_AA
            )

        total_seeds = len(individual_seeds)

        if total_seeds == 0:
            return cls._build_rejected_response(
                seed_crop_type=seed_crop_type,
                image_url=image_url,
                verdict="UNASSESSED",
                rejection_reason="No valid seed contours remained after filtering",
                disclaimer_text=disclaimer_text,
                unavailable_lab_measurements=unavailable_lab_measurements,
            )

        # ----------------------------------------------------
        # TOP SUMMARY BANNER ON ANNOTATED IMAGE
        # ----------------------------------------------------
        banner_h = 44
        banner = np.zeros((banner_h, w, 3), dtype=np.uint8)
        cv2.rectangle(banner, (0, 0), (w, banner_h), (22, 18, 14), -1)

        purity_score = round((real_seeds_count / float(total_seeds)) * 100.0, 1)
        if is_mixed_image:
            summary_txt = (
                f"MIXED IMAGE (INCONCLUSIVE): {total_seeds} SEED(S) | "
                f"{unrelated_count} UNRELATED OBJECT(S)"
            )
        else:
            summary_txt = (
                f"VISUAL SCREENING: {real_seeds_count} CONFORMING (GREEN) | "
                f"{fake_seeds_count} FLAGGED (RED) | CONFORMITY: {purity_score}%"
            )
        cv2.putText(banner, summary_txt, (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (255, 255, 255), 1, cv2.LINE_AA)

        cv2.circle(banner, (w - 85, 22), 6, (30, 200, 40), -1)
        cv2.putText(banner, "CONF", (w - 75, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (30, 200, 40), 1, cv2.LINE_AA)
        cv2.circle(banner, (w - 38, 22), 6, (40, 40, 240), -1)
        cv2.putText(banner, "FLAG", (w - 28, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (40, 40, 240), 1, cv2.LINE_AA)

        final_annotated_img = np.vstack([banner, annotated_img])

        # ----------------------------------------------------
        # SAVE ANNOTATED IMAGE & GENERATE BASE64
        # ----------------------------------------------------
        base_dir = os.path.dirname(image_path)
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        annotated_filename = f"{base_name}_annotated.jpg"
        annotated_path = os.path.join(base_dir, annotated_filename)

        cv2.imwrite(annotated_path, final_annotated_img, [cv2.IMWRITE_JPEG_QUALITY, 92])

        _, buf = cv2.imencode('.jpg', final_annotated_img, [cv2.IMWRITE_JPEG_QUALITY, 88])
        annotated_base64 = f"data:image/jpeg;base64,{base64.b64encode(buf).decode('utf-8')}"

        if image_url:
            annotated_url = image_url.rsplit('/', 1)[0] + '/' + annotated_filename
        else:
            annotated_url = f"/uploads/seeds/{annotated_filename}"

        # Observed 2D morphological averages
        avg_ar = float(np.mean(aspect_ratios)) if aspect_ratios else 1.0
        avg_circ = float(np.mean(circularities)) if circularities else 0.5
        avg_sol = float(np.mean(solidities)) if solidities else 0.9
        avg_hue = float(np.mean(mean_hues)) if mean_hues else 25.0
        avg_tex = float(np.mean(texture_variances)) if texture_variances else 100.0

        # Biological viability cannot be established from a 2D image; set placeholder to 0.0
        viability = 0.0

        # Heuristic image segmentation & contour solidity index (explicitly NOT an authenticity probability)
        confidence = round(min(95.0, max(50.0, avg_sol * 100.0)), 1)

        if is_mixed_image:
            defects_list.append(
                f"{unrelated_count} unrelated non-seed object(s) detected in frame alongside {total_seeds} seed candidate(s) "
                "(marked ORANGE on image; remove unrelated objects for reliable screening)"
            )

        # Build consistent visual anomaly summary matching every flagged particle category
        if broken_count > 0:
            defects_list.append(
                f"{broken_count} of {total_seeds} particle(s) flagged for irregular contour / low solidity (marked RED on image)"
            )
        if discolored_count > 0:
            defects_list.append(
                f"{discolored_count} of {total_seeds} particle(s) flagged for surface color deviation (marked RED on image)"
            )
        if wrinkled_count > 0:
            defects_list.append(
                f"{wrinkled_count} of {total_seeds} particle(s) flagged for surface texture / shape irregularity (marked RED on image)"
            )
        if dim_outlier_count > 0:
            defects_list.append(
                f"{dim_outlier_count} of {total_seeds} particle(s) flagged for aspect ratio outside {seed_crop_type} baseline (marked RED on image)"
            )

        if not defects_list:
            defects_list.append(
                f"No 2D contour, aspect-ratio, color, or surface-texture anomalies flagged across {total_seeds} segmented particle(s) "
                "(all marked GREEN; authenticity and viability remain unverified)"
            )

        # ----------------------------------------------------
        # OVERALL LOT VERDICT: EXPLICIT INCONCLUSIVE VISUAL SCREENING
        # ----------------------------------------------------
        verdict = "INCONCLUSIVE"
        is_genuine = None

        if is_mixed_image:
            status = (
                f"INCONCLUSIVE - Mixed Image: {total_seeds} Seed Candidate(s) and "
                f"{unrelated_count} Unrelated Object(s) Detected"
            )
            recs = (
                f"Visual screening detected {unrelated_count} unrelated non-seed object(s) alongside {total_seeds} seed candidate(s). "
                "Because foreign/unrelated objects are present in the frame, whole-image physical-condition classification was skipped "
                "and sample screening is inconclusive. Remove all non-seed objects, place only separated seeds on a plain high-contrast "
                "background, and re-upload."
            )
        elif fake_seeds_count == 0:
            status = (
                f"INCONCLUSIVE - Visual Screening Only "
                f"({real_seeds_count}/{total_seeds} Visually Conforming; Authenticity Unverified)"
            )
            recs = (
                f"Visual screening segmented {total_seeds} particle(s): all {real_seeds_count} conformed to baseline 2D contour, "
                f"aspect-ratio, color, and surface-texture ranges for {seed_crop_type} (0 visually flagged). "
                "Because a 2D image cannot verify genetic identity, chemical treatment, or biological germination viability, "
                "seed authenticity is inconclusive. Submit a representative sample to an accredited ISTA seed testing laboratory "
                "for physical purity and germination certification before sowing."
            )
        else:
            status = (
                f"INCONCLUSIVE - Visual Screening Only "
                f"({fake_seeds_count}/{total_seeds} Visually Flagged; Authenticity Unverified)"
            )
            recs = (
                f"Visual screening segmented {total_seeds} particle(s): {real_seeds_count} conformed to baseline 2D appearance "
                f"(marked GREEN) and {fake_seeds_count} were flagged for visual anomalies (marked RED). "
                "Visual anomalies may reflect mechanical damage, natural variation, lighting/segmentation artifacts, or foreign material, "
                "but a 2D photograph cannot establish counterfeit origin, chemical/plastic composition, or seed viability. "
                "Inspect flagged particles physically and use an accredited seed laboratory for official purity and germination testing."
            )

        # Strictly observational symptoms list matching exact counts
        symptoms_detected = [
            f"Observed Particle Segmentation: {total_seeds} seed candidate contour(s) segmented ({real_seeds_count} visually conforming [GREEN], {fake_seeds_count} visually flagged [RED]).",
            f"Observed 2D Geometry: Mean aspect ratio {avg_ar:.2f} (baseline {ar_min}-{ar_max} for {seed_crop_type}), mean solidity {avg_sol:.2f}, mean circularity {avg_circ:.2f}.",
            f"Observed Surface Color & Texture: Mean HSV hue {avg_hue:.1f} and interior Laplacian texture variance {avg_tex:.1f} under uncalibrated illumination."
        ]

        if is_mixed_image:
            symptoms_detected.insert(
                0,
                f"Observed Mixed Objects: {unrelated_count} unrelated non-seed object(s) detected alongside {total_seeds} seed candidate(s); whole-image condition classification skipped."
            )

        if broken_count > 0:
            symptoms_detected.append(
                f"Observed Contour Irregularity: {broken_count} of {total_seeds} particle(s) exhibited contour solidity below {profile['min_solidity'] - 0.04:.2f}."
            )
        if discolored_count > 0:
            symptoms_detected.append(
                f"Observed Color Deviation: {discolored_count} of {total_seeds} particle(s) deviated from baseline crop hue or sample brightness."
            )
        if wrinkled_count > 0:
            symptoms_detected.append(
                f"Observed Surface/Shape Irregularity: {wrinkled_count} of {total_seeds} particle(s) exhibited elevated interior texture variance or low circularity."
            )
        if dim_outlier_count > 0:
            symptoms_detected.append(
                f"Observed Aspect-Ratio Deviation: {dim_outlier_count} of {total_seeds} particle(s) fell outside the baseline aspect-ratio bounds."
            )

        symptoms_detected.append(
            "Unavailable Laboratory Measurements: Genetic authenticity, synthetic/chemical composition, nutritional content, and biological germination viability cannot be determined from a 2D image."
        )

        morphology_data = {
            "detected_seeds_count": total_seeds,
            "real_seeds_count": real_seeds_count,
            "fake_seeds_count": fake_seeds_count,
            "unrelated_objects_count": unrelated_count,
            "average_aspect_ratio": round(avg_ar, 2),
            "average_circularity": round(avg_circ, 2),
            "average_solidity": round(avg_sol, 2),
            "average_surface_hue": round(avg_hue, 1),
            "texture_roughness_variance": round(avg_tex, 1),
            "broken_particles_count": broken_count,
            "wrinkled_particles_count": wrinkled_count,
            "color_outliers_count": discolored_count,
            "dimension_outliers_count": dim_outlier_count,
            "variety_baseline": f"{seed_crop_type} (aspect ratio {ar_min}-{ar_max})",
            "verdict": verdict,
            "is_genuine": is_genuine,
            "is_valid_seed_image": is_valid_seed_image,
            "is_mixed_image": is_mixed_image,
            "image_suitability": "MIXED_SEED_AND_UNRELATED" if is_mixed_image else "VALID_SEED_IMAGE",
            "observed_visual_features": {
                "segmented_particle_count": total_seeds,
                "visually_conforming_count": real_seeds_count,
                "visually_flagged_count": fake_seeds_count,
                "unrelated_objects_count": unrelated_count,
                "average_aspect_ratio": round(avg_ar, 2),
                "average_circularity": round(avg_circ, 2),
                "average_solidity": round(avg_sol, 2),
                "average_surface_hue": round(avg_hue, 1),
                "texture_roughness_variance": round(avg_tex, 1),
                "flagged_anomaly_breakdown": {
                    "irregular_contour_count": broken_count,
                    "color_deviation_count": discolored_count,
                    "surface_texture_irregularity_count": wrinkled_count,
                    "aspect_ratio_outlier_count": dim_outlier_count
                }
            },
            "model_predictions": {
                "authenticity_verdict": verdict,
                "authenticity_model_note": (
                    "No calibrated authenticity classifier is available; 2D contour and color rules "
                    "cannot establish whether seeds are genuine or counterfeit."
                ),
                "auxiliary_geometry_classifier": {
                    "algorithm": "GradientBoostingClassifier (UCI Wheat Kernel Geometry Reference)",
                    "loaded": bool(ml_clf is not None),
                    "limitation": "Auxiliary 2D geometry projection only; pixel-to-mm scale is uncalibrated without a physical reference marker."
                }
            },
            "estimates": {
                "optical_conformity_ratio_percent": purity_score,
                "optical_conformity_note": (
                    "Percentage of segmented 2D contours meeting baseline visual thresholds (mapped to physical_purity_score "
                    "for API compatibility; not gravimetric ISTA physical purity by weight)."
                ),
                "heuristic_contour_solidity_score": confidence,
                "confidence_score_note": (
                    "Uncalibrated heuristic 2D contour solidity score (mapped to confidence_score for API compatibility; "
                    "NOT a calibrated probability of seed authenticity)."
                )
            },
            "unavailable_laboratory_measurements": unavailable_lab_measurements
        }

        # ----------------------------------------------------
        # STEP 5: CAMERA IMAGE QUALITY ASSESSMENT & USER GUIDANCE
        # ----------------------------------------------------
        quality_issues: List[str] = []
        quality_guidance: List[str] = []

        # Underexposure / Darkness Check
        if mean_brightness < 45.0 or p90_brightness < 60.0:
            quality_issues.append(f"Image is underexposed or in heavy shadow (mean brightness: {mean_brightness:.1f}).")
            quality_guidance.append("Improve lighting: The photo is too dark or in heavy shadow. Turn on room lighting or use natural daylight.")
        elif mean_brightness < 80.0:
            quality_guidance.append("Lighting note: Image is somewhat dim. Better illumination improves detection accuracy.")

        # Overexposure / Harsh Glare Check
        if mean_brightness > 235.0 or overexposed_ratio > 0.18:
            quality_issues.append(f"Image is overexposed with harsh glare ({overexposed_ratio*100:.1f}% washed out).")
            quality_guidance.append("Reduce glare: The image is washed out by harsh lighting or direct flash glare. Avoid direct reflections on the seed coat.")

        # Framing & Seed Distance Checks
        if total_seeds > 0:
            min_dim = min(individual_seeds[0]["bounding_box"][2], individual_seeds[0]["bounding_box"][3])
            primary_box = individual_seeds[0]["bounding_box"]
            bx, by, bw_p, bh_p = primary_box
            if min_dim < 35:
                quality_issues.append(f"Primary seed particle is small ({min_dim}px wide).")
                quality_guidance.append("Move closer: The seed is too small in the frame. Bring the phone camera closer so the seed fills 20% to 50% of the frame.")

            if bx <= 2 or by <= 2 or (bx + bw_p) >= (w - 2) or (by + bh_p) >= (h - 2):
                quality_guidance.append("Center the seed: The seed touches or is near the edge of the photo. Place the seed toward the center of the frame.")

        # Background clutter / mixed objects
        if is_mixed_image:
            quality_issues.append(f"Cluttered background: {unrelated_count} unrelated non-seed object(s) detected.")
            quality_guidance.append("Place one seed against a plain background: Remove foreign objects, non-seed items, or textured surfaces.")

        if not quality_guidance:
            quality_guidance.append("Image capture quality is optimal: clear focus, balanced illumination, and proper framing.")

        is_quality_acceptable = len(quality_issues) == 0

        quality_assessment = {
            "is_quality_acceptable": is_quality_acceptable,
            "issues": quality_issues,
            "guidance": quality_guidance,
            "metrics": {
                "mean_brightness": round(mean_brightness, 1),
                "sharpness_laplacian": round(effective_lap_var, 1),
                "max_gradient": round(grad_max, 1),
                "overexposed_ratio": round(overexposed_ratio, 3),
                "underexposed_ratio": round(underexposed_ratio, 3),
                "seed_count": total_seeds,
                "unrelated_count": unrelated_count,
            }
        }

        morphology_data["quality_assessment"] = quality_assessment

        return {
            "seed_crop_type": seed_crop_type,
            "authenticity_status": status,
            "verdict": verdict,
            "is_genuine": is_genuine,
            "is_valid_seed_image": is_valid_seed_image,
            "is_mixed_image": is_mixed_image,
            "unrelated_objects_count": unrelated_count,
            "confidence_score": confidence,
            "physical_purity_score": purity_score,
            "viability_index": viability,
            "viability_metric_type": "Unavailable from 2D image (0.0 placeholder for schema compatibility; requires accredited ISTA germination or Tetrazolium testing)",
            "is_laboratory_certified": False,
            "laboratory_testing_required": "Accredited wet-lab germination testing (ISTA Chapter 5) or Tetrazolium test (ISTA Chapter 6) required for official seed lot certification.",
            "real_seeds_count": real_seeds_count,
            "fake_seeds_count": fake_seeds_count,
            "total_seeds_count": total_seeds,
            "individual_seeds": individual_seeds,
            "annotated_image_url": annotated_url,
            "annotated_image_base64": annotated_base64,
            "reference_comparison": ref_comparison,
            "symptoms_detected": symptoms_detected,
            "fake_components": fake_profile,
            "nutritional_profile": nutr_profile,
            "defects_detected": defects_list,
            "morphological_features": morphology_data,
            "quality_assessment": quality_assessment,
            "recommendations": recs,
            "disclaimer": disclaimer_text,
            "model_prediction": verdict,
            "model_confidence_score": confidence,
            "optical_seed_count": total_seeds,
            "estimated_physical_purity_percent": purity_score,
            "laboratory_certification_disclaimer": disclaimer_text
        }
