from typing import List, Dict, Any, Optional

class GovernmentSchemeService:
    """
    Intelligent Government Support & Disaster Assistance Recommendation Engine.
    Matches farmers with official Indian agricultural welfare & disaster relief schemes.
    Includes comprehensive criteria, evidence checklists, claim steps, and legal disclaimers.
    """

    SCHEMES_DATABASE = [
        {
            "scheme_code": "MIDH",
            "scheme_name": "Mission for Integrated Development of Horticulture (MIDH)",
            "category": "Horticulture Recovery",
            "icon": "Sprout",
            "color": "amber",
            "summary": "Financial assistance for rejuvenating horticulture plantations (fruits, vegetables, spices) severely damaged by natural calamities like earthquakes, landslides, and floods.",
            "why_relevant": "Provides high-value subsidies for replacing uprooted orchards and collapsed polyhouses/greenhouses after severe earth or water displacement.",
            "eligibility_notes": "Farmers engaged in horticulture (orchards, polyhouses) in MIDH-notified districts whose plantations suffered more than 50% damage.",
            "claim_guidance": "1. Inform the District Horticulture Officer (DHO) immediately.\n2. Submit geo-tagged damage photos and land records.\n3. Wait for the joint inspection by the District Assessment Committee.",
            "required_evidence": [
                "Geo-tagged photos of uprooted orchards/polyhouses",
                "Land Ownership Documents (RoR)",
                "Previous MIDH registration (if any)"
            ],
            "official_portal_url": "https://midh.gov.in",
            "disclaimer": "Assistance is strictly for horticulture crops and protected cultivation infrastructure."
        },
        {
            "scheme_code": "MGNREGA",
            "scheme_name": "Mahatma Gandhi National Rural Employment Guarantee Act (MGNREGA) - Farm Rebuilding",
            "category": "Farm Rebuilding & Labor Support",
            "icon": "Building",
            "color": "teal",
            "summary": "Allows farmers to use government-funded rural labor to rebuild disaster-damaged farm infrastructure like cattle sheds, farm ponds, and land levelling.",
            "why_relevant": "Essential for clearing massive landslide debris, rebuilding earthquake-damaged cattle sheds, or de-silting flood-choked farm ponds using guaranteed government labor.",
            "eligibility_notes": "Small and marginal farmers; SC/ST households; and those with active Job Cards in the Gram Panchayat.",
            "claim_guidance": "1. Apply to the Gram Panchayat for farm infrastructure works under Category B (individual assets).\n2. Get the work approved in the Gram Sabha.\n3. Gram Rozgar Sahayak oversees the labor and material disbursement.",
            "required_evidence": [
                "Active MGNREGA Job Card",
                "Panchayat Resolution / Gram Sabha Approval",
                "Land Records"
            ],
            "official_portal_url": "https://nrega.nic.in",
            "disclaimer": "Subject to the district's annual labor budget and Gram Panchayat approval priority."
        },
        {
            "scheme_code": "PMFBY",
            "scheme_name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            "category": "Crop Insurance",
            "icon": "ShieldCheck",
            "color": "emerald",
            "summary": "Comprehensive safety-shield for standing crops and post-harvest losses caused by unpreventable natural risks like flood, inundation, drought, pests, and cyclones.",
            "why_relevant": "Covers localized disaster risk (inundation, landslide, hailstorm) and mid-season adversity for insured agricultural holdings.",
            "eligibility_notes": "Applicable to farmers who have enrolled and insured notified crops for the current season. Loss intimation must be submitted within 72 hours of disaster occurrence.",
            "claim_guidance": "1. Report claim on the Crop Insurance App or toll-free 14447 within 72h.\n2. Submit survey request to District Agriculture Officer or Bank Branch.\n3. Keep geotagged photos of inundated fields and harvest tags ready.\n4. Joint survey by insurance company and state officials will be conducted.",
            "required_evidence": [
                "72-Hour Loss Intimation Slip / Reference ID",
                "Land Record Document (Pahani / RoR / 7/12 Extract)",
                "Bank Passbook / Aadhaar linked account statement",
                "Timestamped Geotagged Field Damage Photos (from AgriGuard Evidence Locker)",
                "Sowing Certificate / Premium Deduction Receipt"
            ],
            "official_portal_url": "https://pmfby.gov.in",
            "disclaimer": "IMPORTANT: PMFBY claims require active seasonal insurance policy enrollment and mandatory intimation within 72 hours. Eligibility and payout are determined strictly as per state government notification norms."
        },
        {
            "scheme_code": "SDRF",
            "scheme_name": "State Disaster Response Fund (SDRF)",
            "category": "Disaster Relief Assistance",
            "icon": "AlertTriangle",
            "color": "rose",
            "summary": "Primary state government disaster relief mechanism for immediate relief assistance to farmers whose land, crops, cattle sheds, or silted farmland are damaged by notified natural disasters.",
            "why_relevant": "Provides input subsidy assistance for crop loss (>33% damage), desiltation of agricultural land (>3 inches silt), and loss of livestock or farm structures.",
            "eligibility_notes": "Applicable across state-notified disaster taluks/districts where crop/land damage exceeds 33% certified during official crop-cutting or joint revenue enumeration.",
            "claim_guidance": "1. Approach local Village Revenue Officer (VRO/Patwari) or Gram Panchayat.\n2. Submit representation for inclusion in the official village Damage Enumeration List (Panchavati / Girdawari).\n3. Input subsidy is directly credited to farmer's Aadhaar-linked Bank account (DBT).",
            "required_evidence": [
                "Village Revenue Land Document (RoR / Pahani)",
                "Joint Survey Crop Loss Assessment Report (Revenue + Agri Department)",
                "Farmer Identity Proof (Aadhaar Card)",
                "Bank Account Details (IFSC + Account Number)",
                "AgriGuard Satellite Damage Report with estimated affected percentage"
            ],
            "official_portal_url": "https://ndmindia.mha.gov.in/sdrf",
            "disclaimer": "NOTICE: SDRF is an ex-gratia relief mechanism operated directly by the District Revenue Authority. Relief amounts are subject to Ministry of Home Affairs SDRF/NDRF standard norm revisions."
        },
        {
            "scheme_code": "NDRF",
            "scheme_name": "National Disaster Response Fund (NDRF)",
            "category": "National Disaster Supplement",
            "icon": "Building",
            "color": "amber",
            "summary": "Central Government apex disaster relief fund that supplements State Disaster Response Fund (SDRF) when disaster magnitude is of severe nature beyond state resources.",
            "why_relevant": "Augments district relief funds in catastrophic disasters (severe floods, major earthquakes) enabling larger scale desiltation, dyke reconstruction, and long-term farmer rehabilitation.",
            "eligibility_notes": "NDRF supplements state disaster budgets at a macro level following central inter-ministerial team assessments; farmers receive funds routed via district SDRF treasuries.",
            "claim_guidance": "Follow the same district/revenue claim protocol as SDRF. When central disaster declarations are gazetted, relief caps and assistance packages expand.",
            "required_evidence": [
                "District Disaster Enumeration Enrollment",
                "Land Title Proof & Aadhaar Card",
                "Bank Account Linked to DBT PFMS"
            ],
            "official_portal_url": "https://ndmindia.mha.gov.in",
            "disclaimer": "NOTE: NDRF funds are allocated by the Union Government to State treasuries for severe natural calamities and are disbursed through existing District SDRF administrative channels."
        },
        {
            "scheme_code": "SOIL_HEALTH_CARD",
            "scheme_name": "Soil Health Card Scheme (SHC)",
            "category": "Soil Testing & Nutrient Restoration",
            "icon": "Sprout",
            "color": "teal",
            "summary": "Government sponsored soil diagnostic program providing customized nutrient advisory, corrective soil amendment dosage, and macronutrient/micronutrient status cards.",
            "why_relevant": "Essential after floods or volcanic ash fallout to test nutrient leaching, salinity/EC spikes, and pH acidification before spending capital on new seeds and fertilizers.",
            "eligibility_notes": "Open to all Indian agricultural landholders through District Soil Testing Laboratories (STLs) and Krishi Vigyan Kendras (KVKs).",
            "claim_guidance": "1. Collect composite soil cores (0-15cm depth) from 5 spots across the field.\n2. Submit sample to the nearest Village Agricultural Officer or STL.\n3. Request expedited post-flood soil card with electrical conductivity (EC) and organic carbon analysis.",
            "required_evidence": [
                "Soil Sample Bag with Field Identification Tag",
                "Farmer Survey Number / Khata Number",
                "AgriGuard Preliminary Soil Analysis Printout"
            ],
            "official_portal_url": "https://soilhealth.dac.gov.in",
            "disclaimer": "Connects directly with AgriGuard Soil Analysis module for immediate actionable restoration guidelines while formal laboratory cards are processed."
        },
        {
            "scheme_code": "KCC",
            "scheme_name": "Kisan Credit Card (KCC) Disaster Debt Restructuring",
            "category": "Agricultural Credit & Working Capital",
            "icon": "CreditCard",
            "color": "blue",
            "summary": "Subsidized working capital credit facility (at 4% effective interest with prompt repayment incentive) equipped with disaster loan restructuring & resowing support.",
            "why_relevant": "In notified disaster situations, banks convert short-term crop loans into medium-term loans (rescheduled over 3 to 5 years) and issue fresh working capital for re-sowing.",
            "eligibility_notes": "Available to all farmers, tenant cultivators, and oral lessees through commercial banks, RRBs, and primary agricultural credit societies (PACS).",
            "claim_guidance": "1. Submit request letter to financing bank branch citing the District Disaster Notification.\n2. Request moratorium / loan conversion under RBI disaster guidelines.\n3. Apply for additional contingent working capital limit for seed, diesel, and soil restoration purchase.",
            "required_evidence": [
                "Active KCC Passbook / Loan Sanction Letter",
                "District Collector Disaster Notification Copy",
                "Crop Loss Certification from Village Agricultural Officer",
                "Land Possession Certificate"
            ],
            "official_portal_url": "https://www.myscheme.gov.in/schemes/kcc",
            "disclaimer": "Restructuring of agricultural loans and moratorium periods are governed by RBI Master Directions on Relief Measures by Banks in Areas Affected by Natural Calamities."
        },
        {
            "scheme_code": "PM_KISAN",
            "scheme_name": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
            "category": "Direct Income Support",
            "icon": "Coins",
            "color": "indigo",
            "summary": "Direct benefit transfer of Rs 6,000 per year in three equal tranches of Rs 2,000 to assist landholding farmer families in procuring agricultural inputs.",
            "why_relevant": "Guaranteed income baseline to help absorb farm liquidity shocks; can be utilized towards immediate seed procurement and land preparation following disaster clearance.",
            "eligibility_notes": "All landholding farmer families having cultivable landholding in their names subject to constitutional and high-income exclusion criteria.",
            "claim_guidance": "Check beneficiary status on the PM-KISAN portal or via PM-KISAN mobile app with Aadhaar number. Ensure e-KYC and land seeding are verified.",
            "required_evidence": [
                "Aadhaar Number with active Mobile Linkage",
                "Seeded Land Records on State Portal",
                "Active Bank Account with NPCI Direct Benefit Transfer mapping"
            ],
            "official_portal_url": "https://pmkisan.gov.in",
            "disclaimer": "CLARIFICATION: PM-KISAN is a general statutory agricultural income support scheme; it does NOT constitute direct disaster indemnification or crop damage insurance."
        },
        {
            "scheme_code": "PMKSY",
            "scheme_name": "Pradhan Mantri Krishi Sinchayee Yojana (PMKSY - Per Drop More Crop)",
            "category": "Irrigation Infrastructure & Restoration",
            "icon": "Droplets",
            "color": "cyan",
            "summary": "Subsidized micro-irrigation (drip/sprinkler systems up to 55-70% subsidy) and farm water-harvesting pond (Farm Ponds) creation support.",
            "why_relevant": "Ideal for restoring earthquake-damaged or silt-choked surface irrigation channels by transitioning to subsidized high-efficiency micro-irrigation and recharging farm borewells.",
            "eligibility_notes": "All farmer categories, with preference for small, marginal, SC/ST, and women farmers in water-stressed or disaster-hit taluks.",
            "claim_guidance": "1. Apply online via the State Horticulture / Agriculture Department PMKSY portal.\n2. Submit field survey number and quotation from registered micro-irrigation vendor.\n3. Department engineers inspect field before issuing work sanction.",
            "required_evidence": [
                "Field Land Documents (RoR / Pahani)",
                "Borewell / Water Source Availability Certificate",
                "Aadhaar Card and Caste Certificate (if claiming higher subsidy percentage)"
            ],
            "official_portal_url": "https://pmksy.gov.in",
            "disclaimer": "Subsidy rates vary by state policy and farmer classification (up to 55% for general and up to 70% for small/marginal farmers in notified belts)."
        },
        {
            "scheme_code": "PMSBY",
            "scheme_name": "Pradhan Mantri Suraksha Bima Yojana (PMSBY)",
            "category": "Personal Accident Insurance",
            "icon": "HeartPulse",
            "color": "rose",
            "summary": "Affordable personal accident cover offering Rs 2 Lakh for accidental death or permanent total disability, and Rs 1 Lakh for permanent partial disability (premium Rs 20/year).",
            "why_relevant": "Provides essential financial protection to farmers and agricultural laborers in the unfortunate event of accidental injury, structure collapse during earthquakes, or flash flood accidents.",
            "eligibility_notes": "Individuals aged 18 to 70 years with an active savings bank account who have enabled annual auto-debit of Rs 20 premium.",
            "claim_guidance": "1. File intimation with the bank branch within 30 days of the accidental event.\n2. Submit claim form along with hospital discharge / disability certificate or police FIR/Post Mortem report.\n3. Bank submits document to authorized insurer for direct DBT settlement.",
            "required_evidence": [
                "PMSBY Policy Certificate / Bank Passbook showing Rs 20 debit",
                "Hospital Medical Disability Certificate or Police FIR",
                "Aadhaar Card of Claimant / Nominee",
                "Cancelled Cheque of Nominee's Bank Account"
            ],
            "official_portal_url": "https://www.jansuraksha.gov.in",
            "disclaimer": "CLAUSE: Claim settlement is subject to timely premium remittance, valid policy active status at time of accident, and submission of verified medical/police documentation."
        }
    ]

    @classmethod
    def get_all_schemes(cls) -> List[Dict[str, Any]]:
        return cls.SCHEMES_DATABASE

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
        Evaluate user answers to the 3-step decision flow:
        Step 1: What happened? (Flood, Earthquake, Volcano, Drought, Landslide, Extreme Rainfall)
        Step 2: What was affected? (Crop, Soil, House, Livestock, Farm Equipment, Irrigation, Family/Person)
        Step 3: Do you have crop insurance? (Yes, No, Not sure)
        """
        dt = disaster_type.lower()
        asset = affected_asset.lower()
        ins = insurance_status.lower()

        matched_schemes = []

        # 1. PMFBY Logic
        if "crop" in asset:
            if ins in ["yes", "insured", "not sure"]:
                matched_schemes.append({
                    "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "PMFBY"),
                    "match_reason": f"High Priority: Your crop was damaged by {disaster_type} and you have seasonal insurance. PMFBY covers localized {disaster_type.lower()} impact and post-harvest losses if notified within 72 hours.",
                    "priority": "HIGH"
                })
            else:
                pass

        # 2. SDRF Relief Assistance
        if any(term in asset for term in ["crop", "soil", "house", "livestock", "irrigation", "equipment"]):
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "SDRF"),
                "match_reason": f"State Disaster Relief ({state_name}): SDRF provides immediate input subsidy and ex-gratia assistance for land, crops, and infrastructure damaged by state-notified {disaster_type} events.",
                "priority": "HIGH"
            })

        # 3. NDRF
        if any(term in dt for term in ["flood", "earthquake", "volcano", "landslide"]) or "severe" in str(damage_type).lower():
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "NDRF"),
                "match_reason": f"Central Supplementary Relief: In catastrophic {disaster_type} disasters, central NDRF supplements {state_name}'s district relief treasuries with expanded assistance ceilings.",
                "priority": "MEDIUM"
            })

        # 4. Soil Health Card
        if any(term in asset for term in ["soil", "crop"]) or any(term in dt for term in ["flood", "volcano", "landslide", "earthquake"]):
            soil_impact = "silt accumulation" if "flood" in dt else ("volcanic ash acidification" if "volcano" in dt else f"topsoil displacement from {disaster_type}")
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "SOIL_HEALTH_CARD"),
                "match_reason": f"Post-{disaster_type} Soil Rejuvenation: Crucial for evaluating {soil_impact} and nutrient loss before spending capital on new seeds.",
                "priority": "HIGH" if "soil" in asset else "MEDIUM"
            })

        # 5. Kisan Credit Card
        if any(term in asset for term in ["crop", "irrigation", "equipment", "soil"]):
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "KCC"),
                "match_reason": f"Disaster Debt Restructuring: Banks reschedule active crop loans over 3-5 years in notified {disaster_type} calamity zones and disburse fresh working capital.",
                "priority": "HIGH"
            })

        # 6. PMKSY
        if any(term in asset for term in ["irrigation", "equipment"]):
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "PMKSY"),
                "match_reason": f"Irrigation Infrastructure Revival: Offers 55%-70% subsidy to restore micro-irrigation systems damaged by the {disaster_type}.",
                "priority": "HIGH"
            })

        # 7. PMSBY
        if any(term in asset for term in ["family", "person", "house"]):
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "PMSBY"),
                "match_reason": f"Personal Accident Cover: Provides up to Rs 2 Lakh protection for accidental injury or structural collapse caused by the {disaster_type}.",
                "priority": "HIGH"
            })

        # 8. MIDH (Horticulture)
        if any(term in asset for term in ["crop", "orchard", "greenhouse"]):
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "MIDH"),
                "match_reason": f"Horticulture Protection: If your farm grows fruits/vegetables or uses polyhouses, MIDH offers direct subsidy to rebuild after {disaster_type} damage.",
                "priority": "MEDIUM"
            })

        # 9. MGNREGA (Farm Rebuilding Labor)
        if any(term in asset for term in ["soil", "house", "irrigation", "equipment"]) or any(term in dt for term in ["landslide", "earthquake", "flood"]):
            rebuild_task = "clearing landslide debris" if "landslide" in dt else ("desilting ponds" if "flood" in dt else f"rebuilding {disaster_type} damaged structures")
            matched_schemes.append({
                "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "MGNREGA"),
                "match_reason": f"Labor Subsidy: Use government-paid labor through your Panchayat for {rebuild_task} on your personal farm.",
                "priority": "HIGH"
            })

        # 10. PM-KISAN (General Baseline Support)
        matched_schemes.append({
            "scheme": next(s for s in cls.SCHEMES_DATABASE if s["scheme_code"] == "PM_KISAN"),
            "match_reason": "Statutory Income Support: Unconditional direct benefit transfer of Rs 6,000/year to support immediate agricultural input costs.",
            "priority": "MEDIUM"
        })

        # Deduplicate while preserving order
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
                "state_name": state_name
            },
            "recommendations_count": len(deduped),
            "recommendations": deduped,
            "statutory_disclaimer": (
                "LEGAL NOTICE & STATUTORY DISCLAIMER: AgriGuard provides informational advisory to assist farmers in discovering potentially applicable "
                "government support schemes. AgriGuard does NOT guarantee eligibility, claim acceptance, or monetary disbursement. All schemes are "
                "governed by official gazette notifications, district revenue surveys, policy terms, and competent administrative authorities."
            )
        }
