from datetime import datetime
from typing import Dict, Any, List, Optional

class CropRecommenderEngine:
    """
    Expert Agronomic Engine for Post-Flood Soil Recovery, Crop Recommendations,
    Fertilizer Amendments, Drainage Guidelines, and Pathogen Risk Assessment.
    """

    # Comprehensive Crop Database with Ecological & Post-Flood Parameters
    CROPS_CATALOG = [
        {
            "name": "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)",
            "min_moisture": 30.0,
            "max_moisture": 60.0,
            "min_ph": 5.0,
            "max_ph": 8.0,
            "max_salinity": 4.0,
            "flood_tolerance": "high",
            "water_requirement": "Very High (Waterlogged / Standing water suitable)",
            "required_soil": "Clay to clay loam with high water holding capacity",
            "recovery_compatibility": "Can be transplanted immediately even with wet/saturated topsoil",
            "precautions": "Ensure seedlings are hardened; apply zinc sulfate at 25 kg/ha to counteract post-flood zinc deficiency; avoid deep stagnation > 30cm during vegetative stage.",
            "preferred_seasons": ["Monsoon", "Autumn", "Kharif", "Rabi"]
        },
        {
            "name": "Black Gram / Urad (Residual Moisture Pulses)",
            "min_moisture": 18.0,
            "max_moisture": 32.0,
            "min_ph": 6.0,
            "max_ph": 7.8,
            "max_salinity": 1.5,
            "flood_tolerance": "low_to_medium",
            "water_requirement": "Low (Utilizes residual post-flood subsoil moisture)",
            "required_soil": "Well-drained loam or alluvial silt loam",
            "recovery_compatibility": "Excellent catch crop after surface water drains (minimum 7-10 days recovery)",
            "precautions": "Seed treatment with Trichoderma viride and Rhizobium is essential to prevent post-flood damping off; avoid waterlogging after germination.",
            "preferred_seasons": ["Post-Monsoon", "Autumn", "Spring", "Rabi"]
        },
        {
            "name": "Green Gram / Moong (Short Duration Catch Crop)",
            "min_moisture": 16.0,
            "max_moisture": 30.0,
            "min_ph": 6.2,
            "max_ph": 7.5,
            "max_salinity": 1.2,
            "flood_tolerance": "low",
            "water_requirement": "Low to Medium (60-65 days duration)",
            "required_soil": "Sandy loam to medium loam with friable tilth",
            "recovery_compatibility": "Quick turnaround crop that fixes atmospheric nitrogen in flood-leached soil",
            "precautions": "Do not sow while soil is gummy or anaerobic; ensure soil moisture has receded below 30% volumetric.",
            "preferred_seasons": ["Post-Monsoon", "Summer", "Kharif", "Spring"]
        },
        {
            "name": "Maize / Corn (Short-duration hybrid)",
            "min_moisture": 20.0,
            "max_moisture": 32.0,
            "min_ph": 5.8,
            "max_ph": 7.2,
            "max_salinity": 1.8,
            "flood_tolerance": "moderate_sensitive",
            "water_requirement": "Moderate (500-800 mm, strictly sensitive to waterlogging)",
            "required_soil": "Deep, well-aerated fertile loam to silt loam",
            "recovery_compatibility": "Requires aerated soil (minimum 14-20 days drying after flood)",
            "precautions": "Plant on raised ridges or broad beds to ensure rapid root aeration; split nitrogen application into 3 doses due to post-flood leaching.",
            "preferred_seasons": ["Kharif", "Rabi", "Spring"]
        },
        {
            "name": "Soybean",
            "min_moisture": 20.0,
            "max_moisture": 34.0,
            "min_ph": 6.0,
            "max_ph": 7.5,
            "max_salinity": 2.0,
            "flood_tolerance": "moderate",
            "water_requirement": "Medium (sensitive to prolonged root hypoxia)",
            "required_soil": "Well-drained clay loam with good organic matter",
            "recovery_compatibility": "Requires moderate recovery (10-15 days) and seed inoculation",
            "precautions": "Inoculate seeds with Bradyrhizobium japonicum because indigenous soil microbes are decimated by anaerobic flood conditions.",
            "preferred_seasons": ["Kharif", "Autumn"]
        },
        {
            "name": "Mustard / Rapeseed (Oilseed)",
            "min_moisture": 18.0,
            "max_moisture": 28.0,
            "min_ph": 6.0,
            "max_ph": 7.5,
            "max_salinity": 3.0,
            "flood_tolerance": "salinity_tolerant_low_water",
            "water_requirement": "Low to Moderate (thrives on residual moisture)",
            "required_soil": "Sandy loam to clay loam; tolerates light post-flood salinity",
            "recovery_compatibility": "Great winter option after flood waters recede completely",
            "precautions": "Provide sulfur-containing fertilizer (Single Super Phosphate or Gypsum) to boost oil content and soil structure.",
            "preferred_seasons": ["Rabi", "Winter", "Autumn"]
        },
        {
            "name": "Groundnut / Peanut",
            "min_moisture": 18.0,
            "max_moisture": 26.0,
            "min_ph": 6.0,
            "max_ph": 7.0,
            "max_salinity": 1.5,
            "flood_tolerance": "very_sensitive",
            "water_requirement": "Moderate (Requires loose soil for pegging)",
            "required_soil": "Light sandy loam; strictly avoid heavy clay or compacted post-flood soil",
            "recovery_compatibility": "Requires extensive recovery (minimum 25-30 days) and deep tillage",
            "precautions": "Never plant in compacted flood silt; gypsum application at flowering (200-400 kg/ha) is mandatory for pod development.",
            "preferred_seasons": ["Kharif", "Summer", "Rabi"]
        },
        {
            "name": "Sesbania / Dhaincha (Green Manure Restorative Crop)",
            "min_moisture": 22.0,
            "max_moisture": 55.0,
            "min_ph": 5.0,
            "max_ph": 9.0,
            "max_salinity": 4.5,
            "flood_tolerance": "very_high",
            "water_requirement": "Adaptable (handles both wet and waterlogged conditions)",
            "required_soil": "Any soil type, from heavy alkaline clay to eroded sands",
            "recovery_compatibility": "Ideal immediate restorative crop for damaged, degraded, or saline flooded soils",
            "precautions": "Grow for 45-50 days and plow in situ to incorporate 15-20 tonnes/ha of green biomass to restore organic matter.",
            "preferred_seasons": ["Any", "Monsoon", "Summer", "Post-Monsoon"]
        },
        {
            "name": "Flood-Tolerant Cucurbit Vegetables (Bottle Gourd / Ridge Gourd on Trellises)",
            "min_moisture": 20.0,
            "max_moisture": 30.0,
            "min_ph": 6.0,
            "max_ph": 7.5,
            "max_salinity": 1.8,
            "flood_tolerance": "raised_bed_tolerant",
            "water_requirement": "Medium (roots must remain aerated)",
            "required_soil": "Sandy loam enriched with farmyard manure",
            "recovery_compatibility": "Can be planted on raised mounds or ridges 10-14 days post-flood",
            "precautions": "Must be raised on elevated mounds (30cm high) to elevate root crown above residual dampness.",
            "preferred_seasons": ["Kharif", "Zaid", "Spring", "Summer"]
        },
        {
            "name": "Finger Millet / Ragi",
            "min_moisture": 16.0,
            "max_moisture": 28.0,
            "min_ph": 5.0,
            "max_ph": 7.5,
            "max_salinity": 2.5,
            "flood_tolerance": "moderate_hardy",
            "water_requirement": "Low to Medium (drought and stress hardy)",
            "required_soil": "Red sandy loam, gravelly loam, or alluvial silt",
            "recovery_compatibility": "Excellent hardy catch crop when soil nutrients are depleted",
            "precautions": "Ensure surface crust is pulverized; apply compost to enhance initial seedling vigor.",
            "preferred_seasons": ["Kharif", "Rabi"]
        }
    ]

    @classmethod
    def evaluate_recommendations(
        cls,
        soil_moisture: Optional[float],
        soil_ph: Optional[float],
        nitrogen: Optional[float],
        flood_pct: Optional[float],
        ec_salinity: Optional[float],
        soil_condition: str,
        satellite_status: str = "SUCCESS"
    ) -> Dict[str, Any]:
        """
        Agronomic Rule-Based Suitability Guidance Engine.
        Evaluates heuristic suitability thresholds without substituting missing
        sensor or laboratory parameters with favorable defaults.
        """
        # If critical soil inputs and satellite data are all unavailable, refuse to fabricate recommendations
        has_any_soil_data = any(v is not None for v in [soil_moisture, soil_ph, nitrogen, ec_salinity])
        has_valid_satellite = (flood_pct is not None and satellite_status == "SUCCESS")

        if not has_any_soil_data and not has_valid_satellite:
            return {
                "engine_type": "Rule-Based Agronomic Suitability Guidance (Heuristic Thresholds)",
                "is_validated_prediction": False,
                "recommended_crops": [],
                "crops_to_avoid": [],
                "fertilizers": [],
                "drainage_recommendations": [
                    "Conduct on-site soil and drainage inspection before sowing or applying amendments.",
                    "Obtain accredited laboratory soil testing (pH, EC, available N-P-K) for scientific validation."
                ],
                "fertility_restoration": [
                    "Establish baseline soil chemical parameters through composite core sampling (0-15cm depth)."
                ],
                "disease_risks": [],
                "disclaimer": "Field-specific crop suitability and fertilizer recommendations cannot be produced because satellite and soil telemetry are unavailable for this field."
            }

        recommended_crops = []
        crops_to_avoid = []

        for crop in cls.CROPS_CATALOG:
            score = 100.0
            rejection_reasons = []

            # 1. Moisture evaluation (only if measured/modeled)
            if soil_moisture is not None:
                if soil_moisture > crop["max_moisture"]:
                    penalty = (soil_moisture - crop["max_moisture"]) * 2.8
                    score -= penalty
                    if soil_moisture > crop["max_moisture"] + 8:
                        rejection_reasons.append(f"Excessive soil moisture ({soil_moisture}% vs max tolerable {crop['max_moisture']}%) risks root hypoxia and rot")
                elif soil_moisture < crop["min_moisture"]:
                    penalty = (crop["min_moisture"] - soil_moisture) * 2.5
                    score -= penalty
                    if soil_moisture < crop["min_moisture"] - 5:
                        rejection_reasons.append(f"Insufficient soil moisture ({soil_moisture}% vs min requirement {crop['min_moisture']}%)")

            # 2. pH evaluation (only if measured/modeled)
            if soil_ph is not None:
                if soil_ph < crop["min_ph"]:
                    penalty = (crop["min_ph"] - soil_ph) * 25.0
                    score -= penalty
                    rejection_reasons.append(f"Acidic soil pH ({soil_ph}) limits nutrient uptake (requires pH > {crop['min_ph']})")
                elif soil_ph > crop["max_ph"]:
                    penalty = (soil_ph - crop["max_ph"]) * 25.0
                    score -= penalty
                    rejection_reasons.append(f"Alkaline soil pH ({soil_ph}) exceeds crop tolerance (requires pH < {crop['max_ph']})")

            # 3. Salinity evaluation (only if measured/estimated)
            if ec_salinity is not None:
                if ec_salinity > crop["max_salinity"]:
                    penalty = (ec_salinity - crop["max_salinity"]) * 30.0
                    score -= penalty
                    rejection_reasons.append(f"Soil salinity ({ec_salinity} dS/m) exceeds threshold ({crop['max_salinity']} dS/m), risking osmotic shock")

            # 4. Flood severity penalty (only if flood was actually measured)
            if flood_pct is not None and flood_pct > 30 and crop["flood_tolerance"] in ["very_sensitive", "low"]:
                score -= 35.0
                rejection_reasons.append(f"High recent flood extent ({flood_pct}%) renders field unsuitable for flood-vulnerable root system")

            # 5. Soil condition overall penalty
            if soil_condition == "Unsuitable for immediate cultivation" and crop["flood_tolerance"] != "very_high":
                score -= 40.0
                rejection_reasons.append("Field requires extended de-watering before this crop can be cultivated")
            elif soil_condition == "Severely affected" and crop["flood_tolerance"] in ["very_sensitive", "low"]:
                score -= 25.0

            score = max(0.0, min(99.0, round(score, 1)))

            # If score >= 55 and no major hard rejections, recommend
            if score >= 55.0 and len(rejection_reasons) == 0:
                # Build specific agronomic reason based strictly on available data
                factors = []
                if soil_ph is not None:
                    ph_desc = "Neutral" if 6.3 <= soil_ph <= 7.3 else ("Slightly Acidic" if 5.8 <= soil_ph < 6.3 else ("Acidic" if soil_ph < 5.8 else "Slightly Alkaline"))
                    factors.append(f"modeled soil pH {soil_ph:.1f} ({ph_desc})")
                if soil_moisture is not None:
                    factors.append(f"moisture {soil_moisture:.1f}%")
                if nitrogen is not None:
                    factors.append(f"modeled total nitrogen {nitrogen:.1f} cg/kg")
                else:
                    factors.append("unmeasured Nitrogen (laboratory test recommended)")
                if flood_pct is None:
                    factors.append("satellite flood extent unverified")

                factors_str = ", ".join(factors)
                reason = f"Rule-based suitability match with {factors_str}. Species profile: {crop['required_soil']}."

                recommended_crops.append({
                    "crop_name": crop["name"],
                    "suitability_score": score,
                    "is_recommended": True,
                    "reason": reason,
                    "required_soil_condition": crop["required_soil"],
                    "water_requirement": crop["water_requirement"],
                    "recovery_compatibility": crop["recovery_compatibility"],
                    "important_precautions": crop["precautions"],
                    "expected_growing_conditions": f"Suitable for {', '.join(crop.get('preferred_seasons', ['All-season']))} cropping; water profile: {crop['water_requirement'].split('(')[0].strip()}."
                })
            else:
                avoid_reason = "; ".join(rejection_reasons) if rejection_reasons else f"Suitability score too low ({score}%) under current evaluated soil condition."
                crops_to_avoid.append({
                    "crop_name": crop["name"],
                    "suitability_score": score,
                    "is_recommended": False,
                    "reason": avoid_reason,
                    "required_soil_condition": crop["required_soil"],
                    "water_requirement": crop["water_requirement"],
                    "recovery_compatibility": crop["recovery_compatibility"],
                    "important_precautions": crop["precautions"]
                })

        # Sort recommended by suitability descending
        recommended_crops.sort(key=lambda x: x["suitability_score"], reverse=True)
        # Sort avoid by score ascending
        crops_to_avoid.sort(key=lambda x: x["suitability_score"])

        # Generate Fertilizer & Amendment Recommendations
        fertilizers = cls._generate_fertilizers(soil_moisture, soil_ph, nitrogen, ec_salinity, flood_pct)

        # Generate Practical Drainage & Soil Aeration Guidelines
        drainage_recs = cls._generate_drainage_guides(soil_moisture, flood_pct, soil_condition)

        # Generate Fertility Restoration Actions
        fertility_recs = cls._generate_fertility_restoration(nitrogen, soil_ph, flood_pct)

        # Generate Disease and Pest Risk Matrix
        disease_risks = cls._generate_disease_risks(soil_moisture, flood_pct, soil_condition)

        return {
            "engine_type": "Rule-Based Agronomic Suitability Guidance (Heuristic Thresholds)",
            "is_validated_prediction": False,
            "recommended_crops": recommended_crops,
            "crops_to_avoid": crops_to_avoid,
            "fertilizers": fertilizers,
            "drainage_recommendations": drainage_recs,
            "fertility_restoration": fertility_recs,
            "disease_risks": disease_risks,
            "disclaimer": "Rule-based agronomic suitability guidance based on heuristic environmental thresholds. Not a trained prediction model; conduct accredited laboratory soil testing for field validation."
        }

    @staticmethod
    def _generate_fertilizers(
        moisture: Optional[float],
        ph: Optional[float],
        nitrogen: Optional[float],
        salinity: Optional[float],
        flood_pct: Optional[float]
    ) -> List[Dict[str, str]]:
        recs = []

        # 1. Nitrogen management
        if flood_pct is not None and flood_pct > 10:
            recs.append({
                "title": "Split Application of Nitrogen (Neem-Coated Urea / Ammonium Sulfate)",
                "category": "Mineral Fertilizer (Post-Flood)",
                "why_needed": f"Measured flooding ({flood_pct:.1f}% inundation) causes nitrate leaching and denitrification under anaerobic conditions. Basal nitrogen would be lost immediately.",
                "soil_problem_addressed": "Nitrogen leaching and anaerobic loss in topsoil root zone.",
                "suggested_timing": "Do not apply basal dose in saturated mud. Apply in 3 equal splits: 15-20 days after emergence, active tillering, and flowering.",
                "precautions": "Never apply onto standing surface water or un-aerated mud. Use slow-release neem-coated formulations."
            })
        else:
            recs.append({
                "title": "Split Nitrogen Application (Standard Agronomic Guidance)",
                "category": "Mineral Fertilizer",
                "why_needed": "Agronomic best practice: Splitting nitrogen into 2-3 top dressings ensures steady crop uptake and minimizes volatilization and leaching loss.",
                "soil_problem_addressed": "Even nitrogen availability across vegetative and reproductive crop cycles.",
                "suggested_timing": "Apply 1/3 at sowing/basal, 1/3 at vegetative tillering, 1/3 at panicle initiation.",
                "precautions": "Incorporate lightly into moist soil; avoid applying directly before heavy rain forecasts."
            })

        # 2. Zinc micronutrient replenishment (only when flood or excess moisture is measured)
        if (flood_pct is not None and flood_pct > 10) or (moisture is not None and moisture > 30):
            recs.append({
                "title": "Zinc Sulfate (ZnSO4 · 7H2O) Soil Dressing",
                "category": "Micronutrient Amendment",
                "why_needed": "Prolonged waterlogging immobilizes soluble zinc into insoluble zinc sulfide forms, triggering 'Khaira' disease in rice and chlorosis in crops.",
                "soil_problem_addressed": "Waterlogging-induced zinc immobilization and chlorosis.",
                "suggested_timing": "Apply 25 kg/ha zinc sulfate during final land preparation prior to sowing.",
                "precautions": "Do not mix zinc sulfate directly with phosphatic fertilizers (DAP/SSP) in the same slurry to avoid insoluble zinc phosphate precipitation."
            })

        # 3. Organic Matter & Compost Restoration
        recs.append({
            "title": "Well-Decomposed Farmyard Manure (FYM) or Vermicompost",
            "category": "Organic Manure",
            "why_needed": "Restores soil aggregate crumb structure, cation exchange capacity, and indigenous aerobic beneficial microbial populations.",
            "soil_problem_addressed": "Soil structure restoration and organic humus replenishment.",
            "suggested_timing": "Apply 5-8 tonnes/ha of well-cured compost 10-14 days prior to sowing, lightly harrowed into top 10cm.",
            "precautions": "Ensure manure is completely cured and free from un-composted weed seeds or pathogens."
        })

        # 4. Biofertilizer Inoculation
        recs.append({
            "title": "Biofertilizer Inoculation (Rhizobium / Azotobacter + PSB)",
            "category": "Biological Amendment",
            "why_needed": "Promotes natural atmospheric nitrogen fixation and phosphorus solubilization in root rhizosphere.",
            "soil_problem_addressed": "Biological nitrogen fixation and phosphorus availability.",
            "suggested_timing": "Apply via seed treatment (25g per kg of seed) using jaggery adhesive solution prior to sowing.",
            "precautions": "Keep treated seed in shade and sow within 4-6 hours. Do not expose inoculants to direct sun or synthetic fungicide slurries simultaneously."
        })

        # 5. pH Amendments: only when pH is genuinely measured/modeled
        if ph is not None:
            if ph < 6.0:
                recs.append({
                    "title": "Agricultural Dolomitic Limestone (CaCO3 + MgCO3)",
                    "category": "Soil Chemical Amendment",
                    "why_needed": f"Soil pH is acidic ({ph:.2f}). Acid soil immobilizes phosphorus and induces aluminum/iron toxicity.",
                    "soil_problem_addressed": "Soil acidity and phosphorus fixation.",
                    "suggested_timing": "Broadcast 1.5 to 2.5 tonnes/ha during initial drying tillage, 3 weeks before planting.",
                    "precautions": "Thoroughly incorporate into the top 15cm; water must interact for neutralization."
                })
            elif ph > 7.8 or (salinity is not None and salinity > 2.0):
                sal_note = f" (Salinity: {salinity:.2f} dS/m)" if salinity is not None else ""
                recs.append({
                    "title": "Agricultural Gypsum (CaSO4 · 2H2O)",
                    "category": "Soil Chemical Amendment",
                    "why_needed": f"Elevated pH ({ph:.2f}){sal_note}. Calcium replaces exchangeable sodium and flocculates dispersed clay.",
                    "soil_problem_addressed": "Soil dispersion, high sodium saturation, and salt accumulation.",
                    "suggested_timing": "Apply 2 to 3 tonnes/ha followed by flushing irrigation with adequate drainage outlet.",
                    "precautions": "Ensure drainage ditches are open so displaced sodium salts can be flushed away."
                })

        return recs

    @staticmethod
    def _generate_drainage_guides(moisture: Optional[float], flood_pct: Optional[float], soil_condition: str) -> List[str]:
        guides = [
            "Excavate peripheral surface drainage trenches (30cm depth × 40cm width) along field boundaries to drain stagnant runoff into natural watercourses.",
            "Open feeder furrows every 5 to 7 meters inside the field plot to accelerate cross-field drainage and prevent pooling in micro-depressions.",
            "Avoid heavy tractor machinery on waterlogged soil: machinery on saturated ground causes severe subsoil smear and deep plow-pan compaction.",
            "Once surface water clears, employ a light spike-tooth harrow to gently break the surface silt crust and allow atmospheric oxygen to enter the root zone.",
            "Establish raised beds or broad ridge-and-furrow architecture for subsequent crop sowing to keep root crowns above groundwater level."
        ]
        if flood_pct is not None and flood_pct > 25:
            guides.insert(0, "Deploy portable axial-flow low-lift pumps to rapidly evacuate ponded water if gravity outlets are silted or back-flooded.")
        return guides

    @staticmethod
    def _generate_fertility_restoration(nitrogen: Optional[float], ph: Optional[float], flood_pct: Optional[float]) -> List[str]:
        return [
            "Green Manuring: Sow fast-growing Sesbania aculeata (Dhaincha) or Crotalaria juncea (Sunn hemp) at 25 kg seed/ha. Plow under at 45 days (pre-flowering) to inject 80-100 kg organic N/ha.",
            "Organic Matter Rebuilding: Apply composted pressmud, paddy straw mulch, or vermicompost to re-establish soil crumb structure and cation exchange capacity.",
            "Phosphorus Solubilization: Band-place Single Super Phosphate (SSP) directly near seed zones rather than broad broadcasting to improve root accessibility.",
            "Soil Aeration Cycle: Allow at least 7-10 days of aerobic sun exposure once surface moisture allows light tillage before introducing sensitive seeds.",
            "Crop Rotation Planning: Follow flood-recovering cereal crops with a nodulating legume (e.g. green gram or black gram) to naturally restore biological soil fertility.",
            "Post-Recovery Soil Testing: Collect composite soil samples at 0-15cm depth 20 days after complete drainage to measure exact recovered macro and micronutrient baselines."
        ]

    @staticmethod
    def _generate_disease_risks(moisture: Optional[float], flood_pct: Optional[float], soil_condition: str) -> List[Dict[str, str]]:
        risks = []

        # Pythium / Phytophthora damping off
        if moisture is not None:
            damping_off_level = "Severe" if moisture > 35 else ("High" if moisture > 25 else "Medium")
            moist_str = f"Saturated soil conditions ({moisture}% moisture)"
        else:
            damping_off_level = "Medium (Baseline Risk)"
            moist_str = "Humid topsoil conditions"

        risks.append({
            "disease_name": "Damping-off & Root Rot (Pythium debaryanum / Phytophthora spp.)",
            "pest_name": "Fungus Gnats & Wireworms",
            "risk_level": damping_off_level,
            "reason": f"{moist_str} and warm temperatures create optimal zoospore motility and root infection courts.",
            "preventive_recommendation": "Treat all planting seeds with Trichoderma harzianum (10g/kg) or Metalaxyl-M (2g/kg). Strictly use raised nursery beds and avoid deep seeding."
        })

        # Bacterial Soft Rot / Stalk Rot
        if (flood_pct is not None and flood_pct > 20) or (moisture is not None and moisture > 30):
            stalk_rot_level = "High"
        else:
            stalk_rot_level = "Low to Medium"

        risks.append({
            "disease_name": "Bacterial Stalk Rot & Soft Rot (Erwinia carotovora / Dickeya zeae)",
            "pest_name": "Root-knot Nematodes",
            "risk_level": stalk_rot_level,
            "reason": "Water stagnation causes plant tissue softening, anaerobic lenticel enlargement, and easy bacterial entry through abrasions.",
            "preventive_recommendation": "Ensure rapid drainage. Avoid water splashing during land preparation; spray copper oxychloride (2.5 g/L) or streptocycline on vulnerable vegetable seedlings if symptoms appear."
        })

        # Sheath Blight / Sclerotial Blight
        risks.append({
            "disease_name": "Sheath Blight & Stem Rot (Rhizoctonia solani / Sclerotium rolfsii)",
            "pest_name": "Armyworms (Spodoptera frugiperda / Spodoptera litura)",
            "risk_level": "Medium" if (moisture is not None and moisture > 22) else "Low",
            "reason": "High relative humidity at soil level coupled with decomposing organic debris provides substrate for sclerotial germination.",
            "preventive_recommendation": "Remove and solarize rotting organic debris deposited by runoff; apply Pseudomonas fluorescens bio-agent at 2.5 kg/ha mixed with well-rotted FYM."
        })

        # Mollusks / Snails (only if flood extent was actually detected)
        if flood_pct is not None and flood_pct > 15:
            risks.append({
                "disease_name": "Algal Scum & Seedling Smothering",
                "pest_name": "Apple Snails & Slugs (Pomacea canaliculata / Deroceras)",
                "risk_level": "High",
                "reason": f"Surface flooding ({flood_pct:.1f}%) transports aquatic snails directly into cultivated plots where they devour young sprouts.",
                "preventive_recommendation": "Place wire-mesh traps at field inlet channels; hand-pick snails in mornings; broadcast wood ash or rice husk biochar around vulnerable seedlings."
            })

        return risks
