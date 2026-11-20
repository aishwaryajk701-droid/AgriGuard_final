import re
from typing import List, Dict, Any, Optional
from app.services.government_schemes_data import CENTRAL_SCHEMES, STATE_UT_SCHEMES, INDIAN_STATES_AND_UTS

class GovernmentSchemeService:
    """
    Intelligent Government Support & Natural Anomaly Disaster Assistance Recommendation Engine.
    Matches Indian farmers with official welfare, crop insurance, and disaster relief schemes.
    Covers Central Government Apex Schemes and all 28 States & 8 Union Territories of India.
    Supports filtering by State, District, Hazard / Disaster Anomaly, Crop Type, and Landholding Size.
    """

    SCHEMES_DATABASE: List[Dict[str, Any]] = CENTRAL_SCHEMES + STATE_UT_SCHEMES
    STATES_METADATA: List[Dict[str, Any]] = INDIAN_STATES_AND_UTS

    @classmethod
    def find_scheme(cls, code: str) -> Optional[Dict[str, Any]]:
        """Look up a scheme by its unique scheme_code."""
        target = code.strip().upper()
        return next((s for s in cls.SCHEMES_DATABASE if s["scheme_code"].upper() == target), None)

    @classmethod
    def get_all_schemes(
        cls,
        state: Optional[str] = None,
        district: Optional[str] = None,
        hazard: Optional[str] = None,
        crop: Optional[str] = None,
        land_size: Optional[str] = None,
        category: Optional[str] = None,
        search: Optional[str] = None,
        scope: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Multi-criteria filtering across the 60 Central & State/UT schemes.
        - state: Name of State/UT or 'All India' / 'All States'
        - district: District name
        - hazard: e.g. Flood, Drought, Cyclone, Hailstorm, Frost, Pest Outbreak, Soil Salinity, Landslide
        - crop: e.g. Paddy, Wheat, Cotton, Horticulture, Vegetables
        - land_size: e.g. Marginal, Small, Medium, Large, Tenant
        - category: e.g. Crop Insurance, Disaster Relief, Soil Testing, Credit
        - search: text query matching name, summary, or scheme_code
        - scope: CENTRAL, STATE, UT, or None (all)
        """
        results = cls.SCHEMES_DATABASE

        # 1. Scope filter (CENTRAL vs STATE vs UT)
        if scope and scope.upper() != "ALL":
            sc_upper = scope.upper()
            results = [s for s in results if s.get("scope", "").upper() == sc_upper]

        # 2. State filter: When a specific state is selected, include both:
        #    a) Central schemes (scope == "CENTRAL" or applicable_states contains "All States & UTs")
        #    b) State schemes specific to that state
        if state and state.strip().lower() not in ["all", "all india", "all states", "all states & uts", ""]:
            target_st = state.strip().lower()
            filtered_st = []
            for s in results:
                s_scope = s.get("scope", "").upper()
                s_state = (s.get("state") or "").lower()
                app_states = [x.lower() for x in s.get("applicable_states", [])]
                
                # Central schemes apply everywhere unless specifically restricted
                if s_scope == "CENTRAL" or "all states & uts" in app_states:
                    filtered_st.append(s)
                elif target_st in s_state or any(target_st in x for x in app_states):
                    filtered_st.append(s)
            results = filtered_st

        # 3. Hazard / Anomaly filter
        if hazard and hazard.strip().lower() not in ["all", "all hazards", ""]:
            h_clean = hazard.strip().lower()
            results = [
                s for s in results
                if any(h_clean in anom.lower() for anom in s.get("applicable_anomalies", []))
            ]

        # 4. Crop filter
        if crop and crop.strip().lower() not in ["all", "all crops", ""]:
            c_clean = crop.strip().lower()
            results = [
                s for s in results
                if any(c_clean in cr.lower() for cr in s.get("eligible_crops", [])) or "all" in " ".join(s.get("eligible_crops", [])).lower()
            ]

        # 5. Landholding size filter
        if land_size and land_size.strip().lower() not in ["all", "all landholders", ""]:
            ls_clean = land_size.strip().lower()
            results = [
                s for s in results
                if any(ls_clean in lt.lower() for lt in s.get("eligible_land_types", [])) or "all" in " ".join(s.get("eligible_land_types", [])).lower()
            ]

        # 6. Category filter
        if category and category.strip().lower() not in ["all", ""]:
            cat_clean = category.strip().lower()
            results = [
                s for s in results
                if cat_clean in s.get("category", "").lower()
            ]

        # 7. Search query filter
        if search and search.strip():
            sq = search.strip().lower()
            results = [
                s for s in results
                if sq in s.get("scheme_code", "").lower()
                or sq in s.get("scheme_name", "").lower()
                or sq in s.get("summary", "").lower()
                or sq in s.get("why_relevant", "").lower()
                or sq in (s.get("state") or "").lower()
            ]

        return results

    @classmethod
    def get_states_and_uts(cls) -> List[Dict[str, Any]]:
        """
        Returns list of all 28 States and 8 Union Territories with scheme counts.
        """
        output = []
        for item in cls.STATES_METADATA:
            st_name = item["name"]
            st_schemes = [
                s for s in cls.SCHEMES_DATABASE
                if (s.get("state") or "").lower() == st_name.lower()
            ]
            central_count = len(CENTRAL_SCHEMES)
            output.append({
                "state_name": st_name,
                "state_code": item["code"],
                "type": item["type"],
                "nodal_department": item["nodal_dept"],
                "state_specific_schemes_count": len(st_schemes),
                "total_accessible_schemes": central_count + len(st_schemes)
            })
        return output

    @classmethod
    def get_hazard_categories(cls) -> List[str]:
        """Returns unique list of all disaster / natural anomaly categories."""
        anomalies = set()
        for s in cls.SCHEMES_DATABASE:
            for a in s.get("applicable_anomalies", []):
                anomalies.add(a)
        return sorted(list(anomalies))

    @classmethod
    def recommend_schemes(
        cls,
        disaster_type: str,
        affected_asset: str,
        insurance_status: str,
        damage_type: Optional[str] = None,
        state_name: Optional[str] = "All States"
    ) -> Dict[str, Any]:
        """
        Evaluate farmer answers to the decision flow:
        - disaster_type: Flood, Drought, Hailstorm, Cyclone, Extreme Rainfall, Frost, Landslide, Earthquake, Soil Salinity, Pest Outbreak
        - affected_asset: Standing Crop, Soil & Land, Irrigation & Borewell, Livestock & Shed, Farm Equipment, House & Family
        - insurance_status: Yes, No, Not sure
        - state_name: Specific Indian State / UT (e.g. West Bengal, Bihar, Andhra Pradesh, Maharashtra, Punjab, etc.)
        """
        dt = (disaster_type or "").lower()
        asset = (affected_asset or "").lower()
        ins = (insurance_status or "").lower()
        st = (state_name or "All States").strip()
        st_lower = st.lower()

        matched_schemes = []

        def add_scheme_match(code: str, reason: str, priority: str = "HIGH"):
            s = cls.find_scheme(code)
            if s:
                matched_schemes.append({
                    "scheme": s,
                    "match_reason": reason,
                    "priority": priority
                })

        # =========================================================================
        # 1. STATE-SPECIFIC PRIORITY DISASTER SCHEMES (Matching User's Selected State)
        # =========================================================================
        if "west bengal" in st_lower:
            if any(term in asset for term in ["crop", "harvest", "standing"]):
                add_scheme_match(
                    "WB_BANGLA_SHASYA_BIMA",
                    "WEST BENGAL EXCLUSIVE (100% FREE CROP INSURANCE): West Bengal does not implement PMFBY. Bangla Shasya Bima (BSB) covers 100% of the premium for all food & oilseed crops. No farmer premium required. Report loss to your Block ADA or BSB toll-free 1800-103-1100.",
                    "HIGH"
                )
            add_scheme_match(
                "WB_KRISHAK_BANDHU",
                "Universal State Financial Lifeline: Up to ₹10,000/year assured assistance and ₹2 Lakh death benefit cover for all registered West Bengal landholders.",
                "HIGH"
            )

        elif "bihar" in st_lower:
            if any(term in asset for term in ["crop", "harvest", "standing"]):
                add_scheme_match(
                    "BR_FASAL_SAHAYATA",
                    "BIHAR EXCLUSIVE (100% FREE STATE CROP ASSISTANCE): Bihar operates BRFSY in place of PMFBY. Provides ₹7,500/ha for loss <=20% and ₹10,000/ha for loss >20% (up to 2 ha). Completely free for both Raiyats (landowners) and Gair-Raiyats (sharecroppers).",
                    "HIGH"
                )
            if "drought" in dt or "heat" in dt:
                add_scheme_match(
                    "BR_DIESEL_SUBSIDY",
                    "Emergency Drought Irrigation Fuel: ₹75/liter diesel subsidy for tube-well pumps to save drought-stressed standing crops in Bihar.",
                    "HIGH"
                )

        elif "andhra pradesh" in st_lower:
            if any(term in asset for term in ["crop", "harvest", "standing"]):
                add_scheme_match(
                    "AP_YSR_FREE_INSURANCE",
                    "ANDHRA PRADESH EXCLUSIVE (100% STATE-PAID CROP INSURANCE): Dr. YSR Free Crop Insurance pays the farmer premium entirely from state funds. Automatic settlement via e-Crop booking at Rythu Bharosa Kendram (RBK).",
                    "HIGH"
                )
            add_scheme_match(
                "AP_RYTHU_BHAROSA",
                "Direct State Input Support: ₹13,500/year (₹7,500 State + ₹6,000 PM-KISAN) directly disbursed to landholders and registered tenant farmers (CCRC).",
                "HIGH"
            )

        elif "telangana" in st_lower:
            add_scheme_match(
                "TS_RYTHU_BANDHU",
                "TELANGANA STATUTORY INVESTMENT SUPPORT: ₹10,000 per acre per year direct benefit transfer into Dharani passbook-linked bank account to procure seeds and absorb calamity losses.",
                "HIGH"
            )
            add_scheme_match(
                "TS_RYTHU_BIMA",
                "Farmers Group Life Insurance: ₹5.00 Lakh ex-gratia death compensation within 10 days for rural families in the event of lightning strikes or field fatalities.",
                "HIGH"
            )

        elif "maharashtra" in st_lower:
            add_scheme_match(
                "MH_NAMO_SHETKARI",
                "MAHARASHTRA STATE TOP-UP: Namo Shetkari Mahasanman Nidhi provides an extra ₹6,000/year directly to all PM-KISAN beneficiaries, totaling ₹12,000/year.",
                "HIGH"
            )
            add_scheme_match(
                "MH_GOPINATH_MUNDE",
                "Accident & Calamity Protection: Up to ₹2.00 Lakh compensation for accidental death or severe injury caused by lightning, floods, or farm equipment.",
                "HIGH"
            )

        elif "punjab" in st_lower:
            if any(term in asset for term in ["crop", "harvest", "standing"]) or "flood" in dt:
                add_scheme_match(
                    "PB_CROP_COMPENSATION",
                    "PUNJAB SPECIAL GIRDAWARI RELIEF: Direct state disaster compensation of up to ₹15,000/acre for 76-100% crop damage caused by Sutlej/Beas floods, unseasonal rain, or pink bollworm.",
                    "HIGH"
                )

        elif "haryana" in st_lower:
            add_scheme_match(
                "HR_MERI_FASAL",
                "HARYANA DIGITAL DISASTER PORTAL (E-Kshatipurti): Self-report hailstorm, flood, or drought damage within 72 hours on fasal.haryana.gov.in. Compensation ₹7,000 - ₹15,000/acre via DBT.",
                "HIGH"
            )
            if "hail" in dt or "drought" in dt:
                add_scheme_match(
                    "HR_BHAVANTAR_BHARPAYEE",
                    "Horticulture Risk Mitigation: Price and distress compensation for weather-damaged vegetables and fruits.",
                    "MEDIUM"
                )

        elif "odisha" in st_lower:
            add_scheme_match(
                "OD_KALIA",
                "ODISHA STATE FINANCIAL LIFELINE: ₹10,000/year for small/marginal farmers and ₹12,500 for landless agricultural laborers facing recurring Bay of Bengal cyclones.",
                "HIGH"
            )
            if any(term in dt for term in ["cyclone", "flood", "drought"]):
                add_scheme_match(
                    "OD_SRC_INPUT_SUBSIDY",
                    "Special Relief Commissioner Input Subsidy: Direct DBT for crop loss >33% (up to ₹22,500/ha for perennial and ₹17,000/ha for irrigated crops).",
                    "HIGH"
                )

        elif "gujarat" in st_lower:
            if any(term in asset for term in ["crop", "harvest", "standing"]):
                add_scheme_match(
                    "GJ_KISAN_SAHAY",
                    "GUJARAT STATE RELIEF (MMKSY): 100% premium-free disaster compensation up to ₹25,000/ha for crop damage caused by drought, excessive rain, or unseasonal rain (Mavthu).",
                    "HIGH"
                )

        elif "kerala" in st_lower:
            add_scheme_match(
                "KL_STATE_CROP_INSURANCE",
                "KERALA STATE CROP INSURANCE (KSIS): Covers 27 notified crops against landslides, flash floods, and coastal inundation via Krishi Bhavan and AIMS portal.",
                "HIGH"
            )

        elif "tamil nadu" in st_lower:
            add_scheme_match(
                "TN_SPECIAL_RELIEF",
                "TAMIL NADU DISASTER INPUT RELIEF: Direct calamity relief package for Cauvery Delta and coastal cyclone damage (up to ₹17,000/ha).",
                "HIGH"
            )
            add_scheme_match(
                "TN_UZHAVAR_PATHUKAPPU",
                "Farmers Social Security Scheme: ₹1.00 Lakh compensation for accidental death or lightning strike in fields.",
                "HIGH"
            )

        elif "rajasthan" in st_lower:
            add_scheme_match(
                "RJ_KRISHI_SATHI",
                "RAJASTHAN KRISHI SATHI YOJANA: Financial assistance up to ₹5.00 Lakh for accidental death or lightning strikes during agricultural operations.",
                "HIGH"
            )
            if "drought" in dt:
                add_scheme_match(
                    "RJ_TARBANDI",
                    "Crop Protection Fencing: 50% to 60% subsidy for field wire fencing to protect crops from wild animals and stray cattle in drought-stressed belts.",
                    "MEDIUM"
                )

        elif "uttar pradesh" in st_lower:
            add_scheme_match(
                "UP_KRISHAK_DURGHATNA",
                "UP MUKHYAMANTRI KRISHAK DURGHATNA KALYAN: ₹5.00 Lakh ex-gratia compensation for farmers and sharecroppers (Batteedaar) in case of fatal accidents or lightning strikes.",
                "HIGH"
            )
            add_scheme_match(
                "UP_KISAN_RAHAT",
                "UP Rahat Commissioner Calamity Relief: Rapid input subsidy for hailstorms (Ola-vrishti), frost, and flood inundation in the Gangetic plains.",
                "HIGH"
            )

        elif "madhya pradesh" in st_lower:
            add_scheme_match(
                "MP_KISAN_KALYAN",
                "MP KISAN KALYAN: Additional ₹6,000/year state transfer supplementing PM-KISAN, totaling ₹12,000/year for MP landholders.",
                "HIGH"
            )
            add_scheme_match(
                "MP_RBC_6_4_RELIEF",
                "Revenue Book Circular 6-4 Relief: Statutory state compensation for crop damage, frost (pala), and hailstorms.",
                "HIGH"
            )

        elif "jharkhand" in st_lower:
            add_scheme_match(
                "JH_FASAL_RAHAT",
                "JHARKHAND RAJYA FASAL RAHAT (JRFRY): Free crop damage compensation of ₹3,000 - ₹4,000/acre for drought and flood loss.",
                "HIGH"
            )

        elif "chhattisgarh" in st_lower:
            add_scheme_match(
                "CG_RAJIV_GANDHI_NYAY",
                "Rajiv Gandhi Kisan Nyay Yojana: Input assistance of up to ₹9,000/acre to support input procurement and weather stress recovery.",
                "HIGH"
            )

        elif "himachal pradesh" in st_lower:
            add_scheme_match(
                "HP_PRAKRITIK_KHETI",
                "HIMACHAL ORCHARD RELIEF: 80% subsidy on anti-hail nets and disaster compensation for cloudbursts and landslides on hill terraces.",
                "HIGH"
            )

        elif "uttarakhand" in st_lower:
            add_scheme_match(
                "UK_DEEN_DAYAL_KISAN",
                "UTTARAKHAND HILL DISASTER RECONSTRUCTION: 0% interest loan up to ₹3.00 Lakh to rebuild landslide-damaged terraces and polyhouses.",
                "HIGH"
            )

        elif "jammu & kashmir" in st_lower or "j&k" in st_lower:
            add_scheme_match(
                "JK_HIGH_DENSITY_PLANTATION",
                "J&K Apple Plantation & Calamity Protection: Anti-hail net support and UT SDRF compensation for unseasonal autumn snowfall snapping apple branches.",
                "HIGH"
            )

        elif "goa" in st_lower:
            add_scheme_match(
                "GA_SHETKARI_ADHAR",
                "GOA SHETKARI ADHAR NIDHI: Up to ₹40,000/ha compensation for unseasonal rains, coastal inundation, and wild animal crop damages.",
                "HIGH"
            )

        elif "delhi" in st_lower:
            add_scheme_match(
                "DL_KISAN_MUWAFZA",
                "DELHI YAMUNA FLOOD RELIEF: High-value compensation of ₹20,000/acre for flooded peri-urban vegetable and crop acreage.",
                "HIGH"
            )

        # =========================================================================
        # 2. CENTRAL APEX DISASTER & CROP SCHEMES (Universal Across India)
        # =========================================================================

        # 1. PMFBY (Crop Insurance - applicable across India, except WB & Bihar which run state replacements)
        if any(term in asset for term in ["crop", "harvest", "standing"]):
            if "west bengal" not in st_lower and "bihar" not in st_lower and "jharkhand" not in st_lower:
                if ins in ["yes", "insured", "not sure"]:
                    add_scheme_match(
                        "PMFBY",
                        f"CRITICAL 72-HOUR WINDOW: Your standing crops were affected by {disaster_type} and you have seasonal insurance. PMFBY provides direct indemnification for localized {disaster_type.lower()} losses if reported within 72 hours via app or toll-free 14447.",
                        "HIGH"
                    )

        # 2. RWBCIS (Weather-Based Crop Insurance)
        if any(term in dt for term in ["heat", "cold", "frost", "drought", "rain", "hail", "wind", "unseasonal"]):
            add_scheme_match(
                "RWBCIS",
                f"Automatic Weather Index Settlement: {disaster_type} triggers compensation if local weather station indices deviate beyond crop threshold. No manual loss survey required.",
                "HIGH" if any(term in dt for term in ["heat", "cold", "frost"]) else "MEDIUM"
            )

        # 3. SDRF (State Disaster Relief Assistance)
        if any(term in asset for term in ["crop", "soil", "house", "livestock", "irrigation", "equipment"]):
            add_scheme_match(
                "SDRF",
                f"Guaranteed Statutory Disaster Relief ({st}): SDRF provides direct input subsidy (up to ₹8,500/ha rainfed, ₹17,000/ha irrigated, ₹22,500/ha perennial horticulture) for crop/land damage >= 33% certified by revenue survey.",
                "HIGH"
            )

        # 4. NDRF (National Disaster Relief for Severe Calamities)
        if any(term in dt for term in ["flood", "cyclone", "earthquake", "cloudburst", "drought"]):
            add_scheme_match(
                "NDRF",
                f"Catastrophic Calamity Supplementation: When state SDRF resources are exhausted during severe {disaster_type}, NDRF sanctions central emergency relief allocations to state treasuries.",
                "MEDIUM"
            )

        # 5. KCC Disaster Moratorium & Restructuring
        add_scheme_match(
            "KCC",
            f"Debt Relief & Moratorium: In {disaster_type} notified areas, banks are mandated by RBI Master Directions to convert short-term crop loans into 3-5 year loans with 1-year moratorium without charging penal interest.",
            "HIGH" if "flood" in dt or "drought" in dt else "MEDIUM"
        )

        # 6. Soil Health Card Scheme
        if any(term in asset for term in ["soil", "land"]) or any(term in dt for term in ["flood", "salinity", "drought", "rain"]):
            add_scheme_match(
                "SOIL_HEALTH_CARD",
                f"Post-Disaster Soil Rejuvenation: Essential diagnostic test to evaluate soil degradation, salt accumulation, or severe nutrient leaching caused by {disaster_type}.",
                "HIGH" if "salinity" in dt or "flood" in dt else "MEDIUM"
            )

        # 7. RKVY-RAFTAAR (Reclamation of Problem Soils)
        if "salinity" in dt or "saline" in asset or "salt" in dt:
            add_scheme_match(
                "RKVY_RPS",
                "Up to 50% Capital Subsidy for Gypsum & Soil Reclamation: Direct subsidy to treat high electrical conductivity (EC > 4 dS/m) or extreme alkalinity caused by sea inundation.",
                "HIGH"
            )

        # 8. SMSP Contingency Seed Minikits
        if any(term in asset for term in ["crop", "standing"]) and any(term in dt for term in ["flood", "drought", "hail", "rain"]):
            add_scheme_match(
                "SMSP_SEEDS",
                f"Emergency Re-sowing Seeds: If {disaster_type} washed out or killed your primary crop, access 50-100% subsidized certified short-duration contingency seed minikits from National Seeds Corp.",
                "HIGH"
            )

        # 9. PMKSY (Per Drop More Crop)
        if any(term in asset for term in ["irrigation", "soil"]) or "drought" in dt:
            add_scheme_match(
                "PMKSY",
                "Micro-Irrigation Drought Shield: 45% to 55% subsidy for drip and sprinkler systems to withstand severe water deficits.",
                "MEDIUM"
            )

        # 10. MIDH (Horticulture Recovery)
        if any(term in asset for term in ["crop", "tree", "orchard"]) or any(term in dt for term in ["hail", "cyclone", "frost"]):
            add_scheme_match(
                "MIDH",
                f"Horticulture Orchard Rebuilding: If growing fruit trees, spices, or polyhouses damaged by {disaster_type}, MIDH provides up to ₹1 Lakh/ha for canopy restoration and re-planting.",
                "HIGH" if "hail" in dt or "cyclone" in dt else "MEDIUM"
            )

        # 11. MGNREGA (Farmland Rebuilding Labor)
        if any(term in asset for term in ["soil", "land", "house", "irrigation", "equipment"]) or any(term in dt for term in ["flood", "landslide", "earthquake"]):
            task = "clearing silt and debris" if "flood" in dt or "landslide" in dt else f"repairing {disaster_type}-damaged farm bunds and ponds"
            add_scheme_match(
                "MGNREGA",
                f"100% Free Labor Support: Deploy government-paid MGNREGA workers from your Panchayat to perform {task} directly on your farm without out-of-pocket costs.",
                "HIGH"
            )

        # 12. PM-PRANAM (Ecological Soil Amelioration)
        if any(term in asset for term in ["soil", "land"]):
            add_scheme_match(
                "PM_PRANAM",
                f"Biological Soil Revival: Special package of bio-fertilizers and organic soil conditioners to restore beneficial soil microbiology killed by {disaster_type} waterlogging.",
                "MEDIUM"
            )

        # 13. PM-KUSUM (Solar Irrigation Resilience)
        if any(term in asset for term in ["irrigation", "equipment"]) or any(term in dt for term in ["cyclone", "drought"]):
            add_scheme_match(
                "PM_KUSUM",
                f"Disaster-Resilient Solar Power: 60% subsidy for solar water pumps (3-7.5 HP) that operate independently of grid power lines destroyed by {disaster_type}.",
                "HIGH" if "cyclone" in dt else "MEDIUM"
            )

        # 14. PMSBY (Accidental Life & Injury Protection)
        if any(term in asset for term in ["family", "person", "house"]) or "lightning" in dt:
            add_scheme_match(
                "PMSBY",
                f"Personal Injury & Life Cover: Up to ₹2 Lakh insurance cover for accidental death or permanent disability caused by {disaster_type} (e.g. lightning, wall collapse, flash flood).",
                "HIGH"
            )

        # 15. PM-KISAN (Guaranteed Baseline Liquidity)
        add_scheme_match(
            "PM_KISAN",
            "Guaranteed Direct Cash Baseline: ₹6,000/year unconditional DBT into your bank account to purchase replacement seeds, fertilizers, and diesel during distress.",
            "MEDIUM"
        )

        # Deduplicate while preserving order and prioritization
        seen_codes = set()
        deduped = []
        for item in matched_schemes:
            code = item["scheme"]["scheme_code"]
            if code not in seen_codes:
                seen_codes.add(code)
                deduped.append(item)

        return {
            "query_summary": {
                "disaster_type": disaster_type,
                "affected_asset": affected_asset,
                "insurance_status": insurance_status,
                "damage_type": damage_type or "General Disaster Damage",
                "state_name": state_name or "All States"
            },
            "recommendations_count": len(deduped),
            "recommendations": deduped,
            "statutory_disclaimer": (
                "LEGAL NOTICE & STATUTORY DISCLAIMER: AgriGuard provides informational advisory to assist Indian farmers in discovering potentially applicable "
                "government support schemes. AgriGuard does NOT guarantee eligibility, claim acceptance, or monetary disbursement. All schemes are "
                "governed by official Central/State gazette notifications, district revenue surveys, policy terms, and competent administrative authorities."
            )
        }
