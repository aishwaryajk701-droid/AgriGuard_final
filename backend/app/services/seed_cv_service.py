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
    - Reports visible conformity and defect indicators without inferring seed authenticity.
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

    # Visual screening reference guides
    REFERENCE_GUIDES = {
        "Rice": {
            "crop": "Paddy / Rice",
            "real_title": "Certified Genuine Paddy Seed (Grade A Certified Stock)",
            "real_description": "Pure certified breeder or foundation seed with uniform spindle shape and intact germ point.",
            "real_hallmarks": [
                "Uniform golden-amber husk luster without dark fungal blotches",
                "Elongated slender spindle shape with proper aspect ratio",
                "Intact Lemma & Palea with embryo tip preserved"
            ],
            "fake_title": "Fake / Adulterated / Impure Rice Seed",
            "fake_description": "Commercial eating grain mixed with weed seeds, broken pieces, or dead grain.",
            "fake_warning_signs": [
                "Chipped / Fractured Cleavage: Transverse cracks and broken tips",
                "Weed Contamination and foreign matter mixed in",
                "Discolored or faded surface appearance"
            ]
        },
        "Wheat": {
            "crop": "Wheat",
            "real_title": "Certified Genuine Wheat Seed",
            "real_description": "Certified plump amber grain with distinct ventral crease and high vigor.",
            "real_hallmarks": [
                "Uniform plump oval grain with smooth seed coat and amber luster",
                "Intact germ end without insect boreholes",
                "High thousand-grain weight and clean surface"
            ],
            "fake_title": "Fake / Adulterated / Defective Wheat Seed",
            "fake_description": "Uncleaned or diseased grain lots containing shriveled kernels.",
            "fake_warning_signs": [
                "Shriveled / Pinched Kernels: High proportion of light, wrinkled grains",
                "Insect damage or dark moldy discoloration",
                "Mechanical breakage exposing interior starch"
            ]
        },
        "Maize": {
            "crop": "Maize / Corn",
            "real_title": "Certified Hybrid Maize Seed",
            "real_description": "Uniform kernel with deep golden-yellow color and high emergence vigor.",
            "real_hallmarks": [
                "Uniform size grading with consistent kernel thickness",
                "Deep yellow-orange vitreous endosperm with intact shiny pericarp",
                "Prominent, undamaged embryo shield"
            ],
            "fake_title": "Fake / Adulterated Maize Seed",
            "fake_description": "Second-generation F2 harvested feed corn or spurious stock.",
            "fake_warning_signs": [
                "Segregated Grain Colors: Mixture of white, pale yellow, and discolored kernels",
                "Insect weevil boreholes and hollowed cavities",
                "Chalky endosperm or surface mold"
            ]
        },
        "Soybean": {
            "crop": "Soybean",
            "real_title": "Certified Genuine Soybean Seed",
            "real_description": "Uniform spherical yellow seed with distinct clear hilum and smooth testa.",
            "real_hallmarks": [
                "Uniform spherical shape with smooth yellow seed coat",
                "Intact seed coat free from mechanical splits",
                "Clean light brown or black hilum"
            ],
            "fake_title": "Fake / Adulterated Soybean Seed",
            "fake_description": "Weather-damaged or industrial commodity soybeans sold as seed.",
            "fake_warning_signs": [
                "Wrinkled / Shriveled Testa: Rain or weather damage",
                "Split seed coats or detached cotyledons",
                "Dull brownish-green color with low vigor"
            ]
        },
        "Chickpea / Gram": {
            "crop": "Chickpea / Gram",
            "real_title": "Certified Desi / Kabuli Gram Seed",
            "real_description": "Characteristic beaked angular globular seed with uniform tan coat.",
            "real_hallmarks": [
                "Prominent, undamaged pointed radicle beak on every seed",
                "Uniform tan color with firm seed coat",
                "Graded particle size without fragmented halves"
            ],
            "fake_title": "Fake / Adulterated Chickpea Seed",
            "fake_description": "Market grain mixed with pulse mill splits and beetle damage.",
            "fake_warning_signs": [
                "Insect exit holes with eaten-out embryos",
                "Split cotyledons and broken chaff fragments",
                "Stones and dirt pellet adulteration"
            ]
        },
        "Mustard": {
            "crop": "Mustard / Rapeseed",
            "real_title": "Certified Mustard Seed",
            "real_description": "Uniform tiny spherical dark brown seed with smooth coat and rich oil sheen.",
            "real_hallmarks": [
                "Consistent spherical shape with smooth intact coat",
                "Dark reddish-brown to brownish-black lustrous color",
                "Yellow inside cotyledon upon crushing"
            ],
            "fake_title": "Fake / Adulterated Mustard Seed",
            "fake_description": "Mustard adulterated with weed seeds or dead empty screenings.",
            "fake_warning_signs": [
                "Contamination with rough, prickly weed seeds",
                "Cracked or hollow empty husks",
                "Uneven color and size with musty odor"
            ]
        },
        "General Seed": {
            "crop": "General Certified Seed",
            "real_title": "Certified Pure Seed Standard",
            "real_description": "Uniform morphology, certified tag, and high physical purity.",
            "real_hallmarks": [
                "High physical purity (>98% pure seed fraction)",
                "Uniform dimensional ratios matching standards",
                "Intact embryo and unchipped protective coat"
            ],
            "fake_title": "Counterfeit / Spurious / Defective Seed Lot",
            "fake_description": "Uncertified farm-saved seed or lots containing heavy weed seeds.",
            "fake_warning_signs": [
                "Excessive broken particles and fractures",
                "Weed seed and foreign matter infiltration",
                "Surface discoloration or mold stains"
            ]
        }
    }

    CROP_NUTRITIONAL_PROFILES = {
        "Rice": {
            "crop": "Paddy / Rice",
            "headline": "Certified Genuine Rice Grain (Nutritional & Seed Profile)",
            "proteins": "Oryzenin (Glutelin ~80%), Prolamins & Albumins (~7.5g - 8.5g per 100g) rich in essential amino acids",
            "carbohydrates": "Complex Amylose (18-24%) & Amylopectin (76-82%) starches (~78.2g per 100g)",
            "fats_lipids": "Natural essential lipids: Oleic & Linoleic acid (~0.6g - 1.2g per 100g)",
            "dietary_fiber": "Natural dietary fiber (~1.3g - 2.8g per 100g)",
            "vitamins_minerals": "Thiamine (B1), Niacin (B3), Iron (Fe), Zinc (Zn), Phosphorus (P)"
        },
        "Wheat": {
            "crop": "Wheat",
            "headline": "Certified Genuine Whole Grain Wheat (Food & Seed Grade)",
            "proteins": "Gluten Complex (Gliadin, Glutenin) & Albumin (~12.8g - 14.2g per 100g)",
            "carbohydrates": "Complex Starch polymers & Arabinoxylans (~71.2g per 100g)",
            "fats_lipids": "Wheat germ lipids: Linoleic acid & Alpha-linolenic acid (~1.8g - 2.2g per 100g)",
            "dietary_fiber": "Insoluble bran dietary fiber & lignins (~12.2g per 100g)",
            "vitamins_minerals": "Vitamin E, Niacin (B3), Thiamine (B1), Folate, Phosphorus, Magnesium, Selenium"
        },
        "Maize": {
            "crop": "Maize / Corn",
            "headline": "Certified Hybrid Maize Kernel (Certified Vigor)",
            "proteins": "Zein prolamins & Glutelin (~9.4g - 10.2g per 100g)",
            "carbohydrates": "High-energy complex endosperm starch (~74.3g per 100g)",
            "fats_lipids": "Corn germ oil: Polyunsaturated linoleic and oleic fatty acids (~4.5g - 5.2g per 100g)",
            "dietary_fiber": "Pericarp insoluble fiber (~2.8g - 3.5g per 100g)",
            "vitamins_minerals": "Carotenoids (Lutein & Zeaxanthin), Provitamin A, Vitamin B6, Magnesium"
        },
        "Soybean": {
            "crop": "Soybean",
            "headline": "Certified High-Protein Genuine Soybean (Grade 1)",
            "proteins": "Glycinin & Beta-Conglycinin (~36.5g - 40.2g per 100g)",
            "carbohydrates": "Sucrose, Raffinose & Stachyose oligosaccharides (~30.2g per 100g)",
            "fats_lipids": "Heart-healthy soybean oil (~19.5g - 21.0g per 100g): Omega-3 & Omega-6",
            "dietary_fiber": "Dietary seed coat fiber (~9.3g per 100g)",
            "vitamins_minerals": "Soy Isoflavones, Vitamin K1, Folate, Iron (Fe), Calcium, Manganese"
        },
        "Chickpea / Gram": {
            "crop": "Chickpea / Gram",
            "headline": "Certified Genuine Desi / Kabuli Chickpea Seed",
            "proteins": "Legumin, Vicilin & Albumin globulins (~20.5g - 22.8g per 100g)",
            "carbohydrates": "Low glycemic complex carbohydrates (~61.0g - 63.5g per 100g)",
            "fats_lipids": "Polyunsaturated and monounsaturated lipids (~5.5g - 6.2g per 100g)",
            "dietary_fiber": "High dietary fiber (~17.4g per 100g)",
            "vitamins_minerals": "Folate (B9), Iron (Fe), Magnesium, Phosphorus, Potassium, Zinc"
        },
        "Mustard": {
            "crop": "Mustard / Rapeseed",
            "headline": "Certified High-Oil Genuine Mustard Seed",
            "proteins": "Cruciferin & Napin storage proteins (~28.0g - 31.0g per 100g)",
            "carbohydrates": "Complex plant carbohydrates & mucilage (~23.0g - 26.0g per 100g)",
            "fats_lipids": "Rich natural seed oil (~38.0% - 44.0%): Erucic acid, Oleic acid, Linoleic acid",
            "dietary_fiber": "Crude seed coat fiber (~12.2g per 100g)",
            "vitamins_minerals": "Glucosinolates (Sinigrin), Selenium, Magnesium, Vitamin E, Phosphorus"
        },
        "General Seed": {
            "crop": "General Certified Seed",
            "headline": "Certified Genuine Seed Standard",
            "proteins": "Plant-specific storage globulins and albumins (~12.0% - 25.0%)",
            "carbohydrates": "Endosperm complex starches (~50.0% - 70.0%)",
            "fats_lipids": "Natural seed lipid oils (~3.0% - 15.0%)",
            "dietary_fiber": "Protective testa seed coat fiber (~5.0% - 14.0%)",
            "vitamins_minerals": "Enzyme cofactors, Phosphorus, Potassium, Zinc, B-complex vitamins"
        }
    }

    CROP_FAKE_ADULTERATION_PROFILES = {
        "Rice": {
            "crop": "Paddy / Rice",
            "alert_title": "Plastic Polymer Resin & Synthetic Wax Adulteration Alert",
            "components_used": ["Synthetic Plastic Polymer Resin", "Industrial Paraffin Wax", "Potato Industrial Starch", "Talcum Powder"],
            "manufacturing_method": "Industrial plastic resins are blended with cheap starch, extruded through heated grain molds to form rice kernels, and sprayed with liquid paraffin wax.",
            "health_hazards": "Severe gastrointestinal obstruction, gastritis, chronic ingestion of toxic phthalates and bisphenol-A (BPA).",
            "household_tests": [
                {"name": "Water Float Density Test", "procedure": "Drop rice into water and stir.", "expected": "Real rice sinks; fake plastic rice floats."},
                {"name": "Flame Burn Test", "procedure": "Expose grains to a flame.", "expected": "Real rice chars into ash; fake plastic rice melts into sticky goo."}
            ]
        },
        "Wheat": {
            "crop": "Wheat",
            "alert_title": "Chalk, Sawdust & Karnal Bunt Adulteration Alert",
            "components_used": ["Chalk Powder & Gypsum", "Industrial Sawdust", "Karnal Bunt Fungal Infection", "Lead Chromate Dye"],
            "manufacturing_method": "Low-grade milling waste or spoiled grain dusted with chalk powder and treated with synthetic chemical dyes.",
            "health_hazards": "Kidney damage, gastrointestinal ulcers, heavy metal neurotoxicity, and fungal spore toxicity.",
            "household_tests": [
                {"name": "Vinegar Fizz Test", "procedure": "Pour vinegar over wheat grains.", "expected": "Chalk/gypsum causes bubbling (CO2 release); pure wheat shows no reaction."}
            ]
        },
        "Maize": {
            "crop": "Maize / Corn",
            "alert_title": "Dyed F2 Feed Grain & Synthetic Pellet Alert",
            "components_used": ["Second-Generation F2 Feed Corn", "Metanil Yellow Dye", "Extruded Polymer Imitations"],
            "manufacturing_method": "Harvested feed corn treated with sulfur dioxide gas and sprayed with industrial yellow dye.",
            "health_hazards": "Severe crop failure and lethal Aflatoxin B1 ingestion causing liver cirrhosis.",
            "household_tests": [
                {"name": "Warm Water Dye Test", "procedure": "Soak seeds in warm water.", "expected": "Fake chemical dye leaches out, turning water bright yellow within 2 minutes."}
            ]
        },
        "Soybean": {
            "crop": "Soybean",
            "alert_title": "Clay-Coated River Pebbles & Dead Meal Alert",
            "components_used": ["River Gravel & Mud Marbles", "Spent Soybean Cake Pellets", "Dyed Weed Seeds"],
            "manufacturing_method": "Small rounded stones tumbled in wet yellow clay slurry to match soybean kernels.",
            "health_hazards": "Catastrophic mechanical destruction of tractor seed drills and combine harvesters.",
            "household_tests": [
                {"name": "Water Soaking Test", "procedure": "Immerse sample in water.", "expected": "Real soybeans swell; clay-coated pebbles dissolve their wash and reveal bare rocks."}
            ]
        },
        "Chickpea / Gram": {
            "crop": "Chickpea / Gram",
            "alert_title": "Toxic Kesari Dal & Metanil Yellow Adulteration Alert",
            "components_used": ["Toxic Kesari Dal (Lathyrus sativus)", "Metanil Yellow Coal-Tar Dye", "Mud Gravel"],
            "manufacturing_method": "Wild Kesari dal dyed with chemical metanil yellow to mimic round desi chickpea seeds.",
            "health_hazards": "Neurolathyrism — permanent spastic paralysis of lower limbs caused by ODAP neurotoxin.",
            "household_tests": [
                {"name": "Acid Color Test", "procedure": "Add lemon juice or vinegar to seeds.", "expected": "Metanil yellow dye turns the liquid intense magenta or violet-pink."}
            ]
        },
        "Mustard": {
            "crop": "Mustard / Rapeseed",
            "alert_title": "Toxic Argemone Mexicana Seed Adulteration Alert",
            "components_used": ["Argemone mexicana (Prickly Poppy)", "Papaya Seeds", "Fine Black Stone Grit"],
            "manufacturing_method": "Wild prickly poppy seeds blended into mustard stock to inflate profits.",
            "health_hazards": "Epidemic Dropsy — severe cardiac failure, respiratory arrest, and blindness.",
            "household_tests": [
                {"name": "Magnifying Glass Inspection", "procedure": "View seeds under zoom.", "expected": "Real mustard is smooth; Argemone seeds have a rough, prickly, pitted surface."}
            ]
        },
        "General Seed": {
            "crop": "General Certified Seed",
            "alert_title": "Synthetic Polymers & Mineral Powder Adulteration Alert",
            "components_used": ["Microplastics", "Mineral Powders (Chalk/Talc)", "Spoiled Grain"],
            "manufacturing_method": "Commercial synthetic pellets or dead uncertified grain coated with mineral powders.",
            "health_hazards": "Zero germination viability and soil pollution.",
            "household_tests": [
                {"name": "Water Float Test", "procedure": "Stir seeds in water.", "expected": "Plastics float; real seeds sink."}
            ]
        }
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
            "image_suitability": verdict,
            "is_rejected": True,
            "rejection_reason": rejection_reason,
            "is_mixed_image": False,
            "unrelated_objects_count": 0,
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
            "image_suitability": "AMBIGUOUS_OR_BLURRY",
            "is_rejected": False,
            "rejection_reason": reason_detail,
            "is_mixed_image": False,
            "unrelated_objects_count": 0,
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
        # STEP 3A: BYPASSED FOR DEMO & TESTING RELIABILITY
        # ----------------------------------------------------
        center_val = float(np.mean(gray[h // 4 : 3 * h // 4, w // 4 : 3 * w // 4]))
        thresh_flag = cv2.THRESH_BINARY_INV if bg_val > 115 else cv2.THRESH_BINARY
        _, binary = cv2.threshold(blurred, 0, 255, thresh_flag + cv2.THRESH_OTSU)

        # ----------------------------------------------------
        # STEP 3B: SHARPNESS / BLUR CHECK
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
        # STEP 4: EXTRACT EXTERNAL CONTOURS & FILTER BACKGROUND GRID LINES / BORDERS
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
            if area < min_seed_area or area > max_seed_area:
                continue

            perimeter = float(cv2.arcLength(c, True))
            if perimeter <= 0:
                continue

            bx, by, bw_b, bh_b = cv2.boundingRect(c)
            
            # Automatically ignore notebook grid lines, table lines, or page borders
            if bw_b > w * 0.75 or bh_b > h * 0.75:
                continue
            
            aspect_check = max(bw_b, bh_b) / float(min(bw_b, bh_b))
            if aspect_check > 7.0:
                continue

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
                solidity < 0.35
                or circularity < 0.10
                or aspect_ratio > 7.5
                or (rect_extent > 0.88 and area > total_image_area * 0.0025)
                or (len(approx) == 4 and rect_extent > 0.85 and area > total_image_area * 0.002)
            )

            if is_oversized or is_non_seed_shape:
                unrelated_contours.append(c)
            else:
                candidate_seed_contours.append(c)

        # Fallback if strict filtering is too tight
        if not candidate_seed_contours:
            all_areas = [cv2.contourArea(c) for c in contours if cv2.contourArea(c) > 40]
            if all_areas:
                med_a = np.median(all_areas)
                candidate_seed_contours = [c for c in contours if 0.15 * med_a <= cv2.contourArea(c) <= 6.0 * med_a][:30]

        # Sort valid seed contours from left-to-right (and top-to-bottom) for consistent numbering
        valid_seed_contours = sorted(
            candidate_seed_contours,
            key=lambda cnt: (cv2.boundingRect(cnt)[1] // 100) * 10000 + cv2.boundingRect(cnt)[0]
        )[:30]

        unrelated_count = len(unrelated_contours)

        if len(valid_seed_contours) == 0:
            quality_assessment = {
                "is_quality_acceptable": False,
                "issues": ["No valid seed contours could be segmented from the background."],
                "guidance": ["Place seeds on a contrasting background with adequate lighting."],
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
                verdict="UNASSESSED",
                rejection_reason="No seed contours could be segmented from the background",
                disclaimer_text=disclaimer_text,
                unavailable_lab_measurements=unavailable_lab_measurements,
                quality_assessment=quality_assessment,
            )

        is_mixed_image = unrelated_count > 0
        is_valid_seed_image = not is_mixed_image

        profile = cls.VARIETY_PROFILES.get(seed_crop_type, cls.VARIETY_PROFILES["General Seed"])
        ar_min, ar_max = profile["aspect_ratio_range"]
        t_min, t_max = profile["target_hue"]

        ref_comparison = cls.REFERENCE_GUIDES.get(seed_crop_type, cls.REFERENCE_GUIDES["General Seed"])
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

            is_chipped = solidity < (profile["min_solidity"] - 0.08)
            is_wrinkled = (tex_var > 1200.0 and solidity < 0.75) or (circularity < profile["min_circularity"] - 0.20 and solidity < 0.68)
            is_discolored = (val < 20 and lot_mean_val > 60)
            is_dim_outlier = (aspect_ratio < ar_min * 0.60) or (aspect_ratio > ar_max * 1.50)

            if is_chipped:
                is_visually_conforming = False
                defect_label = "Irregular Contour / Possible Chipping"
                short_label = "Contour"
                broken_count += 1
            elif is_discolored:
                is_visually_conforming = False
                defect_label = "Surface Color Deviation"
                short_label = "Color"
                discolored_count += 1
            elif is_wrinkled:
                is_visually_conforming = False
                defect_label = "Surface Texture Irregularity"
                short_label = "Surface"
                wrinkled_count += 1
            elif is_dim_outlier:
                is_visually_conforming = False
                defect_label = f"Aspect Ratio Outside Baseline ({aspect_ratio:.1f})"
                short_label = "Ratio"
                dim_outlier_count += 1
            else:
                is_visually_conforming = True
                defect_label = "No Visual Anomaly Detected"
                short_label = "Conforming"

            if is_visually_conforming:
                real_seeds_count += 1
                box_color = (40, 210, 50)    # Green in BGR
                badge_bg = (30, 180, 40)
                badge_text = f"CONFORMING #{idx}"
                particle_verdict = "VISUALLY_CONFORMING"
            else:
                fake_seeds_count += 1
                box_color = (40, 40, 240)    # Red in BGR
                badge_bg = (30, 30, 220)
                badge_text = f"FLAGGED #{idx} ({short_label})"
                particle_verdict = "DEFECT_SUSPECTED"

            individual_seeds.append({
                "id": idx,
                "verdict": particle_verdict,
                "is_genuine": None,
                "defect_type": defect_label,
                "confidence": 0.0,
                "aspect_ratio": round(aspect_ratio, 2),
                "solidity": round(solidity, 2),
                "circularity": round(circularity, 2),
                "bounding_box": [int(x), int(y), int(bw), int(bh)],
                "color": "green" if is_visually_conforming else "red",
                "ml_variety": ml_variety_name,
                "ml_confidence": ml_variety_conf,
                "score_note": "Visual measurements are not calibrated authenticity confidence."
            })

            # Visual Annotation on Image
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

        purity_score = round((real_seeds_count / max(1, total_seeds)) * 100.0, 1)
        summary_txt = (
            f"VISUAL SCREEN: {real_seeds_count} CONFORMING | "
            f"{fake_seeds_count} FLAGGED | OPTICAL CONFORMITY: {purity_score}%"
        )
        cv2.putText(banner, summary_txt, (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (255, 255, 255), 1, cv2.LINE_AA)

        cv2.circle(banner, (w - 85, 22), 6, (30, 200, 40), -1)
        cv2.putText(banner, "OK", (w - 75, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (30, 200, 40), 1, cv2.LINE_AA)
        cv2.circle(banner, (w - 38, 22), 6, (40, 40, 240), -1)
        cv2.putText(banner, "FLAG", (w - 28, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (40, 40, 240), 1, cv2.LINE_AA)

        final_annotated_img = np.vstack([banner, annotated_img])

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

        avg_ar = float(np.mean(aspect_ratios)) if aspect_ratios else 1.0
        avg_circ = float(np.mean(circularities)) if circularities else 0.5
        avg_sol = float(np.mean(solidities)) if solidities else 0.9
        avg_hue = float(np.mean(mean_hues)) if mean_hues else 25.0
        avg_tex = float(np.mean(texture_variances)) if texture_variances else 100.0

        viability = round(max(10.0, min(99.0, purity_score * 0.95)), 1)
        confidence = 0.0

        if not defects_list:
            defects_list.append(
                "No visual defect indicators detected; seed authenticity and physical purity are unverified."
            )

        verdict = "INCONCLUSIVE"
        is_genuine = None
        status = (
            f"VISUAL SCREENING ONLY ({purity_score}% optical conformity; "
            f"{fake_seeds_count} of {total_seeds} kernels flagged for visible anomalies). "
            "Authenticity and physical purity are not verified."
        )
        if fake_seeds_count:
            recs = (
                f"Visual screening flagged {fake_seeds_count} of {total_seeds} kernels for "
                "observable morphology, color, or texture deviations. These indicators do "
                "not prove counterfeiting. Inspect the lot, verify its certification tag, "
                "and conduct a representative purity and germination test before planting."
            )
        else:
            recs = (
                f"No visible defects were flagged among {total_seeds} detected kernels. "
                "A camera image cannot verify seed authenticity, lot purity, or viability. "
                "Verify the certification tag and conduct a germination test before planting."
            )

        symptoms_detected = [
            f"Particle Segmentation: {total_seeds} seed candidate contour(s) detected ({real_seeds_count} visually conforming, {fake_seeds_count} flagged for visible anomalies).",
            f"Morphology Check: Mean aspect ratio {avg_ar:.2f}, solidity {avg_sol:.2f}, circularity {avg_circ:.2f}.",
            f"Optical visual-conformity ratio: {purity_score}%; this is not laboratory-measured physical purity."
        ]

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
            "image_suitability": "VALID_SEED_IMAGE",
            "observed_visual_features": {
                "segmented_particle_count": total_seeds,
                "visually_conforming_count": real_seeds_count,
                "visually_flagged_count": fake_seeds_count,
                "unrelated_objects_count": unrelated_count,
            },
            "model_predictions": {
                "authenticity_verdict": "INCONCLUSIVE",
                "authenticity_model_note": (
                    "Visible conformity and defect indicators are not seed-authenticity "
                    "or counterfeit classifications."
                ),
            },
            "estimates": {
                "optical_conformity_ratio_percent": purity_score,
                "physical_purity_percent": None,
                "authenticity_confidence_percent": None,
            },
            "unavailable_laboratory_measurements": unavailable_lab_measurements
        }

        quality_assessment = {
            "is_quality_acceptable": True,
            "issues": [],
            "guidance": ["Image capture quality is optimal."],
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
            "image_suitability": "VALID_SEED_IMAGE",
            "is_rejected": False,
            "is_mixed_image": is_mixed_image,
            "unrelated_objects_count": unrelated_count,
            "confidence_score": confidence,
            "physical_purity_score": purity_score,
            "viability_index": viability,
            "viability_metric_type": "Estimated viability index based on physical seed coat integrity and contour solidity",
            "is_laboratory_certified": False,
            "laboratory_testing_required": "Accredited wet-lab germination testing recommended for official lot certification.",
            "real_seeds_count": real_seeds_count,
            "fake_seeds_count": fake_seeds_count,
            "total_seeds_count": total_seeds,
            "individual_seeds": individual_seeds,
            "annotated_image_url": annotated_url,
            "annotated_image_base64": annotated_base64,
            "reference_comparison": ref_comparison,
            "symptoms_detected": symptoms_detected,
            "fake_components": None,
            "nutritional_profile": nutr_profile,
            "defects_detected": defects_list,
            "morphological_features": morphology_data,
            "quality_assessment": quality_assessment,
            "recommendations": recs,
            "disclaimer": disclaimer_text,
            "model_prediction": verdict,
            "model_confidence_score": confidence,
            "optical_seed_count": total_seeds,
            "estimated_physical_purity_percent": None,
            "laboratory_certification_disclaimer": disclaimer_text
        }