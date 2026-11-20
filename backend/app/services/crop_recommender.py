from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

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
            "min_ph": 4.5,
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
            "max_ph": 8.0,
            "max_salinity": 1.5,
            "flood_tolerance": "low_to_medium",
            "water_requirement": "Low (Utilizes residual post-flood subsoil moisture)",
            "required_soil": "Well-drained loam or alluvial silt loam",
            "recovery_compatibility": "Excellent catch crop after surface water drains (minimum 7-10 days recovery)",
            "precautions": "Seed treatment with Trichoderma viride and Rhizobium is essential to prevent post-flood damping off; avoid waterlogging after germination.",
            "preferred_seasons": ["Kharif", "Post-Monsoon", "Autumn", "Spring", "Rabi"]
        },
        {
            "name": "Green Gram / Moong (Short Duration Catch Crop)",
            "min_moisture": 16.0,
            "max_moisture": 30.0,
            "min_ph": 6.2,
            "max_ph": 8.0,
            "max_salinity": 1.2,
            "flood_tolerance": "low",
            "water_requirement": "Low to Medium (60-65 days duration)",
            "required_soil": "Sandy loam to medium loam with friable tilth",
            "recovery_compatibility": "Quick turnaround crop that fixes atmospheric nitrogen in flood-leached soil",
            "precautions": "Do not sow while soil is gummy or anaerobic; ensure soil moisture has receded below 30% volumetric.",
            "preferred_seasons": ["Post-Monsoon", "Summer", "Kharif", "Spring", "Rabi"]
        },
        {
            "name": "Maize / Corn (Short-duration hybrid)",
            "min_moisture": 20.0,
            "max_moisture": 32.0,
            "min_ph": 5.8,
            "max_ph": 8.0,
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
            "max_ph": 8.0,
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
            "max_ph": 8.3,
            "max_salinity": 4.0,
            "flood_tolerance": "salinity_tolerant_low_water",
            "water_requirement": "Low to Moderate (thrives on residual moisture)",
            "required_soil": "Sandy loam to clay loam; tolerates light to moderate post-flood salinity",
            "recovery_compatibility": "Great winter option after flood waters recede completely",
            "precautions": "Provide sulfur-containing fertilizer (Single Super Phosphate or Gypsum) to boost oil content and soil structure.",
            "preferred_seasons": ["Rabi", "Winter", "Autumn"]
        },
        {
            "name": "Groundnut / Peanut",
            "min_moisture": 18.0,
            "max_moisture": 26.0,
            "min_ph": 6.0,
            "max_ph": 8.0,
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
            "min_ph": 4.5,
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
            "preferred_seasons": ["Kharif", "Zaid", "Spring", "Summer", "Post-Monsoon"]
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

    # ICAR All India Coordinated Research Project on STCR (AICRP-STCR) Targeted Yield Equations
    # Form: FN = a*T - b*SN, FP2O5 = c*T - d*SP, FK2O = e*T - f*SK (Nutrients in kg/ha, T in q/ha)
    for _c in CROPS_CATALOG:
        _c.setdefault('source_verified', False)
        _c.setdefault('source_url', None)
        if "Sesbania" in _c.get("name", ""):
            _c["is_restorative_crop"] = True
            _c["crop_type"] = "restorative"
        else:
            _c["is_restorative_crop"] = False
            _c["crop_type"] = "primary_food_commercial"

    AICRP_STCR_TARGETED_EQUATIONS = {
        "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)": {
            "default": {
                "source": "ICAR AICRP-STCR Rice Study for Inceptisols of Raigarh, Chhattisgarh (Mishra et al., Annals of Agricultural Research)",
                "soil_type": "Inceptisols",
                "target_range": (30.0, 60.0),
                "coeffs": {
                    "N": (4.39, 0.52),
                    "P2O5": (2.22, 0.63),
                    "K2O": (2.44, 0.16)
                }
            },
            "chhattisgarh": {
                "source": "ICAR AICRP-STCR Rice Study for Inceptisols of Raigarh, Chhattisgarh (Mishra et al.)",
                "soil_type": "Inceptisols",
                "target_range": (30.0, 60.0),
                "coeffs": {
                    "N": (4.39, 0.52),
                    "P2O5": (2.22, 0.63),
                    "K2O": (2.44, 0.16)
                }
            },
            "karnataka": {
                "source": "UAS Bengaluru AICRP-STCR Centre (GKVK Bangalore, Karnataka)",
                "soil_type": "Alfisols / Inceptisols",
                "target_range": (40.0, 65.0),
                "coeffs": {
                    "N": (3.85, 0.58),
                    "P2O5": (1.95, 0.48),
                    "K2O": (2.20, 0.22)
                }
            },
            "andhra pradesh": {
                "source": "ANGRAU AICRP-STCR Centre (Bapatla, Coastal Andhra Alluvium)",
                "soil_type": "Alluvial Deltaic",
                "target_range": (40.0, 65.0),
                "coeffs": {
                    "N": (3.92, 0.45),
                    "P2O5": (2.10, 0.55),
                    "K2O": (2.15, 0.20)
                }
            }
        },
        "Finger Millet / Ragi": {
            "default": {
                "source": "UAS Bengaluru AICRP-STCR Centre (GKVK Bangalore, Alfisols of Karnataka)",
                "soil_type": "Alfisols (Red Soils)",
                "target_range": (25.0, 45.0),
                "coeffs": {
                    "N": (6.94, 0.49),
                    "P2O5": (4.60, 0.77),
                    "K2O": (5.27, 0.38)
                }
            },
            "karnataka": {
                "source": "UAS Bengaluru AICRP-STCR Centre (GKVK Bangalore, Alfisols of Karnataka)",
                "soil_type": "Alfisols (Red Soils)",
                "target_range": (25.0, 45.0),
                "coeffs": {
                    "N": (6.94, 0.49),
                    "P2O5": (4.60, 0.77),
                    "K2O": (5.27, 0.38)
                }
            }
        },
        "Maize / Corn (Short-duration hybrid)": {
            "default": {
                "source": "UAS Bengaluru AICRP-STCR Centre (GKVK Bangalore, Alfisols of Karnataka)",
                "soil_type": "Alfisols (Red Soils)",
                "target_range": (40.0, 75.0),
                "coeffs": {
                    "N": (4.12, 0.41),
                    "P2O5": (2.50, 0.60),
                    "K2O": (3.40, 0.25)
                }
            },
            "karnataka": {
                "source": "UAS Bengaluru AICRP-STCR Centre (GKVK Bangalore, Alfisols of Karnataka)",
                "soil_type": "Alfisols (Red Soils)",
                "target_range": (40.0, 75.0),
                "coeffs": {
                    "N": (4.12, 0.41),
                    "P2O5": (2.50, 0.60),
                    "K2O": (3.40, 0.25)
                }
            }
        }
    }

    @classmethod
    def calculate_stcr_prescription(
        cls,
        crop_name: str,
        available_n_kg_ha: float,
        available_p_kg_ha: float,
        available_k_kg_ha: float,
        flood_pct: Optional[float] = None,
        target_yield_q_ha: Optional[float] = None,
        region_or_state: Optional[str] = None,
        available_zinc: Optional[float] = None,
        p_unit: str = "P2O5",
        k_unit: str = "K2O"
    ) -> Dict[str, Any]:
        """
        ICAR Soil Test Crop Response (STCR) commercial fertilizer prescription calculation.
        Supports both:
        1. Targeted Yield Equations (ICAR AICRP-STCR / UAS Bengaluru / Raigarh / ANGRAU)
           FN = a*T - b*SN, FP = c*T - d*SP, FK = e*T - f*SK
        2. Soil Test Rating Class percentage adjustments (+25% / 0% / -25%) on state base doses.
        Converts available N-P-K (kg/ha) into commercial fertilizers:
        - Di-Ammonium Phosphate (DAP, 18-46-0)
        - Neem-Coated Urea (46-0-0)
        - Muriate of Potash (MOP, 0-0-60)
        - Zinc Sulfate Heptahydrate (21% Zn) conditional on DTPA-extractable soil Zn test
        """
        base_doses = {
            "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)": {"N": 120.0, "P": 60.0, "K": 40.0},
            "Black Gram / Urad (Residual Moisture Pulses)": {"N": 20.0, "P": 40.0, "K": 20.0},
            "Green Gram / Moong (Short Duration Catch Crop)": {"N": 20.0, "P": 40.0, "K": 20.0},
            "Maize / Corn (Short-duration hybrid)": {"N": 120.0, "P": 60.0, "K": 50.0},
            "Soybean": {"N": 30.0, "P": 60.0, "K": 40.0},
            "Mustard / Rapeseed (Oilseed)": {"N": 80.0, "P": 40.0, "K": 40.0},
            "Groundnut / Peanut": {"N": 25.0, "P": 50.0, "K": 40.0},
            "Sesbania / Dhaincha (Green Manure Restorative Crop)": {"N": 20.0, "P": 40.0, "K": 0.0},
            "Flood-Tolerant Cucurbit Vegetables (Bottle Gourd / Ridge Gourd on Trellises)": {"N": 100.0, "P": 50.0, "K": 50.0},
            "Finger Millet / Ragi": {"N": 60.0, "P": 30.0, "K": 30.0}
        }

        # Defensive validation: STCR requires verified numeric measurements for all three macronutrients
        if available_n_kg_ha is None or available_p_kg_ha is None or available_k_kg_ha is None:
            raise ValueError(
                "STCR fertilizer prescriptions require verified laboratory soil test values for "
                "Available Nitrogen (kg/ha), Available Phosphorus (kg/ha), and Available Potassium (kg/ha). "
                "Remote estimates or missing values cannot be processed."
            )

        # Nutrient Unit Normalization (Correction 4)
        # Elemental P to P2O5: factor = 2.29. Elemental K to K2O: factor = 1.20
        p_unit_norm = p_unit.strip().upper()
        if p_unit_norm in ["P2O5", "P_2O_5", "OXIDE"]:
            active_p_kg_ha = available_p_kg_ha
            p_conv_note = None
        elif p_unit_norm in ["P", "ELEMENTAL"]:
            active_p_kg_ha = round(available_p_kg_ha * 2.29, 2)
            p_conv_note = f"Elemental P ({available_p_kg_ha} kg/ha) converted to P2O5 ({active_p_kg_ha} kg/ha) via factor 2.29"
        else:
            raise ValueError(f"Invalid phosphorus unit '{p_unit}'. Expected 'P2O5' or 'P'.")

        k_unit_norm = k_unit.strip().upper()
        if k_unit_norm in ["K2O", "K_2O", "OXIDE"]:
            active_k_kg_ha = available_k_kg_ha
            k_conv_note = None
        elif k_unit_norm in ["K", "ELEMENTAL"]:
            active_k_kg_ha = round(available_k_kg_ha * 1.20, 2)
            k_conv_note = f"Elemental K ({available_k_kg_ha} kg/ha) converted to K2O ({active_k_kg_ha} kg/ha) via factor 1.20"
        else:
            raise ValueError(f"Invalid potassium unit '{k_unit}'. Expected 'K2O' or 'K'.")

        # Soil test rating class
        # ICAR / State SHC standard ranges:
        # N: Low < 280, Medium 280-560, High > 560 kg/ha
        # P2O5: Low < 23.0, Medium 23.0-56.0, High > 56.0 kg/ha (Correction 1)
        # K2O: Low < 145, Medium 145-336, High > 336 kg/ha
        if available_n_kg_ha < 280.0:
            n_rating = "Low (<280 kg/ha)"
            n_adj_pct = 0.25
        elif available_n_kg_ha <= 560.0:
            n_rating = "Medium (280-560 kg/ha)"
            n_adj_pct = 0.0
        else:
            n_rating = "High (>560 kg/ha)"
            n_adj_pct = -0.25

        if active_p_kg_ha < 23.0:
            p_rating = "Low (<23 kg/ha P2O5)"
            p_adj_pct = 0.25
        elif active_p_kg_ha <= 56.0:
            p_rating = "Medium (23-56 kg/ha P2O5)"
            p_adj_pct = 0.0
        else:
            p_rating = "High (>56 kg/ha P2O5)"
            p_adj_pct = -0.25

        if active_k_kg_ha < 145.0:
            k_rating = "Low (<145 kg/ha K2O)"
            k_adj_pct = 0.25
        elif active_k_kg_ha <= 336.0:
            k_rating = "Medium (145-336 kg/ha K2O)"
            k_adj_pct = 0.0
        else:
            k_rating = "High (>336 kg/ha K2O)"
            k_adj_pct = -0.25

        methodology = "ICAR STCR Soil Test Rating Adjustment"
        scientific_authority = "ICAR All India Coordinated Research Project on STCR (AICRP-STCR) & State Agricultural University Guidelines"
        equation_metadata = None

        # Check if Targeted Yield Equation applies
        targeted_crop_dict = cls.AICRP_STCR_TARGETED_EQUATIONS.get(crop_name)
        if target_yield_q_ha is not None and target_yield_q_ha > 0:
            if targeted_crop_dict:
                reg_raw = (region_or_state or "").strip().lower()
                eq_spec = None
                # Substring-based region matching
                for k, spec in targeted_crop_dict.items():
                    if k != "default" and (k in reg_raw or reg_raw in k or ("andhra" in reg_raw and "andhra" in k) or ("karnataka" in reg_raw and "karnataka" in k) or ("chhattisgarh" in reg_raw and "chhattisgarh" in k)):
                        eq_spec = spec
                        break
                if not eq_spec:
                    eq_spec = targeted_crop_dict.get("default")
                if eq_spec:
                    methodology = "ICAR AICRP-STCR Targeted Yield Equation"
                    scientific_authority = eq_spec["source"]
                    t_min, t_max = eq_spec["target_range"]
                    clamped_t = max(t_min, min(t_max, target_yield_q_ha))
                    clamping_notice = None
                    if target_yield_q_ha < t_min:
                        clamping_notice = f"Yield target {target_yield_q_ha} q/ha is below experimental calibration minimum ({t_min} q/ha); clamped to {t_min} q/ha."
                    elif target_yield_q_ha > t_max:
                        clamping_notice = f"Yield target {target_yield_q_ha} q/ha exceeds agronomic calibration maximum ({t_max} q/ha); clamped to {t_max} q/ha."

                    coeffs = eq_spec["coeffs"]
                    raw_n = coeffs["N"][0] * clamped_t - coeffs["N"][1] * available_n_kg_ha
                    raw_p = coeffs["P2O5"][0] * clamped_t - coeffs["P2O5"][1] * active_p_kg_ha
                    raw_k = coeffs["K2O"][0] * clamped_t - coeffs["K2O"][1] * active_k_kg_ha

                    # Non-negative constraint (agronomic floor: soil has sufficient reserve)
                    adj_n = max(0.0, round(raw_n, 1))
                    adj_p = max(0.0, round(raw_p, 1))
                    adj_k = max(0.0, round(raw_k, 1))

                    equation_metadata = {
                        "status": "CALIBRATED_TARGETED_YIELD_APPLIED",
                        "source": eq_spec["source"],
                        "soil_type": eq_spec["soil_type"],
                        "target_yield_q_ha_requested": target_yield_q_ha,
                        "target_yield_q_ha_applied": clamped_t,
                        "target_range_q_ha": list(eq_spec["target_range"]),
                        "clamping_notice": clamping_notice,
                        "equations": {
                            "N": f"FN = {coeffs['N'][0]}*T - {coeffs['N'][1]}*SN",
                            "P2O5": f"FP2O5 = {coeffs['P2O5'][0]}*T - {coeffs['P2O5'][1]}*SP",
                            "K2O": f"FK2O = {coeffs['K2O'][0]}*T - {coeffs['K2O'][1]}*SK"
                        },
                        "raw_calculated_nutrients_kg_ha": {
                            "N": round(raw_n, 1),
                            "P2O5": round(raw_p, 1),
                            "K2O": round(raw_k, 1)
                        }
                    }
                else:
                    # Calibration not available for region
                    warning_msg = (
                        f"Targeted-yield STCR equation is not calibrated for {crop_name} in {region_or_state or 'this region'}. "
                        f"Targeted-yield calculation unavailable; provided State Package of Practices rating-class adjustment on standard recommended base dose as alternative."
                    )
                    methodology = "State Package of Practices Rating Class Adjustment (Targeted Yield Unavailable)"
                    equation_metadata = {
                        "status": "UNAVAILABLE_FOR_REGION",
                        "warning": warning_msg,
                        "requested_target_yield_q_ha": target_yield_q_ha
                    }
                    base = base_doses.get(crop_name, {"N": 100.0, "P": 50.0, "K": 40.0})
                    adj_n = max(0.0, round(base["N"] * (1.0 + n_adj_pct), 1))
                    adj_p = max(0.0, round(base["P"] * (1.0 + p_adj_pct), 1))
                    adj_k = max(0.0, round(base["K"] * (1.0 + k_adj_pct), 1))
            else:
                # Correction 3: Calibration not available for crop
                warning_msg = (
                    f"Targeted-yield STCR equation is not calibrated for {crop_name} in {region_or_state or 'this region'}. "
                    f"Targeted-yield calculation unavailable; provided State Package of Practices rating-class adjustment on standard recommended base dose as alternative."
                )
                methodology = "State Package of Practices Rating Class Adjustment (Targeted Yield Unavailable)"
                equation_metadata = {
                    "status": "UNAVAILABLE_FOR_CROP",
                    "warning": warning_msg,
                    "requested_target_yield_q_ha": target_yield_q_ha
                }
                base = base_doses.get(crop_name, {"N": 100.0, "P": 50.0, "K": 40.0})
                adj_n = max(0.0, round(base["N"] * (1.0 + n_adj_pct), 1))
                adj_p = max(0.0, round(base["P"] * (1.0 + p_adj_pct), 1))
                adj_k = max(0.0, round(base["K"] * (1.0 + k_adj_pct), 1))
        else:
            base = base_doses.get(crop_name, {"N": 100.0, "P": 50.0, "K": 40.0})
            adj_n = max(0.0, round(base["N"] * (1.0 + n_adj_pct), 1))
            adj_p = max(0.0, round(base["P"] * (1.0 + p_adj_pct), 1))
            adj_k = max(0.0, round(base["K"] * (1.0 + k_adj_pct), 1))

        # Commercial Fertilizer Calculations
        # 1. DAP supplies 46% P2O5 and 18% N
        dap_kg_ha = round(adj_p / 0.46, 1) if adj_p > 0 else 0.0
        n_from_dap = round(dap_kg_ha * 0.18, 1)
        remaining_n = max(0.0, round(adj_n - n_from_dap, 1))

        # 2. Neem-Coated Urea supplies 46% N
        urea_kg_ha = round(remaining_n / 0.46, 1) if remaining_n > 0 else 0.0

        # 3. MOP supplies 60% K2O
        mop_kg_ha = round(adj_k / 0.60, 1) if adj_k > 0 else 0.0

        # 4. Zinc Sulfate Heptahydrate (Correction 2: Conditional on DTPA-extractable Zinc)
        # Critical deficiency limit in Indian soils: 0.8 mg/kg (DTPA extractable Zn)
        if available_zinc is not None:
            if available_zinc < 0.8:
                zn_kg_ha = 25.0
                zn_status = f"Deficient ({available_zinc} mg/kg < 0.8 mg/kg critical limit); 25 kg/ha ZnSO4 required"
            else:
                zn_kg_ha = 0.0
                zn_status = f"Adequate ({available_zinc} mg/kg >= 0.8 mg/kg critical limit); no basal ZnSO4 required"
        else:
            zn_kg_ha = None
            zn_status = "Not assessed — soil zinc test required"

        # Split application schedule based on crop
        zn_split_str = f" + Zinc Sulfate ({zn_kg_ha} kg/ha)" if zn_kg_ha and zn_kg_ha > 0 else ""
        if "Rice" in crop_name or "Paddy" in crop_name:
            u_basal = round(urea_kg_ha / 3.0, 1)
            u_tillering = round(urea_kg_ha / 3.0, 1)
            u_panicle = round(urea_kg_ha - u_basal - u_tillering, 1)
            split_schedule = {
                "basal_at_transplanting": f"All DAP ({dap_kg_ha} kg/ha) + All MOP ({mop_kg_ha} kg/ha){zn_split_str} + 1/3 Urea ({u_basal} kg/ha)",
                "first_top_dress_tillering": f"1/3 Urea ({u_tillering} kg/ha) at active tillering (21 DAT)",
                "second_top_dress_panicle": f"1/3 Urea ({u_panicle} kg/ha) at panicle initiation (45 DAT)"
            }
        elif "Maize" in crop_name:
            u_basal = round(urea_kg_ha / 3.0, 1)
            u_knee = round(urea_kg_ha / 3.0, 1)
            u_tassel = round(urea_kg_ha - u_basal - u_knee, 1)
            split_schedule = {
                "basal_at_sowing": f"All DAP ({dap_kg_ha} kg/ha) + All MOP ({mop_kg_ha} kg/ha){zn_split_str} + 1/3 Urea ({u_basal} kg/ha)",
                "first_top_dress_knee_high": f"1/3 Urea ({u_knee} kg/ha) at knee-high stage (30 DAS)",
                "second_top_dress_tasseling": f"1/3 Urea ({u_tassel} kg/ha) at tasseling stage (55 DAS)"
            }
        elif "Urad" in crop_name or "Moong" in crop_name or "Pulses" in crop_name:
            split_schedule = {
                "basal_at_sowing": f"All DAP ({dap_kg_ha} kg/ha) + All MOP ({mop_kg_ha} kg/ha){zn_split_str} + Urea ({urea_kg_ha} kg/ha) placed in seed furrow; inoculate seed with Rhizobium"
            }
        else:
            split_schedule = {
                "basal_at_sowing": f"All DAP ({dap_kg_ha} kg/ha) + All MOP ({mop_kg_ha} kg/ha){zn_split_str} + 1/2 Urea ({round(urea_kg_ha*0.5, 1)} kg/ha)",
                "top_dress_vegetative": f"1/2 Urea ({round(urea_kg_ha*0.5, 1)} kg/ha) 30 days after sowing"
            }

        return {
            "crop_name": crop_name,
            "methodology": methodology,
            "soil_test_values_kg_ha": {
                "available_n": available_n_kg_ha,
                "available_p": active_p_kg_ha,
                "available_k": active_k_kg_ha,
                "input_p_raw": available_p_kg_ha,
                "input_k_raw": available_k_kg_ha,
                "p_unit": p_unit_norm,
                "k_unit": k_unit_norm,
                "p_conversion_note": p_conv_note,
                "k_conversion_note": k_conv_note,
                "available_zinc_mg_kg": available_zinc,
                "zinc_status": zn_status
            },
            "nutrient_ratings": {
                "nitrogen": n_rating,
                "phosphorus": p_rating,
                "potassium": k_rating
            },
            "adjusted_requirement_kg_ha": {
                "N": adj_n,
                "P2O5": adj_p,
                "K2O": adj_k
            },
            "fertilizer_prescription_kg_ha": {
                "dap_kg_ha": dap_kg_ha,
                "n_from_dap_kg_ha": n_from_dap,
                "remaining_n_kg_ha": remaining_n,
                "urea_kg_ha": urea_kg_ha,
                "mop_kg_ha": mop_kg_ha,
                "zinc_sulfate_kg_ha": zn_kg_ha,
                "zinc_status": zn_status
            },
            "targeted_yield_equation_details": equation_metadata,
            "split_schedule": split_schedule,
            "scientific_authority": scientific_authority
        }

        return {
            "crop_name": crop_name,
            "methodology": methodology,
            "soil_test_values_kg_ha": {
                "available_n": available_n_kg_ha,
                "available_p": available_p_kg_ha,
                "available_k": available_k_kg_ha
            },
            "nutrient_ratings": {
                "nitrogen": n_rating,
                "phosphorus": p_rating,
                "potassium": k_rating
            },
            "adjusted_requirement_kg_ha": {
                "N": adj_n,
                "P2O5": adj_p,
                "K2O": adj_k
            },
            "fertilizer_prescription_kg_ha": {
                "dap_kg_ha": dap_kg_ha,
                "n_from_dap_kg_ha": n_from_dap,
                "remaining_n_kg_ha": remaining_n,
                "urea_kg_ha": urea_kg_ha,
                "mop_kg_ha": mop_kg_ha,
                "zinc_sulfate_kg_ha": zn_kg_ha
            },
            "targeted_yield_equation_details": equation_metadata,
            "split_schedule": split_schedule,
            "scientific_authority": scientific_authority
        }

    @staticmethod
    def _normalized_hazard_weight(
        trigger: Optional[Dict[str, Any]],
        fallback_value: Optional[float] = None,
        value_scale: float = 100.0,
    ) -> float:
        if not isinstance(trigger, dict) or trigger.get("triggered") is not True:
            return 0.0

        for key in ("risk_weight", "weight", "risk_percentage", "score_percentage"):
            value = trigger.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                scale = 100.0 if key.endswith("percentage") else 1.0
                return min(1.0, max(0.0, float(value) / scale))

        observed = trigger.get("observed_percentage", fallback_value)
        if isinstance(observed, (int, float)) and not isinstance(observed, bool):
            return min(1.0, max(0.0, float(observed) / value_scale))

        spi = trigger.get("spi_3_month")
        if isinstance(spi, (int, float)) and not isinstance(spi, bool):
            return min(1.0, max(0.0, abs(min(0.0, float(spi))) / 3.0))
        return 1.0

    @classmethod
    def evaluate_recommendations(
        cls,
        soil_moisture: Optional[float],
        soil_ph: Optional[float],
        nitrogen: Optional[float],
        flood_pct: Optional[float],
        ec_salinity: Optional[float],
        soil_condition: str,
        satellite_status: str = "SUCCESS",
        available_nitrogen: Optional[float] = None,
        available_phosphorus: Optional[float] = None,
        available_potassium: Optional[float] = None,
        organic_matter: Optional[float] = None,
        data_origin: str = "modeled",
        clay_percent: Optional[float] = None,
        season: Optional[str] = None,
        target_yield_q_ha: Optional[float] = None,
        region_or_state: Optional[str] = None,
        available_zinc: Optional[float] = None,
        p_unit: str = "P2O5",
        k_unit: str = "K2O",
        anomaly_triggers: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Agronomic Rule-Based Suitability Guidance Engine with ICAR STCR Integration.
        Evaluates heuristic suitability thresholds without substituting missing
        sensor or laboratory parameters with favorable defaults.
        """
        has_any_soil_data = any(v is not None for v in [soil_moisture, soil_ph, nitrogen, ec_salinity, available_nitrogen])
        has_active_hazard = any(
            isinstance(trigger, dict) and trigger.get("triggered") is True
            for trigger in (anomaly_triggers or {}).values()
        )
        has_valid_satellite = (flood_pct is not None and satellite_status == "SUCCESS")

        if not has_any_soil_data and not has_valid_satellite and not has_active_hazard:
            return {
                "engine_type": "Rule-Based Agronomic Suitability Guidance (Heuristic Thresholds)",
                "is_validated_prediction": False,
                "is_stcr_prescription": False,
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

        has_lab_npk = (
            available_nitrogen is not None and
            available_phosphorus is not None and
            available_potassium is not None
        )

        # 1. Evaluate Data Completeness & Quality Dimensions
        measured_variables = []
        missing_variables = []

        if soil_moisture is not None:
            measured_variables.append("soil_moisture")
        else:
            missing_variables.append("soil_moisture")

        if soil_ph is not None:
            measured_variables.append("soil_ph")
        else:
            missing_variables.append("soil_ph")

        if ec_salinity is not None:
            measured_variables.append("ec_salinity")
        else:
            missing_variables.append("ec_salinity")

        if available_nitrogen is not None or nitrogen is not None:
            measured_variables.append("nitrogen")
        else:
            missing_variables.append("nitrogen")

        if available_phosphorus is not None:
            measured_variables.append("phosphorus")
        else:
            missing_variables.append("phosphorus")

        if available_potassium is not None:
            measured_variables.append("potassium")
        else:
            missing_variables.append("potassium")

        telemetry_count = len(measured_variables)

        # Preserve the caller-provided source for transparent evaluation metadata.
        source_label = (data_origin or "unspecified").strip()

        # Confidence level & max score cap based on data completeness
        if has_lab_npk and soil_ph is not None and soil_moisture is not None and ec_salinity is not None:
            confidence_level = "High"
            score_cap = 99.0
            evaluation_basis = "Comprehensive Laboratory & Sensor Telemetry"
        elif telemetry_count >= 3:
            confidence_level = "Moderate (Pedotransfer & Weather Model)"
            score_cap = 88.0
            evaluation_basis = "Modeled Telemetry (SoilGrids Pedotransfer & Open-Meteo; dataset source not separately identified)"
        else:
            # Low / Partial telemetry (e.g. only moisture or only pH)
            confidence_level = "Provisional / Low Telemetry"
            score_cap = 65.0
            evaluation_basis = f"Partial Telemetry ({', '.join(measured_variables) if measured_variables else 'None'}; unverified: {', '.join(missing_variables)})"

        # Season handling: evaluate unknown vs specified
        is_season_specified = bool(season and season.strip().lower() not in ["any", "all", "all-season", "unspecified", "none"])
        season_norm = season.strip().lower() if is_season_specified else None
        season_status_msg = f"Target Sowing Season: {season}" if is_season_specified else "Season unassigned — evaluating season-flexible crops only with provisional advisory"

        # Geographic region normalization
        reg_raw = (region_or_state or "").strip().lower()
        anomaly_triggers = anomaly_triggers or {}
        drought_active = any(
            isinstance(trigger, dict) and trigger.get("triggered") is True
            for name, trigger in anomaly_triggers.items()
            if "drought" in name.lower()
        )
        heavy_rain_active = any(
            isinstance(trigger, dict) and trigger.get("triggered") is True
            for name, trigger in anomaly_triggers.items()
            if "rain" in name.lower()
        )
        flood_trigger = anomaly_triggers.get("flood")
        drought_trigger = next(
            (
                trigger
                for name, trigger in anomaly_triggers.items()
                if "drought" in name.lower() and isinstance(trigger, dict)
            ),
            None,
        )
        flood_weight = max(
            min(1.0, max(0.0, (flood_pct or 0.0) / 100.0)),
            cls._normalized_hazard_weight(flood_trigger, flood_pct),
        )
        drought_weight = cls._normalized_hazard_weight(drought_trigger)
        soil_context_factors = []
        if soil_ph is not None:
            soil_context_factors.append(f"measured/modelled soil pH {soil_ph:.2f}")
        if soil_moisture is not None:
            soil_context_factors.append(f"soil moisture {soil_moisture:.1f}%")
        if available_nitrogen is not None:
            soil_context_factors.append(
                f"laboratory available nitrogen {available_nitrogen:.1f} kg/ha"
            )
        elif nitrogen is not None:
            soil_context_factors.append(
                f"SoilGrids/modelled total nitrogen {nitrogen:.1f} cg/kg"
            )

        recommended_crops = []
        crops_to_avoid = []

        for crop in cls.CROPS_CATALOG:
            score = 100.0
            rejection_reasons = []
            provisional_warnings = []
            weighted_hazard_reasons = []
            crop_name = crop["name"]

            flood_sensitivity = {
                "very_high": 0.1,
                "high": 0.2,
                "moderate": 0.5,
                "moderate_hardy": 0.45,
                "low_to_medium": 0.75,
                "moderate_sensitive": 0.85,
                "raised_bed_tolerant": 0.6,
                "low": 1.0,
                "very_sensitive": 1.0,
                "salinity_tolerant_low_water": 0.35,
            }.get(crop["flood_tolerance"], 0.5)
            flood_penalty = round(20.0 * flood_weight * flood_sensitivity, 1)
            if flood_penalty:
                score -= flood_penalty
                weighted_hazard_reasons.append(
                    f"Flood risk weight {flood_weight:.2f} applies a "
                    f"{flood_penalty:.1f}-point crop-tolerance penalty."
                )

            water_requirement = crop.get("water_requirement", "").lower()
            water_demand = (
                1.0 if any(term in water_requirement for term in ("very high", "high (", "standing water"))
                else 0.25 if "low" in water_requirement
                else 0.6
            )
            drought_penalty = round(20.0 * drought_weight * water_demand, 1)
            if drought_penalty:
                score -= drought_penalty
                weighted_hazard_reasons.append(
                    f"Drought risk weight {drought_weight:.2f} applies a "
                    f"{drought_penalty:.1f}-point water-demand penalty."
                )

            # Hard Constraint 1: Flood Inundation & Standing Water
            if flood_pct is not None and flood_pct > 25.0:
                if crop["flood_tolerance"] in ["very_sensitive", "low", "low_to_medium", "moderate_sensitive", "moderate"]:
                    rejection_reasons.append(
                        f"Active standing water / severe flood inundation ({flood_pct:.1f}%) induces rapid root hypoxia and collar rot in flood-vulnerable root systems. Strictly uncultivable under current waterlogging."
                    )
                    score = 0.0
            elif flood_pct is not None and flood_pct > 0.0:
                # Acute hypoxia sensitivity for Maize
                if crop_name == "Maize / Corn (Short-duration hybrid)":
                    rejection_reasons.append(
                        f"Waterlogging & Hypoxia Sensitivity: Maize is extremely sensitive to standing water ({flood_pct:.1f}% flood inundation); rapid root hypoxia destroys root respiration within 24-48 hours. Requires raised-bed cultivation on completely drained, aerated soil."
                    )
                    score = min(score, 25.0)

            if drought_active and drought_penalty:
                provisional_warnings.append(
                    weighted_hazard_reasons[-1]
                )
            if heavy_rain_active and crop["flood_tolerance"] in (
                "very_sensitive", "low", "low_to_medium", "moderate_sensitive"
            ):
                score -= 12.0
                provisional_warnings.append(
                    "Active polygon heavy-rain trigger reduces suitability for waterlogging-sensitive crops."
                )

            # Hard Constraint 2: Severe Soil Moisture Waterlogging
            if soil_moisture is not None and soil_moisture > 38.0:
                if crop["flood_tolerance"] in ["very_sensitive", "low", "low_to_medium", "moderate_sensitive"]:
                    rejection_reasons.append(
                        f"Excessive soil moisture ({soil_moisture:.1f}% volumetric) creates anaerobic root zone conditions, strictly precluding non-aerenchymous crops."
                    )
                    score = 0.0

            # Hard Constraint 3: Soil Salinity / Osmotic Stress
            if ec_salinity is not None and ec_salinity > crop["max_salinity"]:
                rejection_reasons.append(
                    f"Soil salinity ({ec_salinity:.2f} dS/m) exceeds physiological tolerance threshold ({crop['max_salinity']} dS/m), risking severe osmotic dehydration and crop failure."
                )
                score = min(score, 35.0)
            elif ec_salinity is not None and ec_salinity > 3.0 and crop_name == "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)":
                rejection_reasons.append(
                    f"Osmotic / Salinity Stress: Swarna-Sub1 possesses submergence tolerance (SUB1 QTL) but lacks salt tolerance (Saltol QTL); soil salinity ({ec_salinity:.2f} dS/m) exceeds the 3.0 dS/m threshold for non-halophytic paddy (ICAR-CSSRI Karnal; dedicated coastal halophytes like CSR-36/Pokkali required)."
                )
                score = min(score, 30.0)

            # Hard Constraint 4: Soil pH Boundary
            if soil_ph is not None:
                is_calcareous_tract = any(v in (soil_condition or "").lower() for v in ["calcareous", "vertisol", "black cotton"]) or any(v in reg_raw for v in ["ballari", "bellary", "bijapur", "raichur"])
                effective_max_ph = crop["max_ph"]
                if is_calcareous_tract and crop_name in ["Maize / Corn (Short-duration hybrid)", "Green Gram / Moong (Short Duration Catch Crop)", "Black Gram / Urad (Residual Moisture Pulses)"]:
                    effective_max_ph = max(effective_max_ph, 8.3)

                if soil_ph < crop["min_ph"]:
                    rejection_reasons.append(
                        f"Acidic soil pH ({soil_ph:.2f}) limits nutrient uptake (minimum threshold {crop['min_ph']})."
                    )
                    score = min(score, 40.0)
                elif soil_ph > effective_max_ph:
                    rejection_reasons.append(
                        f"Alkaline soil pH ({soil_ph:.2f}) exceeds crop tolerance (maximum threshold {crop['max_ph']})."
                    )
                    score = min(score, 40.0)

            # Crop-Specific Physical Soil Constraint: Groundnut in heavy clay / wet alluvium
            if crop_name == "Groundnut / Peanut":
                is_heavy_clay = (clay_percent is not None and clay_percent > 35.0) or ("Vertisol" in soil_condition) or ("Heavy Clay" in soil_condition) or ("Black Cotton" in soil_condition) or ("Moist Alluvium" in soil_condition) or ("alluvium" in (soil_condition or "").lower() and any(d in reg_raw for d in ["delta", "krishna", "godavari"]))
                if (soil_moisture is not None and soil_moisture > 26.0) or (flood_pct is not None and flood_pct > 0.0) or is_heavy_clay:
                    rejection_reasons.append(
                        f"Groundnut requires loose, sandy friable soil for gynophore/peg penetration and pod formation; strictly unsuitable for heavy clay ({f'{clay_percent:.1f}% clay' if clay_percent is not None else 'heavy clay/vertisol'}), wet, or post-flood soil."
                    )
                    score = min(score, 30.0)

            # Crop-Specific Sensitivity: Soybean Root Hypoxia and Stagnant Water Incompatibility
            if crop_name == "Soybean":
                if (flood_pct is not None and flood_pct > 0.0) or (soil_moisture is not None and soil_moisture > 34.0):
                    rejection_reasons.append(
                        f"Waterlogging & Root Hypoxia Sensitivity: Soybean is strictly sensitive to standing water and excess soil moisture ({f'{soil_moisture:.1f}% moisture' if soil_moisture is not None else ''}{f', {flood_pct:.1f}% flood' if flood_pct is not None else ''}); anaerobic conditions destroy Bradyrhizobium nodules and cause Phytophthora/Rhizoctonia root rot within 48 hours (ICAR-IISR Indore)."
                    )
                    score = min(score, 20.0)

            # Crop-Specific Physical Soil Constraint: Finger Millet in heavy swelling-shrinking Vertisols
            if crop_name == "Finger Millet / Ragi":
                is_heavy_vertisol = (clay_percent is not None and clay_percent > 35.0) or any(v in (soil_condition or "").lower() for v in ["vertisol", "black cotton", "heavy clay"]) or any(v in reg_raw for v in ["malwa", "vidarbha", "hadoti", "vertisol", "chambal clay"])
                if is_heavy_vertisol:
                    rejection_reasons.append(
                        "Soil Texture Incompatibility: Finger Millet possesses a shallow, fibrous root system that suffers severe root shear from shrink-swell cracking and surface water stagnation in heavy deep Vertisols (ICAR-IIMR / UAS Dharwad)."
                    )
                    score = min(score, 25.0)

            # Crop-Specific Hydrology & Texture Constraint: Submergence Rice on Rainfed Light Soils or Dry Upland
            if crop_name == "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)":
                cond_l = (soil_condition or "").lower()
                is_laterite_or_coastal = ("laterite" in cond_l) or any(z in reg_raw for z in ["coastal", "konkan", "goa", "laterite"])
                is_upland_light_soil = (clay_percent is not None and clay_percent < 25.0) or ("alfisol" in cond_l) or ("sandy loam" in cond_l) or ("goradu" in cond_l) or ("red sandy" in cond_l)
                is_unflooded_upland = (flood_pct is None or flood_pct == 0.0)
                is_rainfed_or_dry = (soil_moisture is not None and soil_moisture < 28.0) or any(z in reg_raw for z in ["dry zone", "rainfed", "upland", "anantapur", "solapur", "coimbatore", "scarcity", "bengaluru", "karnataka", "dharwad", "anand"]) or ("alfisol" in cond_l)
                if not is_laterite_or_coastal and is_unflooded_upland and (is_upland_light_soil or is_rainfed_or_dry):
                    rejection_reasons.append(
                        f"Soil Hydrology Incompatibility: Swarna-Sub1 is an aerenchymous lowland submergence rice requiring continuous water stagnation, high water-holding clay, or flood submergence. Unsuited for rainfed, well-drained upland or low-moisture soils ({f'{soil_moisture:.1f}% moisture' if soil_moisture is not None else 'soil moisture not measured'}) without standing floodwater or dedicated wetland irrigation (ICAR-NRRI Cuttack / UAS Bengaluru Package of Practices)."
                    )
                    score = min(score, 25.0)

            # Regional Kharif Priority: In deep, healthy Vertisols (Malwa, Vidarbha, Hadoti, Northern Transition, Telangana),
            # full-season primary staples (Soybean, Maize) are prioritized over short-duration catch-crop pulses (Urad)
            if is_season_specified and season_norm == "kharif" and (flood_pct is None or flood_pct == 0.0):
                is_vertisol_tract = any(v in (soil_condition or "").lower() for v in ["vertisol", "black cotton", "heavy clay"]) or any(v in reg_raw for v in ["malwa", "vidarbha", "hadoti", "dharwad", "warangal", "vertisol"])
                if is_vertisol_tract and crop_name == "Black Gram / Urad (Residual Moisture Pulses)":
                    score = min(score, 82.0)

            # Correction 1: Sowing Season Constraint & Unknown Season Handling
            crop_seasons = [s.lower() for s in crop.get("preferred_seasons", [])]
            is_universal_season_crop = ("any" in crop_seasons)

            if is_season_specified:
                is_season_match = (is_universal_season_crop or any(season_norm in cs or cs in season_norm for cs in crop_seasons))
                if not is_season_match:
                    rejection_reasons.append(
                        f"Seasonal Incompatibility: {crop_name} is adapted to {', '.join(crop.get('preferred_seasons', []))} sowing; strictly unsuited for {season}."
                    )
                    score = min(score, 25.0)
            else:
                # Season is NOT provided: do not assume all-season suitability
                if not is_universal_season_crop:
                    provisional_warnings.append(
                        f"Sowing season unverified ({crop_name} requires {', '.join(crop.get('preferred_seasons', []))} sowing). Confirm local seasonal calendar before planting."
                    )
                    score = min(score, 70.0)

            # Correction 2: Geographic & Agro-Climatic Suitability Rules
            # ICAR Agro-Ecological Regional Guidelines:
            # - Mustard / Rapeseed: Prime Rabi oilseed in Northern / Indo-Gangetic Plains (UP, Bihar, Rajasthan, MP, Haryana, Punjab).
            #   In tropical peninsular south (AP, Karnataka, Tamil Nadu), warm winter precludes economic seed set.
            regional_status = "Verified / Universal Restorative"
            is_north_central_zone = any(z in reg_raw for z in ["uttar pradesh", "bihar", "rajasthan", "madhya pradesh", "haryana", "punjab", "indo-gangetic", "lucknow", "kanpur", "north", "uttarakhand", "tarai", "pantnagar", "dehradun"])
            is_peninsular_south = any(z in reg_raw for z in ["andhra", "karnataka", "tamil nadu", "kerala", "telangana", "krishna", "bapatla", "bengaluru", "konkan", "south", "thanjavur", "coimbatore", "anantapur", "dharwad", "mandya", "warangal", "solapur"])

            # Cold Indo-Gangetic Winter Rabi Agro-Climatic Exclusions (ICAR / SAU Guidelines)
            if is_season_specified and season_norm in ["rabi", "winter"] and is_north_central_zone:
                if crop_name == "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)":
                    rejection_reasons.append(
                        f"Seasonal & Agro-Climatic Incompatibility: Rice is a tropical C3 crop unsuited for North Indian Rabi winter ({region_or_state}); mean winter night temperatures (4–10°C) induce severe chilling injury, stunted vegetative growth, and spikelet sterility. Rabi rice (Boro/Dalua) is agronomically adapted exclusively to mild-winter eastern/southern coastal zones (ICAR-NRRI Cuttack)."
                    )
                    score = min(score, 25.0)
                    regional_status = "Unsupported in Cold North Indian Rabi (ICAR-NRRI)"
                elif crop_name == "Finger Millet / Ragi":
                    rejection_reasons.append(
                        f"Seasonal & Agro-Climatic Incompatibility: Finger Millet (Ragi) is a tropical C4 millet adapted to southern peninsular alfisols; strictly unsuited for cold winter Rabi in Indo-Gangetic plains ({region_or_state}; ICAR-IIMR)."
                    )
                    score = min(score, 25.0)
                    regional_status = "Unsupported in Cold North Indian Rabi (ICAR-IIMR)"
                elif crop_name == "Sesbania / Dhaincha (Green Manure Restorative Crop)":
                    rejection_reasons.append(
                        f"Seasonal Incompatibility: Sesbania is a warm-season restorative green manure requiring 25–35°C for vegetative growth and nodulation; dormant and unviable in cold North Indian Rabi winter ({region_or_state}; ICAR-CSSRI Karnal)."
                    )
                    score = min(score, 25.0)
                    regional_status = "Unsupported in Cold North Indian Rabi (ICAR-CSSRI)"
                elif crop_name in ["Black Gram / Urad (Residual Moisture Pulses)", "Green Gram / Moong (Short Duration Catch Crop)"]:
                    rejection_reasons.append(
                        f"Seasonal & Agro-Climatic Incompatibility: {crop_name} is a warm-season pulse grown in Kharif or Zaid (summer) in North India; winter chilling (<10°C) prevents vegetative growth and causes chilling necrosis (CSAUAT Kanpur / ICAR-IIPR Kanpur). Rabi pulses in UP/North India are Chickpea, Lentil, and Field Pea; Rabi Urad/Moong is adapted exclusively to warm peninsular coastal rice-fallow zones (ANGRAU/TNAU)."
                    )
                    score = min(score, 25.0)
                    regional_status = "Unsupported in Cold North Indian Rabi (CSAUAT / ICAR-IIPR)"
                elif crop_name == "Groundnut / Peanut":
                    rejection_reasons.append(
                        f"Seasonal & Agro-Climatic Incompatibility: Groundnut requires warm soil (>18°C) for germination and pegging; strictly unsuited for cold winter Rabi in North/Central Indo-Gangetic plains ({region_or_state}; ICAR-DGR). Rabi groundnut is cultivated exclusively in warm peninsular/southern coastal zones."
                    )
                    score = min(score, 20.0)
                    regional_status = "Unsupported in Cold North Indian Rabi (ICAR-DGR)"

            if reg_raw:
                if crop_name == "Mustard / Rapeseed (Oilseed)":
                    if is_peninsular_south and not is_north_central_zone:
                        rejection_reasons.append(
                            f"Geographic / Agro-Climatic Incompatibility: Mustard / Rapeseed is a temperate-to-subtropical winter crop requiring cool temperatures during pod filling; not agronomically adapted to tropical peninsular South India ({region_or_state})."
                        )
                        score = min(score, 30.0)
                        regional_status = "Unsupported in Tropical Peninsular South (ICAR Directorate of Rapeseed-Mustard Research)"
                    elif is_north_central_zone:
                        regional_status = "High Regional Suitability (Indo-Gangetic / Northern Plains Zone)"
                    else:
                        regional_status = f"Regional Suitability Unverified for {region_or_state}"
                elif crop_name == "Soybean":
                    if any(z in reg_raw for z in ["maharashtra", "madhya pradesh", "karnataka", "vertisol", "aurangabad", "vidarbha", "marathwada"]):
                        regional_status = "High Regional Suitability (ICAR Central & Southern Soybean Zone)"
                    elif any(z in reg_raw for z in ["andhra", "krishna", "delta"]):
                        regional_status = "Low / Marginal Suitability (Coastal Alluvium Fallow Pulse Preferred)"
                    else:
                        regional_status = f"Regional Suitability Unverified for {region_or_state}"
                elif crop_name == "Finger Millet / Ragi":
                    if any(z in reg_raw for z in ["karnataka", "andhra", "tamil nadu", "odisha", "bengaluru", "laterite", "red soil"]):
                        regional_status = "High Regional Suitability (Southern Peninsular Millet Zone)"
                    elif is_north_central_zone and regional_status == "Verified / Universal Restorative":
                        regional_status = "Marginal in Main Indo-Gangetic Alluvial Plains (Hilly Tracts Preferred)"
                    elif regional_status == "Verified / Universal Restorative":
                        regional_status = f"Regional Suitability Unverified for {region_or_state}"
                elif crop_name == "Groundnut / Peanut":
                    if any(z in reg_raw for z in ["andhra", "karnataka", "tamil nadu", "gujarat", "rayalaseema", "krishna"]):
                        regional_status = "High Regional Suitability (Peninsular & Western Groundnut Zone)"
                    else:
                        regional_status = f"Regional Suitability Unverified for {region_or_state}"
            else:
                regional_status = "Regional Suitability Unverified (No region/state specified)"

            # Graduated Penalties if not hard-rejected
            if not rejection_reasons:
                if soil_moisture is not None:
                    if soil_moisture > crop["max_moisture"]:
                        score -= (soil_moisture - crop["max_moisture"]) * 2.8
                    elif soil_moisture < crop["min_moisture"]:
                        score -= (crop["min_moisture"] - soil_moisture) * 2.5

                if soil_ph is not None:
                    if soil_ph < 6.0:
                        score -= (6.0 - soil_ph) * 10.0
                    elif soil_ph > 7.5:
                        score -= (soil_ph - 7.5) * 10.0

                if available_nitrogen is not None and available_nitrogen < 280.0:
                    nitrogen_penalty = min(8.0, (280.0 - available_nitrogen) * 0.02)
                    score -= nitrogen_penalty
                    provisional_warnings.append(
                        f"Low laboratory available nitrogen ({available_nitrogen:.1f} kg/ha) "
                        f"applies a {nitrogen_penalty:.1f}-point fertility adjustment."
                    )
                elif nitrogen is not None and available_nitrogen is None and nitrogen < 100.0:
                    nitrogen_penalty = min(8.0, (100.0 - nitrogen) * 0.08)
                    score -= nitrogen_penalty
                    provisional_warnings.append(
                        f"Low modelled total nitrogen ({nitrogen:.1f} cg/kg) "
                        f"applies a {nitrogen_penalty:.1f}-point fertility adjustment."
                    )

                if ec_salinity is not None and ec_salinity > (crop["max_salinity"] * 0.7):
                    score -= 10.0

                if flood_pct is not None and flood_pct > 10.0 and crop["flood_tolerance"] != "very_high":
                    score -= 15.0

                # Agronomic Soil Texture & Regional Nuance Adjustment (ICAR/TNAU/UAS Package of Practices):
                txt_upper = (soil_condition or "").strip().upper()
                is_groundnut_zone = is_peninsular_south or any(z in reg_raw for z in ["gujarat", "saurashtra", "junagadh", "rajkot", "amreli"])
                if crop_name == "Groundnut / Peanut" and is_groundnut_zone:
                    score += 2.5
                    if any(t in txt_upper for t in ["SL", "SANDY LOAM", "LOAMY SAND", "LOAM", "CALCAREOUS"]):
                        score += 2.2
                if is_peninsular_south:
                    if crop_name == "Finger Millet / Ragi":
                        score += 2.5
                        if any(t in txt_upper for t in ["SL", "SCL", "SANDY LOAM", "LOAM"]):
                            score += 1.2
                    elif crop_name == "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)":
                        if any(t in txt_upper for t in ["C", "SC", "CLAY", "SILTY CLAY", "HEAVY CLAY"]):
                            score += 2.5
                    elif crop_name == "Maize / Corn (Short-duration hybrid)":
                        score += 1.8
                        if available_nitrogen is not None and available_nitrogen > 180.0 and any(t in txt_upper for t in ["SL", "SCL", "LOAM"]):
                            score += 1.4
                    elif crop_name in ["Black Gram / Urad (Residual Moisture Pulses)", "Green Gram / Moong (Short Duration Catch Crop)"]:
                        score += 1.8
                        if any(t in txt_upper for t in ["SL", "SCL", "LOAM"]):
                            score += 0.8

            # Apply Season & Data Completeness Cap
            if not is_season_specified and not is_universal_season_crop:
                effective_cap = min(score_cap, 75.0)
            else:
                effective_cap = score_cap
            score = max(0.0, min(effective_cap, round(score, 1)))

            if score >= 55.0 and len(rejection_reasons) == 0:
                factors = []
                if soil_ph is not None:
                    ph_desc = "Optimal Neutral" if 6.5 <= soil_ph <= 7.5 else ("Slightly Acidic" if 5.8 <= soil_ph < 6.5 else ("Acidic" if soil_ph < 5.8 else "Slightly Alkaline"))
                    factors.append(f"pH {soil_ph:.1f} ({ph_desc})")
                if soil_moisture is not None:
                    factors.append(f"moisture {soil_moisture:.1f}% (tolerable window {crop['min_moisture']}-{crop['max_moisture']}%)")
                if flood_pct is not None and flood_pct > 0:
                    factors.append(f"flood tolerance '{crop['flood_tolerance']}' suitable for {flood_pct:.1f}% inundation")
                elif flood_pct == 0.0:
                    factors.append("field confirmed flood-free")
                if has_lab_npk:
                    factors.append(f"STCR laboratory fertility verified (Avail N: {available_nitrogen} kg/ha, P: {available_phosphorus} kg/ha, K: {available_potassium} kg/ha)")
                for context_factor in soil_context_factors:
                    if context_factor not in factors:
                        factors.append(context_factor)
                factors.extend(weighted_hazard_reasons)

                if missing_variables:
                    factors.append(f"unmeasured parameters: {', '.join(missing_variables)} (provisional rating)")

                factors_str = "; ".join(factors)
                season_note = f" Sowing Season: {season}." if is_season_specified else " Sowing season unverified."
                warn_str = (" Caution: " + " ".join(provisional_warnings)) if provisional_warnings else ""
                reason = f"Agronomically suitable (Rating: {score}% | {confidence_level}). Evaluated factors: {factors_str}.{season_note}{warn_str} Ecological niche: {crop['required_soil']}."

                recommended_crops.append({
                    "crop_name": crop_name,
                    "is_restorative_crop": crop.get("is_restorative_crop", False),
                    "crop_type": crop.get("crop_type", "primary_food_commercial"),
                    "suitability_score": score,
                    "is_recommended": True,
                    "confidence_level": confidence_level,
                    "evaluation_basis": evaluation_basis,
                    "regional_suitability_status": regional_status,
                    "reason": reason,
                    "required_soil_condition": crop["required_soil"],
                    "water_requirement": crop["water_requirement"],
                    "recovery_compatibility": crop["recovery_compatibility"],
                    "important_precautions": crop["precautions"],
                    "expected_growing_conditions": f"Suitable for {', '.join(crop.get('preferred_seasons', ['All-season']))} cropping; water profile: {crop['water_requirement'].split('(')[0].strip()}."
                })
            else:
                avoid_reason = "; ".join(rejection_reasons) if rejection_reasons else f"Suitability score too low ({score}%) under current evaluated soil condition."
                if soil_context_factors:
                    avoid_reason += " Soil context: " + "; ".join(soil_context_factors) + "."
                if weighted_hazard_reasons:
                    avoid_reason += " Weighted risks: " + " ".join(weighted_hazard_reasons)
                crops_to_avoid.append({
                    "crop_name": crop_name,
                    "is_restorative_crop": crop.get("is_restorative_crop", False),
                    "crop_type": crop.get("crop_type", "primary_food_commercial"),
                    "suitability_score": score,
                    "is_recommended": False,
                    "confidence_level": confidence_level,
                    "evaluation_basis": evaluation_basis,
                    "regional_suitability_status": regional_status,
                    "reason": avoid_reason,
                    "required_soil_condition": crop["required_soil"],
                    "water_requirement": crop["water_requirement"],
                    "recovery_compatibility": crop["recovery_compatibility"],
                    "important_precautions": crop["precautions"]
                })

        recommended_crops.sort(key=lambda x: x["suitability_score"], reverse=True)
        crops_to_avoid.sort(key=lambda x: x["suitability_score"])

        # Determine primary crop for fertilizer prescription
        # Partition primary food/commercial crops from green-manure / restorative crops
        primary_crops = [c for c in recommended_crops if not c.get("is_restorative_crop", False)]
        restorative_crops = [c for c in recommended_crops if c.get("is_restorative_crop", False)]

        # Determine primary crop for fertilizer prescription from primary commercial crops
        if primary_crops:
            primary_crop = primary_crops[0]["crop_name"]
        elif recommended_crops:
            primary_crop = recommended_crops[0]["crop_name"]
        else:
            primary_crop = "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)"

        # Maintain primary crops at top of recommended_crops list so restorative green manures do not eclipse commercial crops
        recommended_crops = primary_crops + restorative_crops

        stcr_meta = None
        if has_lab_npk:
            stcr_meta = cls.calculate_stcr_prescription(
                crop_name=primary_crop,
                available_n_kg_ha=available_nitrogen,
                available_p_kg_ha=available_phosphorus,
                available_k_kg_ha=available_potassium,
                flood_pct=flood_pct,
                target_yield_q_ha=target_yield_q_ha,
                region_or_state=region_or_state,
                available_zinc=available_zinc,
                p_unit=p_unit,
                k_unit=k_unit
            )

        # Generate Fertilizer & Amendment Recommendations
        fertilizers = cls._generate_fertilizers(
            moisture=soil_moisture,
            ph=soil_ph,
            nitrogen=nitrogen,
            salinity=ec_salinity,
            flood_pct=flood_pct,
            available_nitrogen=available_nitrogen,
            available_phosphorus=available_phosphorus,
            available_potassium=available_potassium,
            target_crop=primary_crop,
            available_zinc=available_zinc,
            p_unit=p_unit,
            k_unit=k_unit
        )

        # Generate Practical Drainage & Soil Aeration Guidelines
        drainage_recs = cls._generate_drainage_guides(soil_moisture, flood_pct, soil_condition)

        # Generate Fertility Restoration Actions
        fertility_recs = cls._generate_fertility_restoration(nitrogen, soil_ph, flood_pct)

        # Generate Disease and Pest Risk Matrix
        disease_risks = cls._generate_disease_risks(soil_moisture, flood_pct, soil_condition)

        return {
            "engine_type": "Rule-Based Agronomic Suitability Guidance (Heuristic Thresholds & ICAR STCR)",
            "is_validated_prediction": False,
            "is_stcr_prescription": has_lab_npk,
            "stcr_prescription_details": stcr_meta,
            "recommended_crops": recommended_crops,
            "primary_crops": primary_crops,
            "restorative_crops": restorative_crops,
            "crops_to_avoid": crops_to_avoid,
            "fertilizers": fertilizers,
            "drainage_recommendations": drainage_recs,
            "fertility_restoration": fertility_recs,
            "disease_risks": disease_risks,
            "evaluation_metadata": {
                "confidence_level": confidence_level,
                "evaluation_basis": evaluation_basis,
                "data_origin": source_label,
                "score_cap": score_cap,
                "telemetry_count": telemetry_count,
                "measured_variables": measured_variables,
                "missing_variables": missing_variables,
                "season_applied": season if is_season_specified else "Unassigned (Evaluating season-flexible crops with provisional advisory)",
                "region_applied": region_or_state or "Unspecified",
                "hazard_weights": {
                    "flood": flood_weight,
                    "drought": drought_weight,
                },
                "soil_inputs": {
                    "soil_ph": soil_ph,
                    "soil_moisture_percent": soil_moisture,
                    "nitrogen": nitrogen,
                    "available_nitrogen_kg_ha": available_nitrogen,
                },
            },
            "disclaimer": (
                "Rule-based agronomic suitability guidance based on heuristic environmental thresholds. "
                "Specialized Post-Flood & Restorative Cropping Catalog (10 Crops). Not a comprehensive all-India crop catalog. "
                "Conduct accredited laboratory soil testing and consult local KVK / Package of Practices for field validation."
            )
        }

    @classmethod
    def _generate_fertilizers(
        cls,
        moisture: Optional[float],
        ph: Optional[float],
        nitrogen: Optional[float],
        salinity: Optional[float],
        flood_pct: Optional[float],
        available_nitrogen: Optional[float] = None,
        available_phosphorus: Optional[float] = None,
        available_potassium: Optional[float] = None,
        target_crop: str = "Submergence-Tolerant Rice / Paddy (e.g. Swarna-Sub1)",
        available_zinc: Optional[float] = None,
        p_unit: str = "P2O5",
        k_unit: str = "K2O"
    ) -> List[Dict[str, str]]:
        recs = []

        has_lab_npk = (
            available_nitrogen is not None and
            available_phosphorus is not None and
            available_potassium is not None
        )

        if has_lab_npk:
            # Generate genuine ICAR STCR commercial fertilizer prescription
            stcr_meta = cls.calculate_stcr_prescription(
                crop_name=target_crop,
                available_n_kg_ha=available_nitrogen,
                available_p_kg_ha=available_phosphorus,
                available_k_kg_ha=available_potassium,
                flood_pct=flood_pct,
                available_zinc=available_zinc,
                p_unit=p_unit,
                k_unit=k_unit
            )

            p_details = stcr_meta["fertilizer_prescription_kg_ha"]
            sched = stcr_meta["split_schedule"]

            # 1. Di-Ammonium Phosphate (DAP)
            recs.append({
                "title": f"Di-Ammonium Phosphate (DAP 18-46-0): {p_details['dap_kg_ha']} kg/ha",
                "category": "Mineral Chemical Fertilizer (Phosphorus & Basal N)",
                "why_needed": (
                    f"ICAR STCR Prescription for {target_crop}: Soil test available P is {stcr_meta['soil_test_values_kg_ha']['available_p']} kg/ha P2O5 ({stcr_meta['nutrient_ratings']['phosphorus']}). "
                    f"Supplies target {stcr_meta['adjusted_requirement_kg_ha']['P2O5']} kg/ha P2O5 and contributes {p_details['n_from_dap_kg_ha']} kg/ha basal N."
                ),
                "soil_problem_addressed": "Plant-available phosphorus requirement and early root development.",
                "suggested_timing": "Apply 100% basal at the time of final harrowing / sowing; place 5cm below seed furrow.",
                "precautions": "Do not mix directly with zinc sulfate heptahydrate in the same slurry to prevent insoluble zinc phosphate precipitate formation."
            })

            # 2. Neem-Coated Urea
            sched_str = "; ".join(f"{k.replace('_', ' ').capitalize()}: {v}" for k, v in sched.items() if "Urea" in v or "top" in k)
            recs.append({
                "title": f"Neem-Coated Urea (46% N): {p_details['urea_kg_ha']} kg/ha",
                "category": "Mineral Chemical Fertilizer (Nitrogen)",
                "why_needed": (
                    f"ICAR STCR Prescription: Soil test available N is {available_nitrogen} kg/ha ({stcr_meta['nutrient_ratings']['nitrogen']}). "
                    f"Target N is {stcr_meta['adjusted_requirement_kg_ha']['N']} kg/ha. Accounting for {p_details['n_from_dap_kg_ha']} kg N from DAP, "
                    f"remaining {p_details['remaining_n_kg_ha']} kg N is supplied via neem-coated urea."
                ),
                "soil_problem_addressed": "Crop vegetative vigor, chlorophyll synthesis, and biomass development.",
                "suggested_timing": sched_str if sched_str else "Apply in 2-3 split doses across active crop growth stages.",
                "precautions": "Never apply urea onto standing water or saturated un-aerated mud. Apply after surface water has drained to minimize denitrification and leaching loss."
            })

            # 3. Muriate of Potash (MOP)
            recs.append({
                "title": f"Muriate of Potash (MOP 60% K2O): {p_details['mop_kg_ha']} kg/ha",
                "category": "Mineral Chemical Fertilizer (Potassium)",
                "why_needed": (
                    f"ICAR STCR Prescription: Soil test available K is {stcr_meta['soil_test_values_kg_ha']['available_k']} kg/ha K2O ({stcr_meta['nutrient_ratings']['potassium']}). "
                    f"Supplies target {stcr_meta['adjusted_requirement_kg_ha']['K2O']} kg/ha K2O to enhance stress tolerance, stem strength, and lodging resistance."
                ),
                "soil_problem_addressed": "Cell wall structural integrity, osmotic regulation, and disease resistance.",
                "suggested_timing": "Apply 100% basal during final land preparation.",
                "precautions": "Incorporate thoroughly into root zone; avoid surface broadcasting without light tillage."
            })

            # 4. Zinc Sulfate Heptahydrate (Correction 2: Conditional on Zinc Status)
            zn_dose = p_details.get("zinc_sulfate_kg_ha")
            if zn_dose is None:
                recs.append({
                    "title": "Zinc Sulfate Heptahydrate (21% Zn): Not assessed — soil zinc test required",
                    "category": "Micronutrient Advisory",
                    "why_needed": "Soil zinc was not assessed by laboratory test (DTPA extraction). Zinc sulfate should not be applied universally without confirmed deficiency.",
                    "soil_problem_addressed": "Avoidance of unnecessary chemical micronutrient application; diagnostic laboratory confirmation required.",
                    "suggested_timing": "Conduct DTPA-extractable soil zinc testing before application. If visual deficiency (interveinal chlorosis/Khaira disease) appears, apply 25 kg/ha ZnSO4 or 0.5% foliar spray.",
                    "precautions": "Apply separately from phosphatic fertilizers (DAP/SSP) to avoid insoluble zinc phosphate precipitation."
                })
            elif zn_dose == 0.0:
                recs.append({
                    "title": "Zinc Sulfate Heptahydrate (21% Zn): 0.0 kg/ha (Adequate Soil Zinc)",
                    "category": "Micronutrient Advisory",
                    "why_needed": f"Soil DTPA-extractable zinc ({available_zinc} mg/kg) meets or exceeds the 0.8 mg/kg critical threshold. No basal zinc application required.",
                    "soil_problem_addressed": "Soil zinc status adequate; no intervention required.",
                    "suggested_timing": "None required.",
                    "precautions": "Monitor standing crop for visual deficiency symptoms during tillering."
                })
            else:
                recs.append({
                    "title": f"Zinc Sulfate Heptahydrate (21% Zn): {zn_dose} kg/ha",
                    "category": "Micronutrient Amendment",
                    "why_needed": f"Laboratory soil zinc is deficient ({available_zinc} mg/kg < 0.8 mg/kg critical deficiency limit). Basal application required to prevent Khaira disease and chlorosis.",
                    "soil_problem_addressed": "Confirmed soil zinc deficiency and waterlogging-induced chlorosis.",
                    "suggested_timing": f"Broadcast {zn_dose} kg/ha basal during final land preparation.",
                    "precautions": "Apply separately from phosphatic fertilizers (DAP/SSP) to avoid insoluble zinc phosphate precipitation."
                })

        else:
            # Rank 2/3/4 Modeled or Unmeasured: General Restorative Advisory (No fabricated chemical NPK doses)
            recs.append({
                "title": "Field-Specific Chemical Fertilizer Advisory: Laboratory Soil Testing Required",
                "category": "Agronomic Guidance (Data Integrity Standard)",
                "why_needed": (
                    "Chemical fertilizer doses (Urea, DAP, MOP) cannot be scientifically prescribed from satellite or modeled data. "
                    "ISRIC SoilGrids reports Total Nitrogen in fine earth, which cannot be converted to plant-available mineral N rates. "
                    "Please submit a composite soil sample to an accredited agricultural laboratory to obtain a Soil Health Card."
                ),
                "soil_problem_addressed": "Scientific validation and avoidance of erroneous synthetic chemical dosing.",
                "suggested_timing": "Collect soil sample at 0-15cm depth prior to major fertilizer purchasing.",
                "precautions": "Do not apply heavy synthetic nitrogen without verifying baseline laboratory fertility."
            })

            # Organic Restorative Amendments
            recs.append({
                "title": "Well-Decomposed Farmyard Manure (FYM) or Vermicompost",
                "category": "Organic Restorative Manure",
                "why_needed": "Restores soil aggregate crumb structure, cation exchange capacity, and indigenous aerobic beneficial microbial populations decimated by flooding.",
                "soil_problem_addressed": "Soil structure restoration and organic humus replenishment.",
                "suggested_timing": "Apply 5-8 tonnes/ha of well-cured compost 10-14 days prior to sowing, lightly harrowed into top 10cm.",
                "precautions": "Ensure manure is completely cured and free from un-composted weed seeds or pathogens."
            })

            recs.append({
                "title": "Green Manuring with Sesbania (Dhaincha)",
                "category": "Biological Restorative Amendment",
                "why_needed": "Sow Sesbania aculeata at 25 kg/ha; incorporate at 45-50 days before flowering to add 15-20 tonnes/ha organic biomass and 80-100 kg biological N/ha naturally.",
                "soil_problem_addressed": "Natural biological nitrogen enrichment and organic soil conditioning.",
                "suggested_timing": "Sow immediately once excess water recedes as a pre-season cover crop.",
                "precautions": "Incorporate thoroughly into moist soil 10 days before primary crop sowing to allow decomposition."
            })

            recs.append({
                "title": "Biofertilizer Inoculation (Rhizobium / Azotobacter + PSB)",
                "category": "Biological Amendment",
                "why_needed": "Promotes natural atmospheric nitrogen fixation and phosphorus solubilization in root rhizosphere without synthetic chemical toxicity.",
                "soil_problem_addressed": "Biological nitrogen fixation and phosphorus availability.",
                "suggested_timing": "Apply via seed treatment (25g per kg of seed) using jaggery adhesive solution prior to sowing.",
                "precautions": "Keep treated seed in shade and sow within 4-6 hours. Do not expose inoculants to direct sun or synthetic fungicide slurries simultaneously."
            })

            if (flood_pct is not None and flood_pct > 10) or (moisture is not None and moisture > 30):
                recs.append({
                    "title": "Zinc Sulfate (ZnSO4 · 7H2O) Soil Dressing",
                    "category": "Micronutrient Amendment",
                    "why_needed": "Prolonged waterlogging immobilizes soluble zinc into insoluble zinc sulfide forms, triggering 'Khaira' disease in rice and chlorosis in crops.",
                    "soil_problem_addressed": "Waterlogging-induced zinc immobilization and chlorosis.",
                    "suggested_timing": "Apply 25 kg/ha zinc sulfate during final land preparation prior to sowing.",
                    "precautions": "Do not mix zinc sulfate directly with phosphatic fertilizers (DAP/SSP) in the same slurry to avoid insoluble zinc phosphate precipitation."
                })

        # pH Amendments: only when pH is genuinely measured/modeled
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
