"""Seed crop knowledge base: nutritional value and health benefits.

Used by the seed inspection pipeline to append nutritional context and the
reason a healthy seed variety should be consumed.
"""

from typing import Any, Dict


SEED_KNOWLEDGE: Dict[str, Dict[str, Any]] = {
    "Rice": {
        "crop": "Paddy / Rice",
        "nutritional_value": {
            "proteins": "Oryzenin (Glutelin ~80%), Prolamins & Albumins (~7.5-8.5g per 100g)",
            "carbohydrates": "Complex Amylose (18-24%) & Amylopectin (76-82%) starches (~78.2g per 100g)",
            "fats_lipids": "Natural essential lipids: Oleic & Linoleic acid (~0.6-1.2g per 100g)",
            "dietary_fiber": "Natural dietary fiber (~1.3-2.8g per 100g)",
            "vitamins_minerals": "Thiamine (B1), Niacin (B3), Iron, Zinc, Phosphorus",
        },
        "health_benefits": [
            "Provides sustained energy from complex carbohydrates.",
            "Gluten-free staple suitable for sensitive diets.",
            "Supports digestive health through resistant starch.",
        ],
        "why_consume": "Rice is a digestible, energy-dense staple that supports daily caloric needs and is gentle on digestion.",
    },
    "Wheat": {
        "crop": "Wheat",
        "nutritional_value": {
            "proteins": "Gluten Complex (Gliadin, Glutenin) & Albumin (~12.8-14.2g per 100g)",
            "carbohydrates": "Complex Starch polymers & Arabinoxylans (~71.2g per 100g)",
            "fats_lipids": "Wheat germ lipids: Linoleic acid (omega-6) & Alpha-linolenic acid (~1.8-2.2g per 100g)",
            "dietary_fiber": "Insoluble bran dietary fiber & lignins (~12.2g per 100g)",
            "vitamins_minerals": "Vitamin E, Niacin (B3), Thiamine (B1), Folate, Phosphorus, Magnesium, Selenium",
        },
        "health_benefits": [
            "High fiber supports bowel regularity and satiety.",
            "B-vitamins support energy metabolism.",
            "Whole grain consumption is linked to reduced chronic disease risk.",
        ],
        "why_consume": "Wheat provides complex carbohydrates, protein and fiber that support sustained energy and gut health.",
    },
    "Maize": {
        "crop": "Maize / Corn",
        "nutritional_value": {
            "proteins": "Zein prolamins & Glutelin (~9.4-10.2g per 100g)",
            "carbohydrates": "High-energy complex endosperm starch (~74.3g per 100g)",
            "fats_lipids": "Corn germ oil: Polyunsaturated linoleic and oleic fatty acids (~4.5-5.2g per 100g)",
            "dietary_fiber": "Pericarp insoluble fiber (~2.8-3.5g per 100g)",
            "vitamins_minerals": "Carotenoids (Lutein & Zeaxanthin), Provitamin A, Vitamin B6, Magnesium, Potassium",
        },
        "health_benefits": [
            "Carotenoids support eye health.",
            "Provides quick and sustained energy.",
            "Source of essential fatty acids.",
        ],
        "why_consume": "Maize is an energy-rich grain with antioxidants that support eye and metabolic health.",
    },
    "Soybean": {
        "crop": "Soybean",
        "nutritional_value": {
            "proteins": "Complete plant proteins: Glycinin (11S) & Beta-Conglycinin (7S) (~36.5-40.2g per 100g)",
            "carbohydrates": "Sucrose, Raffinose & Stachyose prebiotic oligosaccharides (~30.2g per 100g)",
            "fats_lipids": "Heart-healthy soybean oil (~19.5-21.0g per 100g): Omega-3 ALA, Omega-6 LA, Lecithin",
            "dietary_fiber": "Dietary seed coat fiber (~9.3g per 100g)",
            "vitamins_minerals": "Soy Isoflavones (Genistein, Daidzein), Vitamin K1, Folate, Iron, Calcium, Copper, Manganese",
        },
        "health_benefits": [
            "Complete plant protein supports muscle maintenance.",
            "Isoflavones may support cardiovascular and bone health.",
            "Prebiotic fibers support gut microbiome.",
        ],
        "why_consume": "Soybean is a high-protein legume with heart-healthy fats and bioactive compounds.",
    },
    "Chickpea / Gram": {
        "crop": "Chickpea / Gram",
        "nutritional_value": {
            "proteins": "Legumin, Vicilin & Albumin globulin proteins (~20.5-22.8g per 100g)",
            "carbohydrates": "Low glycemic complex carbohydrates & resistant starches (~61.0-63.5g per 100g)",
            "fats_lipids": "Polyunsaturated and monounsaturated lipids (~5.5-6.2g per 100g)",
            "dietary_fiber": "High dietary fiber (~17.4g per 100g)",
            "vitamins_minerals": "Folate, Iron, Magnesium, Phosphorus, Potassium, Zinc, Choline",
        },
        "health_benefits": [
            "High fiber and protein promote satiety and blood sugar control.",
            "Rich in folate for cell growth.",
            "Supports heart health.",
        ],
        "why_consume": "Chickpea is a nutrient-dense legume that supports blood sugar balance and heart health.",
    },
    "Mustard": {
        "crop": "Mustard / Rapeseed",
        "nutritional_value": {
            "proteins": "Cruciferin & Napin storage proteins (~28.0-31.0g per 100g)",
            "carbohydrates": "Complex plant carbohydrates & mucilage (~23.0-26.0g per 100g)",
            "fats_lipids": "Rich natural seed oil (~38.0-44.0%): Erucic acid, Oleic acid, Linoleic acid, Omega-3 ALA",
            "dietary_fiber": "Crude seed coat fiber (~12.2g per 100g)",
            "vitamins_minerals": "Glucosinolates (Sinigrin), Selenium, Magnesium, Vitamin E, Phosphorus",
        },
        "health_benefits": [
            "Glucosinolates have antioxidant properties.",
            "Healthy fats support cardiovascular function.",
            "Mineral-rich for metabolic health.",
        ],
        "why_consume": "Mustard seeds provide healthy oils and antioxidants beneficial for heart health.",
    },
    "General Seed": {
        "crop": "General Certified Seed",
        "nutritional_value": {
            "proteins": "Plant-specific storage globulins and albumins (~12.0-25.0%)",
            "carbohydrates": "Endosperm complex starches and cell wall polysaccharides (~50.0-70.0%)",
            "fats_lipids": "Natural seed lipid oils and essential fatty acids (~3.0-15.0%)",
            "dietary_fiber": "Protective testa seed coat fiber (~5.0-14.0%)",
            "vitamins_minerals": "Enzyme cofactors, Phosphorus, Potassium, Zinc, B-complex vitamins",
        },
        "health_benefits": [
            "Provides essential macronutrients and micronutrients.",
            "Supports general dietary balance.",
        ],
        "why_consume": "Seeds are nutrient-dense foods that support overall health and energy.",
    },
}


def _normalize_crop(crop: str) -> str:
    c = (crop or "").strip().lower()
    mapping = {
        "rice": "Rice",
        "paddy": "Rice",
        "wheat": "Wheat",
        "maize": "Maize",
        "corn": "Maize",
        "soybean": "Soybean",
        "soya": "Soybean",
        "chickpea": "Chickpea / Gram",
        "gram": "Chickpea / Gram",
        "mustard": "Mustard",
        "rapeseed": "Mustard",
    }
    for k, v in mapping.items():
        if k in c:
            return v
    return "General Seed"


def get_seed_knowledge(crop: str) -> Dict[str, Any]:
    return SEED_KNOWLEDGE.get(_normalize_crop(crop), SEED_KNOWLEDGE["General Seed"])


def get_nutritional_value(crop: str) -> Dict[str, Any]:
    return get_seed_knowledge(crop).get("nutritional_value", {})


def get_health_benefits(crop: str):
    return get_seed_knowledge(crop).get("health_benefits", [])


def get_why_consume(crop: str) -> str:
    return get_seed_knowledge(crop).get("why_consume", "")
