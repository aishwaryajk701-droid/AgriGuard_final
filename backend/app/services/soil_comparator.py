"""
Soil Record Comparator for AgriGuard.
Enables transparent, scientifically sound comparison between AgriGuard/SoilGrids
telemetry and genuine reference records (e.g. Government Soil Health Cards or portable testers).
Strictly enforces methodological comparability constraints to prevent comparing
incompatible measurements (such as SoilGrids Total Nitrogen vs Soil Health Card Available Nitrogen).
"""
import os
import csv
import logging
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger(__name__)

class SoilRecordComparator:
    """
    Evaluates comparability between AgriGuard modeled soil telemetry
    and empirical laboratory/portable ground reference data.
    """

    PARAMETER_MAPPING = {
        "ph": "soil_ph",
        "soil_ph": "soil_ph",
        "ph_h2o": "soil_ph",
        "organic_carbon": "organic_carbon",
        "oc": "organic_carbon",
        "soc": "organic_carbon",
        "organic_matter": "organic_matter",
        "som": "organic_matter",
        "available_nitrogen": "available_nitrogen",
        "nitrogen": "available_nitrogen",
        "n": "available_nitrogen",
        "total_nitrogen": "total_nitrogen",
        "available_phosphorus": "available_phosphorus",
        "phosphorus": "available_phosphorus",
        "p": "available_phosphorus",
        "available_potassium": "available_potassium",
        "potassium": "available_potassium",
        "k": "available_potassium",
        "electrical_conductivity": "ec_salinity",
        "ec": "ec_salinity",
        "salinity": "ec_salinity"
    }

    @classmethod
    def load_reference_records(cls, csv_path: str) -> Tuple[List[Dict[str, Any]], bool]:
        """
        Loads reference records from a CSV file.
        Returns: (records, has_genuine_data)
        If the file contains only the template placeholder rows, has_genuine_data is False.
        """
        if not os.path.exists(csv_path):
            return [], False

        records = []
        has_genuine = False

        with open(csv_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                cleaned = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
                sample_id = cleaned.get("sample_id", "")
                if not sample_id:
                    continue
                # Detect placeholder template rows
                if "TEMPLATE" in sample_id.upper():
                    continue

                try:
                    val_str = cleaned.get("measured_value", "")
                    if val_str:
                        cleaned["measured_value_float"] = float(val_str)
                        has_genuine = True
                except ValueError:
                    cleaned["measured_value_float"] = None

                records.append(cleaned)

        return records, has_genuine

    @classmethod
    def compare_single_parameter(
        cls,
        param_name: str,
        ref_record: Dict[str, Any],
        agriguard_soil: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Performs a scientifically defensive comparison for a single soil parameter.
        Identifies whether the comparison is VALID, INCOMPARABLE, or SCREENING PROXY ONLY.
        """
        norm_param = cls.PARAMETER_MAPPING.get(param_name.lower().replace(" ", "_"), param_name.lower())
        ref_val = ref_record.get("measured_value_float")
        ref_unit = ref_record.get("unit", "")
        ref_method = ref_record.get("analytical_method", "")
        ref_provenance = f"{ref_record.get('source_type', 'Reference')} ({ref_record.get('laboratory_or_device_name', 'Unknown Lab')})"
        depth = ref_record.get("soil_depth_cm", "0-15cm")

        # 1. Soil pH
        if norm_param == "soil_ph":
            agy_val = agriguard_soil.get("soil_ph")
            agy_provenance = "ISRIC SoilGrids 2.0 (pH in H2O at 0-15cm depth, modeled prediction)"
            agy_unit = "pH units"

            if agy_val is not None and ref_val is not None:
                abs_diff = round(abs(agy_val - ref_val), 2)
                pct_diff = round((abs_diff / ref_val) * 100.0, 1) if ref_val > 0 else None
                return {
                    "parameter": "Soil pH",
                    "reference_value": ref_val,
                    "reference_unit": ref_unit,
                    "reference_method": ref_method,
                    "reference_depth": depth,
                    "reference_provenance": ref_provenance,
                    "agriguard_value": agy_val,
                    "agriguard_unit": agy_unit,
                    "agriguard_provenance": agy_provenance,
                    "comparability_status": "COMPARABLE",
                    "is_valid_comparison": True,
                    "absolute_difference": abs_diff,
                    "percentage_difference": pct_diff,
                    "scientific_notes": "Directly comparable if reference is measured in 1:2 or 1:2.5 soil-water suspension potentiometrically. Expected uncertainty ±0.3-0.5 pH units."
                }
            return {
                "parameter": "Soil pH",
                "reference_value": ref_val,
                "reference_unit": ref_unit,
                "reference_method": ref_method,
                "reference_depth": depth,
                "reference_provenance": ref_provenance,
                "agriguard_value": agy_val,
                "agriguard_unit": agy_unit,
                "agriguard_provenance": "Data Unavailable: Remote telemetry provider offline or coordinate out of coverage" if agy_val is None else agy_provenance,
                "comparability_status": "TELEMETRY_UNAVAILABLE" if agy_val is None else "MISSING_REFERENCE_VALUE",
                "is_valid_comparison": False,
                "absolute_difference": None,
                "percentage_difference": None,
                "scientific_notes": "AgriGuard telemetry for Soil pH was unavailable from the remote provider at this coordinate/time." if agy_val is None else "Reference record did not contain a valid numeric pH value."
            }

        # 2. Organic Carbon (OC) / Soil Organic Matter (SOM)
        elif norm_param in ["organic_carbon", "organic_matter"]:
            ref_oc = ref_val
            agy_som = agriguard_soil.get("organic_matter")
            # Convert SOM back to SOC via van Bemmelen factor if necessary
            agy_soc = round(agy_som / 1.724, 2) if agy_som is not None else None
            agy_provenance = "ISRIC SoilGrids 2.0 SOC (dg/kg converted to %, derived estimate)"
            agy_unit = "%"

            if agy_soc is not None and ref_val is not None:
                abs_diff = round(abs(agy_soc - ref_val), 2)
                pct_diff = round((abs_diff / ref_val) * 100.0, 1) if ref_val > 0 else None
                return {
                    "parameter": "Organic Carbon (SOC)",
                    "reference_value": ref_val,
                    "reference_unit": ref_unit,
                    "reference_method": ref_method,
                    "reference_depth": depth,
                    "reference_provenance": ref_provenance,
                    "agriguard_value": agy_soc,
                    "agriguard_unit": agy_unit,
                    "agriguard_provenance": agy_provenance,
                    "comparability_status": "COMPARABLE_WITH_CORRECTION",
                    "is_valid_comparison": True,
                    "absolute_difference": abs_diff,
                    "percentage_difference": pct_diff,
                    "scientific_notes": "Comparable with documented extraction note: Walkley-Black wet oxidation typically recovers ~77% of total organic carbon; SoilGrids predicts total organic carbon (SOC)."
                }
            return {
                "parameter": "Organic Carbon (SOC)",
                "reference_value": ref_val,
                "reference_unit": ref_unit,
                "reference_method": ref_method,
                "reference_depth": depth,
                "reference_provenance": ref_provenance,
                "agriguard_value": agy_soc,
                "agriguard_unit": agy_unit,
                "agriguard_provenance": "Data Unavailable: Remote telemetry provider offline or coordinate out of coverage" if agy_soc is None else agy_provenance,
                "comparability_status": "TELEMETRY_UNAVAILABLE" if agy_soc is None else "MISSING_REFERENCE_VALUE",
                "is_valid_comparison": False,
                "absolute_difference": None,
                "percentage_difference": None,
                "scientific_notes": "AgriGuard telemetry for Organic Carbon was unavailable from the remote provider at this coordinate/time." if agy_soc is None else "Reference record did not contain a valid numeric organic carbon value."
            }

        # 3. Nitrogen: Available Nitrogen vs Total Nitrogen
        elif norm_param in ["available_nitrogen", "total_nitrogen"]:
            agy_conc = agriguard_soil.get("nitrogen")  # cg/kg
            agy_stock = agriguard_soil.get("total_nitrogen_stock_kg_ha")
            agy_provenance = "ISRIC SoilGrids 2.0 Total Nitrogen (organic + inorganic N in fine earth, modeled prediction)"

            return {
                "parameter": "Nitrogen",
                "reference_value": ref_val,
                "reference_unit": ref_unit,
                "reference_method": ref_method,
                "reference_depth": depth,
                "reference_provenance": ref_provenance,
                "agriguard_value": agy_conc,
                "agriguard_unit": "cg/kg (total concentration)",
                "agriguard_secondary_value": agy_stock,
                "agriguard_secondary_unit": "kg/ha (estimated total profile stock)",
                "agriguard_provenance": agy_provenance,
                "comparability_status": "INCOMPARABLE_METHODOLOGY",
                "is_valid_comparison": False,
                "absolute_difference": None,
                "percentage_difference": None,
                "scientific_notes": (
                    "INCOMPARABLE METHODOLOGIES: Soil Health Cards report Available Nitrogen (alkaline KMnO4 extractable mineralizable N, typically 150-450 kg/ha). "
                    "In contrast, ISRIC SoilGrids predicts Total Nitrogen (both organic humus N and mineral N; 90-95% is organically bound). "
                    "Direct numeric comparison between SoilGrids Total Nitrogen and Soil Health Card Available Nitrogen is scientifically invalid without calibrated mineralization kinetics."
                )
            }

        # 4. Phosphorus: Available Phosphorus vs Reference
        elif norm_param == "available_phosphorus":
            agy_val = agriguard_soil.get("phosphorus")
            is_lab = agriguard_soil.get("is_field_laboratory_tested", False)

            if agy_val is not None and is_lab:
                agy_provenance = "Laboratory Soil Health Card (Olsen 0.5M NaHCO3 or Bray P chemical extraction)"
                if ref_val is not None:
                    abs_diff = round(abs(agy_val - ref_val), 2)
                    pct_diff = round((abs_diff / ref_val) * 100.0, 1) if ref_val > 0 else None
                    return {
                        "parameter": "Available Phosphorus",
                        "reference_value": ref_val,
                        "reference_unit": ref_unit,
                        "reference_method": ref_method,
                        "reference_depth": depth,
                        "reference_provenance": ref_provenance,
                        "agriguard_value": agy_val,
                        "agriguard_unit": "kg/ha",
                        "agriguard_provenance": agy_provenance,
                        "comparability_status": "COMPARABLE",
                        "is_valid_comparison": True,
                        "absolute_difference": abs_diff,
                        "percentage_difference": pct_diff,
                        "scientific_notes": "Directly comparable laboratory chemical extraction (Olsen or Bray P in kg/ha P2O5 equivalent)."
                    }
            elif agy_val is not None:
                # Legacy screening proxy input
                agy_provenance = "Pedotransfer heuristic derived from SoilGrids clay fraction baseline (screening proxy only)"
                return {
                    "parameter": "Phosphorus",
                    "reference_value": ref_val,
                    "reference_unit": ref_unit,
                    "reference_method": ref_method,
                    "reference_depth": depth,
                    "reference_provenance": ref_provenance,
                    "agriguard_value": agy_val,
                    "agriguard_unit": "kg/ha (estimated)",
                    "agriguard_provenance": agy_provenance,
                    "comparability_status": "SCREENING_PROXY_ONLY",
                    "is_valid_comparison": False,
                    "absolute_difference": None,
                    "percentage_difference": None,
                    "scientific_notes": (
                        "INCOMPARABLE CHEMICAL FRACTION: Reference reports chemical extraction (Olsen 0.5M NaHCO3 or Bray P). "
                        "AgriGuard provides an empirical pedotransfer estimate based on clay texture. Suitable only as a coarse regional screening indicator, not an analytical match."
                    )
                }

            return {
                "parameter": "Available Phosphorus",
                "reference_value": ref_val,
                "reference_unit": ref_unit,
                "reference_method": ref_method,
                "reference_depth": depth,
                "reference_provenance": ref_provenance,
                "agriguard_value": None,
                "agriguard_unit": "kg/ha",
                "agriguard_provenance": "Data Unavailable: Plant-available phosphorus requires accredited laboratory soil testing (Olsen/Bray P)",
                "comparability_status": "LAB_TESTING_REQUIRED" if agy_val is None else "MISSING_REFERENCE_VALUE",
                "is_valid_comparison": False,
                "absolute_difference": None,
                "percentage_difference": None,
                "scientific_notes": "AgriGuard remote models do not measure plant-available phosphorus. Accredited laboratory chemical testing is required."
            }

        # 5. Potassium: Available Potassium vs Reference
        elif norm_param == "available_potassium":
            agy_val = agriguard_soil.get("potassium")
            is_lab = agriguard_soil.get("is_field_laboratory_tested", False)

            if agy_val is not None and is_lab:
                agy_provenance = "Laboratory Soil Health Card (1N neutral NH4OAc flame photometry)"
                if ref_val is not None:
                    abs_diff = round(abs(agy_val - ref_val), 2)
                    pct_diff = round((abs_diff / ref_val) * 100.0, 1) if ref_val > 0 else None
                    return {
                        "parameter": "Available Potassium",
                        "reference_value": ref_val,
                        "reference_unit": ref_unit,
                        "reference_method": ref_method,
                        "reference_depth": depth,
                        "reference_provenance": ref_provenance,
                        "agriguard_value": agy_val,
                        "agriguard_unit": "kg/ha",
                        "agriguard_provenance": agy_provenance,
                        "comparability_status": "COMPARABLE",
                        "is_valid_comparison": True,
                        "absolute_difference": abs_diff,
                        "percentage_difference": pct_diff,
                        "scientific_notes": "Directly comparable laboratory chemical extraction (neutral NH4OAc in kg/ha K2O equivalent)."
                    }
            elif agy_val is not None:
                # Legacy screening proxy input
                agy_provenance = "Pedotransfer heuristic derived from SoilGrids clay mineral baseline (screening proxy only)"
                return {
                    "parameter": "Potassium",
                    "reference_value": ref_val,
                    "reference_unit": ref_unit,
                    "reference_method": ref_method,
                    "reference_depth": depth,
                    "reference_provenance": ref_provenance,
                    "agriguard_value": agy_val,
                    "agriguard_unit": "kg/ha (estimated)",
                    "agriguard_provenance": agy_provenance,
                    "comparability_status": "SCREENING_PROXY_ONLY",
                    "is_valid_comparison": False,
                    "absolute_difference": None,
                    "percentage_difference": None,
                    "scientific_notes": (
                        "INCOMPARABLE CHEMICAL FRACTION: Reference reports 1N neutral ammonium acetate (NH4OAc) extractable exchangeable potassium. "
                        "AgriGuard provides an empirical clay mineral heuristic, not a chemical extraction."
                    )
                }

            return {
                "parameter": "Available Potassium",
                "reference_value": ref_val,
                "reference_unit": ref_unit,
                "reference_method": ref_method,
                "reference_depth": depth,
                "reference_provenance": ref_provenance,
                "agriguard_value": None,
                "agriguard_unit": "kg/ha",
                "agriguard_provenance": "Data Unavailable: Plant-available potassium requires accredited laboratory soil testing (neutral NH4OAc)",
                "comparability_status": "LAB_TESTING_REQUIRED" if agy_val is None else "MISSING_REFERENCE_VALUE",
                "is_valid_comparison": False,
                "absolute_difference": None,
                "percentage_difference": None,
                "scientific_notes": "AgriGuard remote models do not measure exchangeable potassium. Accredited laboratory chemical testing is required."
            }

        # 6. Electrical Conductivity
        elif norm_param == "ec_salinity":
            agy_val = agriguard_soil.get("ec_salinity")
            is_lab = agriguard_soil.get("is_field_laboratory_tested", False)

            if agy_val is not None and is_lab:
                agy_provenance = "Laboratory Soil Health Card (1:2 soil-water conductivity bridge)"
                if ref_val is not None:
                    abs_diff = round(abs(agy_val - ref_val), 2)
                    pct_diff = round((abs_diff / ref_val) * 100.0, 1) if ref_val > 0 else None
                    return {
                        "parameter": "Electrical Conductivity (EC)",
                        "reference_value": ref_val,
                        "reference_unit": ref_unit,
                        "reference_method": ref_method,
                        "reference_depth": depth,
                        "reference_provenance": ref_provenance,
                        "agriguard_value": agy_val,
                        "agriguard_unit": "dS/m",
                        "agriguard_provenance": agy_provenance,
                        "comparability_status": "COMPARABLE",
                        "is_valid_comparison": True,
                        "absolute_difference": abs_diff,
                        "percentage_difference": pct_diff,
                        "scientific_notes": "Directly comparable laboratory conductivity bridge measurement in dS/m."
                    }
            elif agy_val is not None:
                # Legacy screening proxy input
                abs_diff = round(abs(agy_val - ref_val), 2) if ref_val is not None else None
                pct_diff = round((abs_diff / ref_val) * 100.0, 1) if (ref_val is not None and ref_val > 0) else None
                return {
                    "parameter": "Electrical Conductivity (EC)",
                    "reference_value": ref_val,
                    "reference_unit": ref_unit,
                    "reference_method": ref_method,
                    "reference_depth": depth,
                    "reference_provenance": ref_provenance,
                    "agriguard_value": agy_val,
                    "agriguard_unit": "dS/m",
                    "agriguard_provenance": "Pedotransfer estimate derived from SoilGrids CEC baseline (dS/m)",
                    "comparability_status": "SCREENING_PROXY_ONLY",
                    "is_valid_comparison": False,
                    "absolute_difference": abs_diff,
                    "percentage_difference": pct_diff,
                    "scientific_notes": "SCREENING PROXY: AgriGuard EC is derived from cation exchange capacity (CEC), whereas reference is measured via conductivity bridge in 1:2 soil-water suspension."
                }

            return {
                "parameter": "Electrical Conductivity (EC)",
                "reference_value": ref_val,
                "reference_unit": ref_unit,
                "reference_method": ref_method,
                "reference_depth": depth,
                "reference_provenance": ref_provenance,
                "agriguard_value": None,
                "agriguard_unit": "dS/m",
                "agriguard_provenance": "Data Unavailable: Electrical conductivity requires laboratory 1:2 conductivity bridge measurement",
                "comparability_status": "LAB_TESTING_REQUIRED" if agy_val is None else "MISSING_REFERENCE_VALUE",
                "is_valid_comparison": False,
                "absolute_difference": None,
                "percentage_difference": None,
                "scientific_notes": "AgriGuard remote models do not measure solution electrical conductivity. Accredited laboratory testing is required."
            }

        # Unrecognized parameter
        return {
            "parameter": param_name,
            "reference_value": ref_val,
            "reference_unit": ref_unit,
            "reference_method": ref_method,
            "reference_depth": depth,
            "reference_provenance": ref_provenance,
            "agriguard_value": None,
            "agriguard_unit": None,
            "agriguard_provenance": "Unmatched in telemetry",
            "comparability_status": "UNKNOWN_PARAMETER",
            "is_valid_comparison": False,
            "absolute_difference": None,
            "percentage_difference": None,
            "scientific_notes": f"Parameter '{param_name}' is not modeled or tracked by AgriGuard telemetry."
        }

    @classmethod
    def compare_records(
        cls,
        agriguard_soil: Dict[str, Any],
        reference_records: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Runs batch comparison across all supplied reference records.
        """
        if not reference_records:
            return {
                "comparison_performed": False,
                "genuine_reference_count": 0,
                "valid_comparisons_count": 0,
                "incomparable_count": 0,
                "message": (
                    "No genuine ground-truth reference measurements supplied. "
                    "Template available at backend/reference_data/soil_health_card_template.csv. "
                    "Comparison unperformed to prevent fabricating artificial accuracy metrics."
                ),
                "comparisons": []
            }

        results = []
        valid_cnt = 0
        incomp_cnt = 0

        for rec in reference_records:
            param = rec.get("parameter_name", "")
            comp = cls.compare_single_parameter(param, rec, agriguard_soil)
            results.append(comp)
            if comp.get("is_valid_comparison"):
                valid_cnt += 1
            else:
                incomp_cnt += 1

        return {
            "comparison_performed": True,
            "genuine_reference_count": len(reference_records),
            "valid_comparisons_count": valid_cnt,
            "incomparable_count": incomp_cnt,
            "message": f"Evaluated {len(reference_records)} reference measurements: {valid_cnt} comparable, {incomp_cnt} incomparable / screening proxy only.",
            "comparisons": results,
            "scientific_disclaimer": (
                "Notice on ground-truth verification: SoilGrids predictions represent 250m global spatial models. "
                "Local field variation, micro-topography, and management history require localized Soil Health Card testing for official agronomic intervention."
            )
        }
