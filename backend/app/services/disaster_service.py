import math
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import urllib.request

def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in kilometers between two lat/lon coordinates."""
    r = 6371.0  # Earth's radius in km
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(r * c, 1)

class DisasterService:
    """
    Multi-Hazard Early Warning & Monitoring Engine.
    Integrates authoritative seismic, volcanic, meteorological, drought, and flood data.
    Provides clear distinction between Official Alerts, AI Risk Assessments, and Demo Simulations.
    """

    # Baseline Authoritative Disaster Catalogs (15 authentic Indian reference events across 6 hazards)
    REFERENCE_EVENTS = [
        # --- 1. FLOOD EVENTS ---
        {
            "id": 1,
            "event_id": "HIST-CWC-2020-09-KRISHNA",
            "disaster_type": "Flood",
            "title": "Krishna River Basin Flash Inundation (Historical Reference)",
            "severity": "HIGH",
            "latitude": 16.5062,
            "longitude": 80.6480,
            "location_name": "Krishna Delta Lowlands, Andhra Pradesh",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2020-09-21",
            "timestamp": "2020-09-21T06:00:00Z",
            "source": "Copernicus EMS & Central Water Commission (CWC) Archives",
            "source_url": "https://cwc.gov.in/flood-forecast",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 45.0,
            "summary": "Historical September 2020 high-discharge event (450,000 cusecs) across Krishna delta lowlands. Catalogued as baseline reference for delta flood risk modeling.",
            "recommended_actions": [
                "Move livestock and power tillers to elevated bunds or community shelters immediately.",
                "Clear field boundary drainage sluices to accelerate natural gravity runoff.",
                "Disconnect electrical pump sets from submerged borewell terminals.",
                "Document standing water depth with timestamped photos for PMFBY/SDRF claims."
            ]
        },
        {
            "id": 2,
            "event_id": "HIST-CWC-2024-07-BRAHMAPUTRA",
            "disaster_type": "Flood",
            "title": "Brahmaputra Valley Riverine Inundation (Historical Reference)",
            "severity": "SEVERE",
            "latitude": 26.1820,
            "longitude": 91.7450,
            "location_name": "Kamrup & Morigaon Basin, Assam",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2024-07-08",
            "timestamp": "2024-07-08T04:30:00Z",
            "source": "Central Water Commission (CWC) & ASDMA",
            "source_url": "https://cwc.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 60.0,
            "summary": "Severe monsoon surge exceeding danger level by 1.8m in Brahmaputra valley. Silt deposition and paddy field inundation baseline.",
            "recommended_actions": [
                "Construct temporary earthen ring bunds to isolate low-lying seed nurseries.",
                "Prepare post-submergence silt clearing shovels and sandbag dykes.",
                "Procure flood-tolerant Sub1 paddy seed stocks for resowing."
            ]
        },
        {
            "id": 3,
            "event_id": "HIST-CWC-2018-08-PERIYAR",
            "disaster_type": "Flood",
            "title": "Periyar Basin Dam Overflow Inundation (Historical Reference)",
            "severity": "SEVERE",
            "latitude": 10.1600,
            "longitude": 76.4300,
            "location_name": "Aluva & Periyar Delta, Ernakulam, Kerala",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2018-08-16",
            "timestamp": "2018-08-16T10:00:00Z",
            "source": "Kerala State Disaster Management Authority (KSDMA) & CWC",
            "source_url": "https://ksdma.kerala.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 50.0,
            "summary": "Extreme reservoir spillway discharge and widespread alluvial plain submergence. Standard baseline for prolonged standing waterlogging.",
            "recommended_actions": [
                "Elevate motor starter panels and solar inverters above high-water marks.",
                "Apply biocides (Trichoderma harzianum) post-flood to halt root rot pathogens.",
                "Collect sediment samples for soil contamination testing."
            ]
        },

        # --- 2. DROUGHT EVENTS ---
        {
            "id": 4,
            "event_id": "HIST-NDAMS-2022-05-RAYALASEEMA",
            "disaster_type": "Drought",
            "title": "Rayalaseema Agricultural Drought & Soil Moisture Deficit (Historical Reference)",
            "severity": "MODERATE",
            "latitude": 15.8281,
            "longitude": 78.0373,
            "location_name": "Kurnool & Anantapur Semi-Arid Belt, Andhra Pradesh",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2022-05-30",
            "timestamp": "2022-05-30T10:00:00Z",
            "source": "National Drought Assessment and Monitoring System (NDAMS) / ICAR",
            "source_url": "https://icar.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 100.0,
            "summary": "Archived May 2022 pre-monsoon moisture deficit advisory. Catalogued as baseline for semi-arid evapotranspiration stress and aquifer depletion.",
            "recommended_actions": [
                "Initiate micro-irrigation or drip pulses during evening/early morning hours.",
                "Apply crop residue mulch (paddy straw, sugarcane bagasse) to conserve soil moisture.",
                "Consider anti-transpirant foliar sprays (1% KNO3 or kaolin clay suspension)."
            ]
        },
        {
            "id": 5,
            "event_id": "HIST-NDAMS-2023-09-MARATHWADA",
            "disaster_type": "Drought",
            "title": "Marathwada Kharif Moisture Stress & Dry Spell (Historical Reference)",
            "severity": "HIGH",
            "latitude": 19.8762,
            "longitude": 75.3433,
            "location_name": "Chhatrapati Sambhajinagar & Jalna, Maharashtra",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2023-09-12",
            "timestamp": "2023-09-12T08:00:00Z",
            "source": "Mahalanobis National Crop Forecast Centre (MNCFC) & IMD",
            "source_url": "https://mncfc.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 90.0,
            "summary": "Late-monsoon 28-day break resulting in soil moisture drop below 14% volumetric capacity in black cotton soils. Soybean and cotton stress baseline.",
            "recommended_actions": [
                "Open inter-row conservation furrows to trap occasional showers.",
                "Spray 2% Urea or DAP spray to extend leaf lifespan during moisture stress.",
                "Prioritize protective irrigation for flowering stage crops only."
            ]
        },
        {
            "id": 6,
            "event_id": "HIST-NDAMS-2021-06-BUNDELKHAND",
            "disaster_type": "Drought",
            "title": "Bundelkhand Chronic Pre-Kharif Drought (Historical Reference)",
            "severity": "MODERATE",
            "latitude": 25.4484,
            "longitude": 78.5685,
            "location_name": "Jhansi & Banda Tract, Uttar Pradesh / MP",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2021-06-15",
            "timestamp": "2021-06-15T12:00:00Z",
            "source": "UP State Disaster Management Authority & ICAR-CAFRI",
            "source_url": "https://upsdma.up.nic.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 110.0,
            "summary": "Severe depletion of groundwater reservoirs and delayed monsoon onset. Baseline for drought-tolerant pulse and millet contingency sowing.",
            "recommended_actions": [
                "Pre-treat seeds with Trichoderma and biofertilizers (Rhizobium) for deep root penetration.",
                "Deep plow fields across the slope before monsoon breaks to maximize infiltration.",
                "Adopt short-duration pulses (moong, urad) in place of water-intensive crops."
            ]
        },

        # --- 3. EARTHQUAKE EVENTS (OFFICIAL OBSERVATION ONLY; ZERO PREDICTION) ---
        {
            "id": 7,
            "event_id": "HIST-NCS-2021-04-GODAVARI",
            "disaster_type": "Earthquake",
            "title": "Godavari Fault Line Seismic Tremor (Historical Reference M 4.6)",
            "severity": "MODERATE",
            "latitude": 16.7100,
            "longitude": 81.0950,
            "location_name": "Godavari Fault Line Regional Epicenter, Andhra Pradesh",
            "magnitude": 4.6,
            "depth_km": 12.0,
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2021-04-12",
            "timestamp": "2021-04-12T14:22:10Z",
            "source": "National Centre for Seismology (NCS) Catalog",
            "source_url": "https://seismo.gov.in/recent-earthquakes",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 60.0,
            "summary": "Historical moderate shallow tectonic event recorded on Godavari fault zone. Catalogued as regional seismic vulnerability baseline for agricultural infrastructure.",
            "recommended_actions": [
                "Inspect underground PVC irrigation mains and borewell casing for sheared joints or silt intrusion.",
                "Check perimeter retaining walls, bunds, and grain silos for diagonal shear cracking.",
                "Report visible farm and infrastructure damage via the AgriGuard Report Damage portal.",
                "Follow official district disaster management authority safety directives."
            ]
        },
        {
            "id": 8,
            "event_id": "HIST-NCS-2023-11-DELHINCR",
            "disaster_type": "Earthquake",
            "title": "Delhi-NCR Regional Intraplate Tremor (Historical Reference M 4.0)",
            "severity": "LOW",
            "latitude": 28.6139,
            "longitude": 77.2090,
            "location_name": "Delhi-Haryana Border Fault Zone",
            "magnitude": 4.0,
            "depth_km": 10.0,
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2023-11-03",
            "timestamp": "2023-11-03T18:05:00Z",
            "source": "National Centre for Seismology (NCS)",
            "source_url": "https://seismo.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 40.0,
            "summary": "Minor intraplate tremor along Delhi-Haridwar ridge. Baseline for tubewell casing vibration and peri-urban farm storage stability.",
            "recommended_actions": [
                "Inspect high-mast tube lights and transformer mountings in agricultural sheds.",
                "Check unreinforced brick boundary walls of godowns for minor settlement.",
                "Restart drip pumps only after checking pressure manometer gauges."
            ]
        },
        {
            "id": 9,
            "event_id": "HIST-NCS-2020-09-KOYNA",
            "disaster_type": "Earthquake",
            "title": "Koyna Reservoir-Triggered Seismic Tremor (Historical Reference M 4.2)",
            "severity": "MODERATE",
            "latitude": 17.4000,
            "longitude": 73.7500,
            "location_name": "Koyna-Warna Seismic Zone, Satara, Maharashtra",
            "magnitude": 4.2,
            "depth_km": 8.0,
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2020-09-02",
            "timestamp": "2020-09-02T22:15:00Z",
            "source": "National Centre for Seismology (NCS) / USGS",
            "source_url": "https://seismo.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 50.0,
            "summary": "Reservoir-triggered shallow tectonic tremor. Catalogued as baseline for hillside irrigation piping and terraced water tank integrity.",
            "recommended_actions": [
                "Inspect plastic lining in farm ponds (shet-tale) for tear or displacement.",
                "Verify hillside contour canal bunds for tensile fissures.",
                "Check submersible pump cables for tension snags."
            ]
        },

        # --- 4. LANDSLIDE EVENTS (GSI NLSM SUSCEPTIBILITY + RAINFALL TRIGGER) ---
        {
            "id": 10,
            "event_id": "HIST-GSI-2024-07-WAYANAD",
            "disaster_type": "Landslide",
            "title": "Wayanad Western Ghats Torrential Debris Flow (Historical Reference)",
            "severity": "SEVERE",
            "latitude": 11.5300,
            "longitude": 76.1500,
            "location_name": "Meppadi & Chooralmala Slopes, Wayanad, Kerala",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2024-07-30",
            "timestamp": "2024-07-30T02:00:00Z",
            "source": "Geological Survey of India (GSI) & SDMA Kerala",
            "source_url": "https://gsi.gov.in/webcenter/portal/OCBIS/pageLandslide",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 25.0,
            "summary": "Catastrophic slope failure following >350mm/24h torrential rainfall. GSI NLSM Very High Susceptibility zone. InSAR displacement decorrelated due to thick canopy.",
            "recommended_actions": [
                "Immediate evacuation of plantation laborers from natural gullies and toe slopes.",
                "Maintain open contour cut-off drains to intercept surface torrents.",
                "Implement Vetiver grass bio-engineering on terraced coffee and tea slopes."
            ]
        },
        {
            "id": 11,
            "event_id": "HIST-GSI-2023-08-SHIMLA",
            "disaster_type": "Landslide",
            "title": "Shimla-Kullu Escarpment Landslide & Debris Flow (Historical Reference)",
            "severity": "HIGH",
            "latitude": 31.1048,
            "longitude": 77.1734,
            "location_name": "Shimla Hills & Giri River Valley, Himachal Pradesh",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2023-08-14",
            "timestamp": "2023-08-14T07:15:00Z",
            "source": "Geological Survey of India (GSI) & HPSDMA",
            "source_url": "https://hpsdma.nic.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 35.0,
            "summary": "Steep cut-slope failures along apple orchard terraces triggered by cloudburst. Baseline for colluvial layer saturation and retaining wall shear.",
            "recommended_actions": [
                "Inspect weep holes in masonry dry-stone retaining walls (kuttas); clear clogged silt.",
                "Seal crown tension cracks in upper orchards with clay pug to avoid water infiltration.",
                "Divert roof and terrace runoff directly into natural rocky nallahs."
            ]
        },
        {
            "id": 12,
            "event_id": "HIST-GSI-2020-10-EASTGHATS",
            "disaster_type": "Landslide",
            "title": "Eastern Ghats Terraced Slope Debris Flow (Historical Reference)",
            "severity": "MODERATE",
            "latitude": 17.9250,
            "longitude": 82.9500,
            "location_name": "Eastern Ghats Terraced Slopes, Visakhapatnam, Andhra Pradesh",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2020-10-18",
            "timestamp": "2020-10-18T11:20:00Z",
            "source": "Geological Survey of India (GSI) Landslide Division Archives",
            "source_url": "https://gsi.gov.in/webcenter/portal/OCBIS/pageLandslide",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 30.0,
            "summary": "Historical debris flow event on saturated colluvial plantation slope. Catalogued as slope shear vulnerability reference.",
            "recommended_actions": [
                "Maintain contour drainage ditches free of vegetative debris.",
                "Evacuate farm workers from steep cut-slopes and ravines during peak downpours.",
                "Inspect terraced bunds for tension cracks."
            ]
        },

        # --- 5. VOLCANO (BARREN ISLAND ARC; MAINLAND INDIA RISK = 0) ---
        {
            "id": 13,
            "event_id": "HIST-GSI-2021-08-BARREN",
            "disaster_type": "Volcano",
            "title": "Barren Island Ash Dispersion Advisory (Historical Reference)",
            "severity": "LOW",
            "latitude": 12.2780,
            "longitude": 93.8580,
            "location_name": "Barren Island Volcanic Arc, Andaman Sea",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2021-08-15",
            "timestamp": "2021-08-15T09:15:00Z",
            "source": "Darwin VAAC / Geological Survey of India (GSI) Archives",
            "source_url": "https://gsi.gov.in/webcenter/portal/OCBIS/pageBarrenIsland",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 250.0,
            "summary": "Archived volcanic ash advisory from Barren Island arc (India's sole active volcano; mainland India has zero active volcanoes). Catalogued as baseline dispersion case for aerosol optical depth modeling.",
            "recommended_actions": [
                "Cover open farm ponds and surface drinking water reservoirs if within windward drift.",
                "Wash light airborne ash particles off broadleaf vegetable canopies with overhead misting.",
                "Inspect soil pH if significant acidic ash fall occurs (apply agricultural lime/dolomite if acidified).",
                "Keep farm animals inside covered sheds during periods of heavy haze."
            ]
        },

        # --- 6. EXTREME RAINFALL / CYCLONES ---
        {
            "id": 14,
            "event_id": "HIST-IMD-2023-12-MICHAUNG",
            "disaster_type": "Extreme Rainfall",
            "title": "Severe Cyclonic Storm Michaung Coastal Torrent (Historical Reference)",
            "severity": "SEVERE",
            "latitude": 15.5000,
            "longitude": 80.0500,
            "location_name": "Bapatla & Ongole Coastal Corridor, Andhra Pradesh",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2023-12-05",
            "timestamp": "2023-12-05T06:00:00Z",
            "source": "India Meteorological Department (IMD) Cyclone Warning Division",
            "source_url": "https://mausam.imd.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 85.0,
            "summary": "Severe cyclonic squall producing >250mm/24h precipitation and gale winds causing massive paddy lodging and coastal canal breaches.",
            "recommended_actions": [
                "Drain flooded paddy fields within 48 hours to preserve grain germination quality.",
                "Spray 5% salt solution (NaCl) on mature unharvested panicles to prevent pre-harvest sprouting.",
                "Stake lodged horticultural crops and harvest mature vegetables immediately."
            ]
        },
        {
            "id": 15,
            "event_id": "HIST-IMD-2021-11-BAYBENGAL",
            "disaster_type": "Extreme Rainfall",
            "title": "Bay of Bengal Deep Depression Cyclonic Rainfall (Historical Reference)",
            "severity": "HIGH",
            "latitude": 17.6868,
            "longitude": 83.2185,
            "location_name": "North Coastal Andhra Corridor",
            "alert_status": "HISTORICAL_BASELINE",
            "event_date": "2021-11-10",
            "timestamp": "2021-11-10T03:45:00Z",
            "source": "India Meteorological Department (IMD) Cyclonic Bulletins",
            "source_url": "https://mausam.imd.gov.in",
            "is_official": False,
            "is_historical_reference": True,
            "is_demo": False,
            "affected_radius_km": 75.0,
            "summary": "Archived November 2021 cyclonic depression producing >120mm/24h precipitation in coastal tracts. Used as heavy rainfall runoff baseline.",
            "recommended_actions": [
                "Suspend foliar pesticide spraying and top-dress nitrogen applications.",
                "Stake tall crops (sugarcane, banana, maize) to mitigate lodging from heavy wind gusts.",
                "Dig peripheral trenches around nurseries to divert torrential storm runoff.",
                "Monitor farm bunds for breach or overflow."
            ]
        }
    ]

    # Pre-built realistic Simulation Scenarios for college & hackathon demonstrations
    DEMO_SCENARIOS = {
        "flood": {
            "disaster_type": "Flood",
            "title": "SIMULATED: Extreme Inundation & Dam Overspill Scenario",
            "severity": "SEVERE",
            "location_name": "Simulated Delta Agricultural Basin",
            "source": "AgriGuard Disaster Simulation Engine (DEMO)",
            "is_official": False,
            "is_demo": True,
            "affected_radius_km": 35.0,
            "summary": "DEMO SCENARIO: Simulated upstream dam discharge and persistent torrential cloudburst has caused extensive flooding across 68% of the field area. Waterlogging detected with 57% estimated vegetation loss.",
            "recommended_actions": [
                "DEMO ACTION: Evacuate livestock to higher ground immediately.",
                "DEMO ACTION: Create drainage cuts to release standing water once flood peak recedes.",
                "DEMO ACTION: Prepare digital proof locker for PMFBY expedited claim filing."
            ],
            "metrics": {
                "flood_risk_score": 88.0,
                "earthquake_exposure_score": 12.0,
                "volcanic_exposure_score": 1.0,
                "extreme_rainfall_score": 85.0,
                "drought_risk_score": 5.0,
                "overall_risk_category": "SEVERE",
                "affected_area_percentage": 68.0,
                "crop_damage_level": "HIGH",
                "crop_damage_percentage": 62.0,
                "soil_damage_level": "MODERATE",
                "waterlogging_status": "SEVERE (Standing Water Detected)",
                "vegetation_loss_percentage": 57.0,
                "recovery_score": 38.0,
                "estimated_recovery_days": 21,
                "infrastructure_damage": [
                    {"component": "Irrigation Channels", "status": "Submerged & Silted", "severity": "HIGH"},
                    {"component": "Borewell Motors", "status": "Inundated, Power Tripped", "severity": "SEVERE"},
                    {"component": "Perimeter Farm Bunds", "status": "Breached at 2 Points", "severity": "MODERATE"}
                ]
            }
        },
        "drought": {
            "disaster_type": "Drought",
            "title": "SIMULATED: Severe Semi-Arid Soil Desiccation & Drought Scenario",
            "severity": "HIGH",
            "location_name": "Simulated Semi-Arid Rainfed Basin",
            "source": "AgriGuard Drought Simulation Engine (DEMO)",
            "is_official": False,
            "is_demo": True,
            "affected_radius_km": 80.0,
            "summary": "DEMO SCENARIO: 35 consecutive dry days with volumetric root-zone soil moisture dropping to 9.5%. Severe leaf wilting, flower drop, and capillary salinity concentration.",
            "recommended_actions": [
                "DEMO ACTION: Apply organic crop residue mulch to preserve remaining root moisture.",
                "DEMO ACTION: Administer nocturnal drip pulses with potassium nitrate anti-transpirant.",
                "DEMO ACTION: Register for PMFBY mid-season localized drought relief."
            ],
            "metrics": {
                "flood_risk_score": 2.0,
                "earthquake_exposure_score": 5.0,
                "volcanic_exposure_score": 0.5,
                "extreme_rainfall_score": 5.0,
                "drought_risk_score": 84.0,
                "overall_risk_category": "HIGH",
                "affected_area_percentage": 75.0,
                "crop_damage_level": "HIGH",
                "crop_damage_percentage": 58.0,
                "soil_damage_level": "MODERATE (Surface Desiccation Cracks)",
                "waterlogging_status": "NONE",
                "vegetation_loss_percentage": 42.0,
                "recovery_score": 45.0,
                "estimated_recovery_days": 25,
                "infrastructure_damage": [
                    {"component": "Tubewell Water Table", "status": "Depleted by 14m", "severity": "HIGH"},
                    {"component": "Drip Emitter Lines", "status": "Mineral / Salt Clogging", "severity": "MODERATE"},
                    {"component": "Farm Pond", "status": "Completely Dried Up", "severity": "SEVERE"}
                ]
            }
        },
        "earthquake": {
            "disaster_type": "Earthquake",
            "title": "SIMULATED: Significant Regional Seismic Event (M 5.8 Depth 10km)",
            "severity": "HIGH",
            "location_name": "Simulated Epicentral Agricultural Belt",
            "magnitude": 5.8,
            "depth_km": 10.0,
            "source": "AgriGuard Seismic Simulation Engine (DEMO)",
            "is_official": False,
            "is_demo": True,
            "affected_radius_km": 80.0,
            "summary": "DEMO SCENARIO: Simulated strong ground motion within 22km of the field. Surface fractures and infrastructure damage to farm buildings, borewells, and irrigation piping assessed.",
            "recommended_actions": [
                "DEMO ACTION: Inspect borewells for collapsed casing or muddy silt discharge.",
                "DEMO ACTION: Check farm houses and storage sheds for structural wall instability.",
                "DEMO ACTION: Submit farmer damage claim to SDRF / District Relief Commissioner."
            ],
            "metrics": {
                "flood_risk_score": 8.0,
                "earthquake_exposure_score": 78.0,
                "volcanic_exposure_score": 2.0,
                "extreme_rainfall_score": 10.0,
                "drought_risk_score": 15.0,
                "overall_risk_category": "HIGH",
                "affected_area_percentage": 35.0,
                "crop_damage_level": "MODERATE",
                "crop_damage_percentage": 28.0,
                "soil_damage_level": "MODERATE",
                "waterlogging_status": "NONE",
                "vegetation_loss_percentage": 18.0,
                "recovery_score": 52.0,
                "estimated_recovery_days": 18,
                "infrastructure_damage": [
                    {"component": "Underground Irrigation Pipeline", "status": "Sheared Joints & Pressure Loss", "severity": "SEVERE"},
                    {"component": "Borewell Shaft", "status": "Misaligned Casing & Silt Intrusion", "severity": "HIGH"},
                    {"component": "Grain Storage Shed", "status": "Diagonal Wall Cracking", "severity": "MODERATE"},
                    {"component": "Farm Approach Road", "status": "Fissured Surface & Partial Blockage", "severity": "MODERATE"}
                ]
            }
        },
        "volcano": {
            "disaster_type": "Volcano",
            "title": "SIMULATED: Volcanic Ash Fall & Tephra Deposition Advisory",
            "severity": "MODERATE",
            "location_name": "Simulated Downwind Agricultural Zone",
            "source": "AgriGuard Volcanic Hazard Simulation Engine (DEMO)",
            "is_official": False,
            "is_demo": True,
            "affected_radius_km": 150.0,
            "summary": "DEMO SCENARIO: Simulated sub-plinian eruption plume causing fine acidic ash deposition across crop canopies and surface reservoirs. Leaf stomatal blockage and soil acidification assessed.",
            "recommended_actions": [
                "DEMO ACTION: Shake or gently spray leaves with water to remove abrasive silicate ash.",
                "DEMO ACTION: Test soil pH immediately; acidic ash requires agricultural lime application.",
                "DEMO ACTION: Restrict livestock grazing on ash-coated forage to avoid gastrointestinal irritation."
            ],
            "metrics": {
                "flood_risk_score": 5.0,
                "earthquake_exposure_score": 25.0,
                "volcanic_exposure_score": 74.0,
                "extreme_rainfall_score": 15.0,
                "drought_risk_score": 10.0,
                "overall_risk_category": "MODERATE",
                "affected_area_percentage": 42.0,
                "crop_damage_level": "MODERATE",
                "crop_damage_percentage": 38.0,
                "soil_damage_level": "MODERATE (Acid Ash Layer)",
                "waterlogging_status": "NONE",
                "vegetation_loss_percentage": 32.0,
                "recovery_score": 60.0,
                "estimated_recovery_days": 14,
                "infrastructure_damage": [
                    {"component": "Greenhouse / Shade Nets", "status": "Heavy Ash Weight Sagging", "severity": "MODERATE"},
                    {"component": "Farm Water Reservoirs", "status": "Suspended Ash Turbidity", "severity": "HIGH"},
                    {"component": "Solar Irrigation Panels", "status": "Photovoltaic Soiling (70% output drop)", "severity": "HIGH"}
                ]
            }
        }
    }

    @classmethod
    def seed_disaster_database_if_empty(cls, db: Optional[Any] = None) -> int:
        """
        Check if disaster_events table is empty and automatically populate authentic baseline events.
        """
        if db is None:
            return 0
        try:
            from app.models.disaster import DisasterEvent
            count = db.query(DisasterEvent).count()
            if count == 0:
                for item in cls.REFERENCE_EVENTS:
                    ev = DisasterEvent(
                        disaster_type=item["disaster_type"],
                        title=item["title"],
                        severity=item["severity"],
                        latitude=item["latitude"],
                        longitude=item["longitude"],
                        location_name=item["location_name"],
                        magnitude=item.get("magnitude"),
                        depth_km=item.get("depth_km"),
                        alert_status=item.get("alert_status", "HISTORICAL_BASELINE"),
                        source=item["source"],
                        source_url=item.get("source_url"),
                        event_id=item.get("event_id"),
                        event_date=item.get("event_date"),
                        is_official=item.get("is_official", False),
                        is_historical_reference=item.get("is_historical_reference", True),
                        is_demo=item.get("is_demo", False),
                        affected_radius_km=item.get("affected_radius_km", 30.0),
                        summary=item["summary"],
                        recommended_actions=json.dumps(item.get("recommended_actions", [])),
                        created_at=datetime.utcnow()
                    )
                    db.add(ev)
                db.commit()
                return len(cls.REFERENCE_EVENTS)
            return count
        except Exception as e:
            try:
                db.rollback()
            except Exception:
                pass
            return 0

    @classmethod
    def fetch_usgs_earthquakes_live(
        cls,
        min_magnitude: float = 4.0,
        limit: int = 10,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        max_radius_km: float = 1500.0
    ) -> List[Dict[str, Any]]:
        """
        Query the 365-day USGS FDSNWS GeoJSON catalog for real tectonic events.
        Returns authentic official seismic events; falls back safely to empty list if offline or timed out.
        """
        events = []
        try:
            from app.services.usgs_earthquake_service import USGSEarthquakeService

            live_catalog = USGSEarthquakeService.fetch_all_day()
            for parsed in live_catalog:
                mag = parsed.get("magnitude")
                if mag is None or mag < min_magnitude:
                    continue
                if lat is not None and lon is not None:
                    dist = haversine_distance_km(lat, lon, parsed["latitude"], parsed["longitude"])
                    parsed = dict(parsed)
                    parsed["distance_km"] = dist
                    if dist > max_radius_km:
                        continue
                parsed.setdefault(
                    "recommended_actions",
                    [
                        "Inspect underground PVC irrigation pipelines for pressure drops or sheared joints.",
                        "Check tubewell and borewell motors for silt/sand intrusion before powering on.",
                        "Survey farm boundary retaining walls and grain storage silos for diagonal structural cracks.",
                        "Report confirmed farm infrastructure losses through AgriGuard Damage Reporting.",
                    ],
                )
                events.append(parsed)
                if len(events) >= limit:
                    break
        except Exception:
            events = []

        if events:
            return events

        try:
            end_date = datetime.utcnow().date()
            start_date = end_date - timedelta(days=365)
            url = (
                "https://earthquake.usgs.gov/fdsnws/event/1/query"
                f"?format=geojson&starttime={start_date.isoformat()}"
                f"&endtime={end_date.isoformat()}&orderby=time"
                f"&minmagnitude={min_magnitude}&limit={limit}"
            )
            if lat is not None and lon is not None:
                max_radius_deg = max_radius_km / 111.0
                url += f"&latitude={lat}&longitude={lon}&maxradius={max_radius_deg}"
            else:
                url += "&minlatitude=5.0&maxlatitude=38.0&minlongitude=65.0&maxlongitude=100.0"

            req = urllib.request.Request(
                url,
                headers={"User-Agent": "AgriGuard/2.0 (Agricultural Disaster Warning System)"}
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                from app.services.usgs_earthquake_service import USGSEarthquakeService
                for feature in data.get("features", []):
                    parsed = USGSEarthquakeService.parse_feature(feature)
                    if parsed:
                        events.append(parsed)
        except Exception:
            pass
        return events

    @classmethod
    def get_all_disasters(
        cls,
        user_lat: Optional[float] = None,
        user_lon: Optional[float] = None,
        db: Optional[Any] = None,
        disaster_type: Optional[str] = None,
        severity: Optional[str] = None,
        state_name: Optional[str] = None,
        alert_status: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Return active and reference disaster events with multi-criteria filtering:
        disaster_type, severity, state_name, alert_status, and limit.
        Includes live USGS seismic observations if network is available.
        Calculates distance to user's coordinates when user_lat / user_lon are supplied.
        """
        events: List[Dict[str, Any]] = []

        # 1. Try querying Database
        if db is not None:
            try:
                from app.models.disaster import DisasterEvent
                cls.seed_disaster_database_if_empty(db)

                query = db.query(DisasterEvent)
                if disaster_type:
                    query = query.filter(DisasterEvent.disaster_type.ilike(f"%{disaster_type.strip()}%"))
                if severity:
                    query = query.filter(DisasterEvent.severity.ilike(severity.strip()))
                if alert_status:
                    query = query.filter(DisasterEvent.alert_status.ilike(alert_status.strip()))
                if state_name:
                    st = state_name.strip()
                    query = query.filter(
                        (DisasterEvent.location_name.ilike(f"%{st}%")) |
                        (DisasterEvent.title.ilike(f"%{st}%"))
                    )

                db_rows = query.all()
                for row in db_rows:
                    rec_actions = []
                    if row.recommended_actions:
                        try:
                            rec_actions = json.loads(row.recommended_actions)
                        except Exception:
                            rec_actions = [row.recommended_actions]

                    events.append({
                        "id": row.id,
                        "event_id": row.event_id or f"EV-{row.id}",
                        "disaster_type": row.disaster_type,
                        "title": row.title,
                        "severity": row.severity,
                        "latitude": row.latitude,
                        "longitude": row.longitude,
                        "location_name": row.location_name,
                        "magnitude": row.magnitude,
                        "depth_km": row.depth_km,
                        "alert_status": row.alert_status,
                        "event_date": row.event_date,
                        "timestamp": f"{row.event_date}T00:00:00Z" if row.event_date else datetime.utcnow().isoformat(),
                        "source": row.source,
                        "source_url": row.source_url,
                        "is_official": row.is_official,
                        "is_historical_reference": row.is_historical_reference,
                        "is_demo": row.is_demo,
                        "affected_radius_km": row.affected_radius_km,
                        "summary": row.summary,
                        "recommended_actions": rec_actions
                    })
            except Exception:
                events = []

        # 2. In-Memory fallback if DB empty or unavailable
        if not events:
            for e in cls.REFERENCE_EVENTS:
                item = dict(e)
                # Apply in-memory filters
                if disaster_type and disaster_type.lower() not in item["disaster_type"].lower():
                    continue
                if severity and severity.upper() != item["severity"].upper():
                    continue
                if alert_status and alert_status.upper() != item.get("alert_status", "HISTORICAL_BASELINE").upper():
                    continue
                if state_name:
                    st = state_name.lower()
                    if st not in item["location_name"].lower() and st not in item["title"].lower():
                        continue
                events.append(item)

        # 3. Augment with Live USGS seismic events (if no disaster_type filter or earthquake included)
        if disaster_type is None or "earthquake" in disaster_type.lower():
            live_eqs = cls.fetch_usgs_earthquakes_live(lat=user_lat, lon=user_lon)
            if live_eqs:
                if state_name:
                    st = state_name.lower()
                    live_eqs = [
                        e for e in live_eqs
                        if st in (e.get("location_name") or "").lower()
                        or st in (e.get("title") or "").lower()
                    ]
                if severity:
                    live_eqs = [
                        e for e in live_eqs
                        if (e.get("severity") or "").upper() == severity.strip().upper()
                    ]
                if alert_status:
                    live_eqs = [
                        e for e in live_eqs
                        if (e.get("alert_status") or "").upper() == alert_status.strip().upper()
                    ]
                events = live_eqs + events

        # 4. Compute Distance & Nearby Flag
        for item in events:
            if user_lat is not None and user_lon is not None:
                dist = haversine_distance_km(user_lat, user_lon, item["latitude"], item["longitude"])
                item["distance_km"] = dist
                item["is_nearby"] = dist <= item.get("affected_radius_km", 50.0) * 1.5
            else:
                item["distance_km"] = None
                item["is_nearby"] = False

        # 5. Sort: by distance if coordinates provided, otherwise by severity weight
        sev_weights = {"SEVERE": 4, "HIGH": 3, "MODERATE": 2, "LOW": 1}
        if user_lat is not None and user_lon is not None:
            events.sort(key=lambda x: (x["distance_km"] is None, x["distance_km"] or 999999))
        else:
            events.sort(key=lambda x: sev_weights.get(x.get("severity", "LOW"), 0), reverse=True)

        if limit is not None and limit > 0:
            events = events[:limit]

        return events

    @classmethod
    def evaluate_field_risk(cls, field_lat: float, field_lon: float, soil_moisture: Optional[float] = None, rainfall_mm: Optional[float] = None) -> Dict[str, Any]:
        """
        Compute multi-hazard risk exposure scores for a specific farm field.
        Combines distance to known events with environmental metrics.
        """
        disasters = cls.get_all_disasters(field_lat, field_lon)

        flood_event = next((d for d in disasters if d["disaster_type"] == "Flood"), None)
        eq_event = next((d for d in disasters if d["disaster_type"] == "Earthquake"), None)
        volc_event = next((d for d in disasters if d["disaster_type"] == "Volcano"), None)
        rain_event = next((d for d in disasters if d["disaster_type"] == "Extreme Rainfall"), None)
        drought_event = next((d for d in disasters if "drought" in d["disaster_type"].lower()), None)

        # 1. Flood Risk calculation (Distance + Soil Moisture + Rainfall)
        base_flood = 15.0
        if flood_event and flood_event["distance_km"] is not None:
            dist = flood_event["distance_km"]
            if dist < 20.0:
                base_flood = max(base_flood, 82.0)
            elif dist < 50.0:
                base_flood = max(base_flood, 65.0)
            elif dist < 100.0:
                base_flood = max(base_flood, 42.0)

        if soil_moisture is not None and soil_moisture > 45.0:
            base_flood = min(98.0, base_flood + (soil_moisture - 45.0) * 0.8)

        # 2. Earthquake Exposure (Distance from epicenter + Magnitude attenuation; Zero Prediction Claim)
        base_eq = 8.0
        if eq_event and eq_event["distance_km"] is not None:
            dist = eq_event["distance_km"]
            mag = eq_event.get("magnitude", 4.0)
            if dist < 30.0:
                base_eq = min(95.0, 50.0 + mag * 7.0)
            elif dist < 75.0:
                base_eq = min(75.0, 30.0 + mag * 5.0)
            elif dist < 150.0:
                base_eq = min(50.0, 15.0 + mag * 3.0)

        # 3. Volcanic Exposure (Barren Island Plume distance; Mainland India = 0)
        base_volc = 2.0
        if volc_event and volc_event["distance_km"] is not None:
            dist = volc_event["distance_km"]
            if dist < 80.0:
                base_volc = 68.0
            elif dist < 200.0:
                base_volc = 34.0
            elif dist < 500.0:
                base_volc = 12.0

        # 4. Rainfall Risk
        base_rain = 25.0
        if rain_event and rain_event["distance_km"] is not None:
            dist = rain_event["distance_km"]
            if dist < 40.0:
                base_rain = 78.0
            elif dist < 100.0:
                base_rain = 52.0

        # 5. Drought Risk
        base_drought = 12.0
        if soil_moisture is not None and soil_moisture < 18.0:
            base_drought = min(90.0, 45.0 + (18.0 - soil_moisture) * 2.5)
        elif drought_event and drought_event["distance_km"] is not None and drought_event["distance_km"] < 75.0:
            base_drought = 45.0

        # Overall risk
        max_score = max(base_flood, base_eq, base_volc, base_rain, base_drought)
        if max_score >= 75.0:
            overall_cat = "SEVERE" if max_score >= 85.0 else "HIGH"
        elif max_score >= 45.0:
            overall_cat = "MODERATE"
        else:
            overall_cat = "LOW"

        # Field Recovery Score (0 - 100): Inverse of damage potential
        rec_score = round(max(15.0, min(95.0, 100.0 - (max_score * 0.7) - (base_flood * 0.2))), 1)

        return {
            "flood_risk_score": round(base_flood, 1),
            "earthquake_exposure_score": round(base_eq, 1),
            "volcanic_exposure_score": round(base_volc, 1),
            "extreme_rainfall_score": round(base_rain, 1),
            "drought_risk_score": round(base_drought, 1),
            "overall_risk_category": overall_cat,
            "recovery_score": rec_score,
            "nearby_disasters": [d for d in disasters if d["distance_km"] is not None and d["distance_km"] < 120.0],
            "assessment_provenance": {
                "source": "AgriGuard Multi-Hazard Regional Exposure Model",
                "data_type": "Model-Based Regional Risk Estimate",
                "is_live_disaster": False,
                "note": "Evaluates proximity to regional geological features and available meteorological feeds. This is a regional vulnerability model and not a verified live disaster alert."
            }
        }

    @classmethod
    def generate_disaster_impact_assessment(cls, field_id: int, field_name: str, field_lat: float, field_lon: float, disaster_type: str = "Flood") -> Dict[str, Any]:
        """
        Generate full end-to-end Damage Assessment, Recovery Score, and AI 4-Phase Recovery Plan.
        """
        risk_data = cls.evaluate_field_risk(field_lat, field_lon)

        d_lower = disaster_type.lower()
        if "flood" in d_lower:
            affected_area = round(min(92.0, max(15.0, risk_data["flood_risk_score"] * 0.85)), 1)
            crop_dmg_pct = round(min(95.0, affected_area * 0.9), 1)
            crop_level = "HIGH" if crop_dmg_pct > 50 else ("MODERATE" if crop_dmg_pct > 25 else "LOW")
            soil_lvl = "MODERATE" if affected_area > 40 else "MILD"
            waterlogging = "DETECTED" if affected_area > 30 else "NONE"
            veg_loss = round(crop_dmg_pct * 0.82, 1)
            rec_days = 21 if affected_area > 50 else 14
            rec_score = round(max(20.0, 100.0 - (affected_area * 0.75)), 1)
            infra_dmg = [
                {"component": "Irrigation Canals", "status": "Excess Water Siltation", "severity": "MODERATE"},
                {"component": "Farm Bunds", "status": "Minor Runoff Erosion", "severity": "LOW"},
                {"component": "Pumping Equipment", "status": "Submerged Casing Risk", "severity": "MODERATE"}
            ]
        elif "drought" in d_lower:
            affected_area = round(min(88.0, max(20.0, risk_data["drought_risk_score"] * 0.85)), 1)
            crop_dmg_pct = round(min(90.0, affected_area * 0.88), 1)
            crop_level = "HIGH" if crop_dmg_pct > 50 else ("MODERATE" if crop_dmg_pct > 25 else "LOW")
            soil_lvl = "MODERATE TO SEVERE (Topsoil Desiccation Cracking)"
            waterlogging = "NONE"
            veg_loss = round(crop_dmg_pct * 0.75, 1)
            rec_days = 25 if affected_area > 50 else 16
            rec_score = round(max(25.0, 100.0 - (affected_area * 0.7)), 1)
            infra_dmg = [
                {"component": "Tubewell Yield", "status": "Aquifer Drawdown & Silt Pumping", "severity": "HIGH"},
                {"component": "Drip Irrigation Emitters", "status": "Salt & Carbonate Clogging", "severity": "MODERATE"},
                {"component": "Soil Capillary Structure", "status": "Hard Pan Compaction", "severity": "MODERATE"}
            ]
        elif "earthquake" in d_lower:
            affected_area = round(min(60.0, risk_data["earthquake_exposure_score"] * 0.5), 1)
            crop_dmg_pct = round(affected_area * 0.6, 1)
            crop_level = "MODERATE" if crop_dmg_pct > 20 else "LOW"
            soil_lvl = "MILD TO MODERATE (Compaction & Cracking)"
            waterlogging = "NONE"
            veg_loss = round(crop_dmg_pct * 0.5, 1)
            rec_days = 16
            rec_score = round(max(35.0, 100.0 - (risk_data["earthquake_exposure_score"] * 0.6)), 1)
            infra_dmg = [
                {"component": "Borewell Casing", "status": "Risk of Sheared Tubewell", "severity": "HIGH"},
                {"component": "Irrigation Mains", "status": "Joint Leakage / Displacement", "severity": "HIGH"},
                {"component": "Storage Structure", "status": "Perimeter Wall Micro-cracking", "severity": "MODERATE"}
            ]
        elif "volcano" in d_lower:
            affected_area = round(min(55.0, risk_data["volcanic_exposure_score"] * 0.6), 1)
            crop_dmg_pct = round(affected_area * 0.75, 1)
            crop_level = "MODERATE" if crop_dmg_pct > 25 else "LOW"
            soil_lvl = "ACIDIC ASH ACCUMULATION"
            waterlogging = "NONE"
            veg_loss = round(crop_dmg_pct * 0.7, 1)
            rec_days = 14
            rec_score = round(max(40.0, 100.0 - (risk_data["volcanic_exposure_score"] * 0.5)), 1)
            infra_dmg = [
                {"component": "Shade Netting", "status": "Ash Weight Load", "severity": "MODERATE"},
                {"component": "Open Reservoirs", "status": "Suspended Ash Turbidity", "severity": "HIGH"},
                {"component": "Farm Machinery", "status": "Silicate Abrasive Dust Infiltration", "severity": "MODERATE"}
            ]
        else:
            affected_area = 25.0
            crop_dmg_pct = 20.0
            crop_level = "LOW"
            soil_lvl = "MILD"
            waterlogging = "NONE"
            veg_loss = 15.0
            rec_days = 10
            rec_score = 75.0
            infra_dmg = []

        # 4-Phase AI Recovery Plan
        recovery_plan = [
            {
                "phase": 1,
                "title": "Phase 1 â€“ Immediate Emergency Actions (Day 1 - 3)",
                "actions": [
                    "Evacuate farm livestock to high-ground shaded sheds.",
                    "Drain excess standing water using perimeter ditch excavation or apply surface mulch if desiccated.",
                    "Disconnect electrical pump starters and verify power insulation.",
                    "Take geotagged photographs of waterlines and damage for insurance claims."
                ]
            },
            {
                "phase": 2,
                "title": "Phase 2 â€“ Soil Recovery & Remediation (Day 4 - 10)",
                "actions": [
                    "Perform fresh soil testing to assess pH changes, electrical conductivity (EC), and nitrogen leaching.",
                    "Apply gypsum or agricultural lime if waterlogging/drought has induced compaction or salinity/acidity shifts.",
                    "Incorporate well-decomposed farmyard manure (FYM) or biochar to restore beneficial microbial biome.",
                    "Aerate topsoil once moisture normalizes to prevent anaerobic root rot."
                ]
            },
            {
                "phase": 3,
                "title": "Phase 3 â€“ Crop Decision & Re-Sowing (Day 11 - 18)",
                "actions": [
                    "Select stress-tolerant or short-duration contingency crop varieties (e.g. Swarna Sub1 rice for flood, millets/pulses for drought).",
                    "Screen certified seed batches with AgriGuard Seed AI to verify high germination vigor (>85%).",
                    "Apply basal phosphorus and mycorrhizal inoculants to accelerate root regrowth."
                ]
            },
            {
                "phase": 4,
                "title": "Phase 4 â€“ Satellite Monitoring & Health Auditing (Day 19 - 30)",
                "actions": [
                    "Schedule follow-up Sentinel-2 multispectral pass to track NDVI vegetative green-up curve.",
                    "Check borewell recharge clarity before resuming full-scale pressurized irrigation.",
                    "Complete final digital evidence filing with the local Agriculture Officer / PMFBY portal."
                ]
            }
        ]

        # Multi-factor recovery score breakdown
        recovery_score_breakdown = {
            "overall_score": rec_score,
            "status_label": "GOOD" if rec_score >= 75 else ("MODERATE" if rec_score >= 55 else ("POOR" if rec_score >= 35 else "CRITICAL")),
            "crop_health_pct": round(max(10.0, 100.0 - crop_dmg_pct), 1),
            "soil_health_pct": round(max(20.0, 92.0 - (affected_area * 0.4)), 1),
            "waterlogging_stress_pct": round(affected_area if waterlogging != "NONE" else 5.0, 1),
            "vegetation_integrity_pct": round(max(15.0, 100.0 - veg_loss), 1)
        }

        return {
            "field_id": field_id,
            "field_name": field_name,
            "disaster_type": disaster_type,
            "assessment_timestamp": datetime.utcnow().isoformat(),
            "assessment_mode": "PRECAUTIONARY_CONTINGENCY_GUIDELINES",
            "is_confirmed_disaster": False,
            "affected_area_percentage": affected_area,
            "crop_damage_level": crop_level,
            "crop_damage_percentage": crop_dmg_pct,
            "soil_damage_level": soil_lvl,
            "waterlogging_status": waterlogging,
            "vegetation_loss_percentage": veg_loss,
            "recovery_score_breakdown": recovery_score_breakdown,
            "estimated_recovery_days": rec_days,
            "infrastructure_damage": infra_dmg,
            "recovery_plan": recovery_plan,
            "disclaimer": "PRECAUTIONARY CONTINGENCY GUIDANCE: No verified live disaster is currently confirmed at these field coordinates. Damage estimates and recovery steps represent a contingency scenario for preparedness planning. On-site verification is required before filing official claims."
        }

    @classmethod
    def fetch_open_meteo_live_telemetry(cls, lat: float, lon: float) -> Dict[str, Optional[float]]:
        """
        Query live Open-Meteo Land Surface & Weather forecast for genuine precipitation and soil moisture.
        """
        result = {"precipitation_24h_mm": None, "soil_moisture_pct": None}
        try:
            url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=precipitation,soil_moisture_0_to_1cm,soil_moisture_1_to_3cm&timezone=auto"
            req = urllib.request.Request(url, headers={"User-Agent": "AgriGuard/2.0 (Agricultural Disaster Warning)"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if "hourly" in data:
                    precip = data["hourly"].get("precipitation", [])[:24]
                    v_precip = [p for p in precip if p is not None]
                    if v_precip:
                        result["precipitation_24h_mm"] = round(sum(v_precip), 1)

                    m1 = data["hourly"].get("soil_moisture_0_to_1cm", [])[:24]
                    m2 = data["hourly"].get("soil_moisture_1_to_3cm", [])[:24]
                    v_sm = [m for m in (m1 + m2) if m is not None]
                    if v_sm:
                        result["soil_moisture_pct"] = round((sum(v_sm) / len(v_sm)) * 100.0, 1)
        except Exception:
            pass
        return result

    @classmethod
    def scan_single_satellite_all_hazards(
        cls,
        field_id: Optional[int],
        field_name: str,
        lat: float,
        lon: float,
        area_ha: float = 2.0
    ) -> Dict[str, Any]:
        """
        Unified Multi-Hazard Synthesis Engine across all 6 natural hazards:
        Flood, Drought, Earthquake, Volcano, Extreme Heavy Rain, Landslide.
        Synthesizes live meteorological telemetry (Open-Meteo), regional geological catalogs,
        and indicates Data Unavailable for unmeasured Sentinel-1 InSAR, Sentinel-2 SWIR, and DEM slope metrics.
        """
        all_events = cls.get_all_disasters(lat, lon)
        flood_event = next((d for d in all_events if d["disaster_type"] == "Flood"), None)
        eq_event = next((d for d in all_events if d["disaster_type"] == "Earthquake"), None)
        volc_event = next((d for d in all_events if d["disaster_type"] == "Volcano"), None)
        rain_event = next((d for d in all_events if d["disaster_type"] == "Extreme Rainfall"), None)
        landslide_event = next((d for d in all_events if d["disaster_type"] == "Landslide"), None)
        drought_event = next((d for d in all_events if "drought" in d["disaster_type"].lower()), None)

        # 0. Live Telemetry & Advanced InSAR / Drought Processing
        from app.services.insar_service import InSARService
        from app.services.drought_service import DroughtService

        live_telemetry = cls.fetch_open_meteo_live_telemetry(lat, lon)
        live_rain = live_telemetry.get("precipitation_24h_mm")
        live_sm = live_telemetry.get("soil_moisture_pct")

        # Multi-temporal InSAR ground deformation & Drought observation products
        insar_assessment = InSARService.process_sentinel1_temporal_pair(lat, lon)
        drought_assessment = DroughtService.generate_drought_observation_products(lat, lon, soil_moisture_pct=live_sm)

        # 1. FLOOD
        flood_dist = flood_event.get("distance_km", 999.0) if flood_event else 999.0
        if live_sm is not None and live_sm > 50.0:
            flood_status = "MODERATE"
            flood_score = round(min(60.0, 20.0 + (live_sm - 50.0) * 1.5), 1)
        elif flood_dist < 30.0:
            flood_status = "MODERATE"
            flood_score = 30.0
        else:
            flood_status = "LOW"
            flood_score = 15.0

        sm_str = f"{live_sm}% Volumetric (Open-Meteo LSM)" if live_sm is not None else "Data Unavailable"

        # 2. EARTHQUAKE (Official Observations Only; Zero Prediction Claim)
        eq_dist = eq_event.get("distance_km", 999.0) if eq_event else 999.0
        if eq_dist < 40.0:
            eq_status = "MODERATE"
            eq_score = 35.0
        else:
            eq_status = "LOW"
            eq_score = 10.0

        # 3. VOLCANO (Barren Island Arc; Mainland India = 0)
        volc_dist = volc_event.get("distance_km", 999.0) if volc_event else 999.0
        if volc_dist < 100.0:
            volc_status = "MODERATE"
            volc_score = 25.0
        else:
            volc_status = "LOW"
            volc_score = 5.0

        # 4. HEAVY RAIN / CYCLONES
        if live_rain is not None:
            rain_str = f"{live_rain} mm (Live Open-Meteo Forecast)"
            if live_rain >= 65.0:
                rain_status = "HIGH"
                rain_score = min(90.0, round(live_rain * 0.9, 1))
            elif live_rain >= 25.0:
                rain_status = "MODERATE"
                rain_score = 45.0
            else:
                rain_status = "LOW"
                rain_score = 12.0
        else:
            rain_str = "Data Unavailable"
            rain_status = "DATA_UNAVAILABLE"
            rain_score = 12.0

        # 5. LANDSLIDE (GSI NLSM Susceptibility + Rainfall Trigger)
        landslide_dist = landslide_event.get("distance_km", 999.0) if landslide_event else 999.0
        if live_rain is not None and live_rain >= 150.0 and landslide_dist < 50.0:
            landslide_status = "HIGH"
            landslide_score = 75.0
        elif live_rain is not None and live_rain >= 80.0 and landslide_dist < 40.0:
            landslide_status = "MODERATE"
            landslide_score = 45.0
        else:
            landslide_status = "LOW"
            landslide_score = 10.0

        # 6. DROUGHT (Soil Moisture Deficit + Rainfall Deficit)
        drought_dist = drought_event.get("distance_km", 999.0) if drought_event else 999.0
        if live_sm is not None:
            if live_sm < 12.0:
                drought_status = "SEVERE"
                drought_score = round(min(95.0, 75.0 + (12.0 - live_sm) * 2.5), 1)
            elif live_sm < 18.0:
                drought_status = "HIGH"
                drought_score = round(50.0 + (18.0 - live_sm) * 3.5, 1)
            elif live_sm < 25.0:
                drought_status = "MODERATE"
                drought_score = 35.0
            else:
                drought_status = "LOW"
                drought_score = 10.0
            sm_drought_str = f"{live_sm}% Volumetric (Open-Meteo LSM 0-7cm)"
        elif drought_dist < 60.0:
            drought_status = "MODERATE"
            drought_score = 40.0
            sm_drought_str = "Data Unavailable (LSM telemetry pending)"
        else:
            drought_status = "LOW"
            drought_score = 12.0
            sm_drought_str = "Data Unavailable (LSM telemetry pending)"

        all_scores = [flood_score, eq_score, volc_score, landslide_score, drought_score]
        max_threat = max(all_scores)
        if max_threat >= 65.0:
            overall_threat = "HIGH"
        elif max_threat >= 35.0:
            overall_threat = "MODERATE"
        else:
            overall_threat = "LOW"

        active_count = sum(1 for s in [flood_status, eq_status, volc_status, rain_status, landslide_status, drought_status] if s in ["HIGH", "SEVERE"])

        return {
            "field_id": field_id,
            "field_name": field_name,
            "latitude": lat,
            "longitude": lon,
            "area_hectares": area_ha,
            "satellite_provider": "ESA Sentinel Constellation & Regional Risk Model",
            "observation_id": f"MULTI-HAZARD-{lat:.3f}N-{lon:.3f}E",
            "scan_timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
            "overall_threat_level": overall_threat,
            "active_hazard_count": active_count,
            "insar_deformation": insar_assessment,
            "drought_observation_products": drought_assessment,
            "data_provenance": {
                "engine": "AgriGuard Multi-Hazard Regional Vulnerability Engine",
                "observation_mode": "Regional Baseline & Live Meteorological Synthesis",
                "disclaimer": "Model-based regional risk estimation. Unmeasured satellite bands, InSAR displacement, and DEM slope are explicitly marked as Data Unavailable to prevent misleading claims."
            },
            "hazards": {
                "earthquake": {
                    "id": "earthquake",
                    "name": "Earthquake & Seismic Displacement",
                    "icon": "\U0001F30E",
                    "status": eq_status,
                    "score_percentage": eq_score,
                    "satellite_badge": "Official Seismic Observation Baseline",
                    "satellite_metrics": {
                        "Seismic Monitoring Principle": "Official USGS/NCS Post-Event Catalogs (ZERO PREDICTION CLAIMS)",
                        "SAR Phase Coherence": "Data Unavailable (Requires bi-temporal InSAR pipeline)",
                        "Line-of-Sight Displacement": "Data Unavailable (Requires differential interferogram)",
                        "Nearest Epicenter Proximity": f"{eq_dist} km ({eq_event['location_name'] if eq_event else 'Regional Fault Baseline'})",
                        "Surface Rupture Index": "Data Unavailable (No field interferogram)",
                        "InSAR Ground Stability Mode": f"Sentinel-1 C-Band TOPSAR ({insar_assessment['classification'].replace('_', ' ')})",
                        "Multi-Temporal InSAR Velocity": f"{insar_assessment['annualized_velocity_mm_yr']:+.1f} mm/yr (12d Baseline)",
                        "Estimated InSAR Displacement": f"{insar_assessment['los_displacement_mm']:+.1f} mm (Look Angle ~39Â°)"
                    },
                    "farm_vulnerabilities": [
                        {"asset": "Borewell Casing", "risk": "Sheared casing joints or subterranean sand choking", "severity": "MODERATE" if eq_score > 30 else "LOW"},
                        {"asset": "Underground PVC Mains", "risk": "Joint disconnection & pressure blowouts", "severity": "MODERATE" if eq_score > 30 else "LOW"},
                        {"asset": "Storage Barns & Silos", "risk": "Diagonal shear cracks in masonry walls", "severity": "MODERATE" if eq_score > 30 else "LOW"},
                        {"asset": "Field Furrow Slopes", "risk": "Differential ground settlement disrupting gravitational flow", "severity": "LOW"}
                    ],
                    "impact_summary": f"Field is situated {eq_dist} km from {eq_event['location_name'] if eq_event else 'regional catalog fault'}. Direct InSAR displacement measurements are currently unavailable for this pass. Earthquakes cannot be predicted; post-event infrastructure integrity guidelines are provided below.",
                    "action_points": [
                        "Immediately shut down high-power submersible borewell pumps to avoid motor burnout in case of sand siltation or casing deflection.",
                        "Inspect farm buildings, labor sheds, and grain silos for diagonal 45Â° shear cracks before allowing workers inside.",
                        "Conduct perimeter survey along field bunds to identify deep soil fissures that could cause irrigation water leakage or canal breaches.",
                        "Perform pressure isolation testing on underground PVC irrigation manifolds before resuming full drip or sprinkler cycles.",
                        "Photograph any structural fractures with geotagged timestamps and submit a claim under State Disaster Relief (SDRF) / AgriGuard Gov Support."
                    ]
                },
                "flood": {
                    "id": "flood",
                    "name": "Flood & Waterlogging Inundation",
                    "icon": "\U0001F30A",
                    "status": flood_status,
                    "score_percentage": flood_score,
                    "satellite_badge": "Regional Hydrological & Sentinel-1 SAR Baseline",
                    "satellite_metrics": {
                        "Normalized Difference Water Index (NDWI)": "Data Unavailable (Direct optical raster sampling not executed)",
                        "Estimated Inundated Area": "Data Unavailable (Requires verified SAR flood raster)",
                        "Soil Moisture Saturation": sm_str,
                        "Copernicus GloFAS Drainage Status": "Regional Drainage Baseline"
                    },
                    "farm_vulnerabilities": [
                        {"asset": "Crop Root System", "risk": "Hypoxic root asphyxiation and collar rot in standing crop", "severity": "MODERATE" if flood_score > 30 else "LOW"},
                        {"asset": "Electrical Starter Panels", "risk": "Water submergence short circuits and motor burnout", "severity": "MODERATE"},
                        {"asset": "Soil Nutrients", "risk": "Severe downward leaching of nitrates and potassium", "severity": "MODERATE" if flood_score > 30 else "LOW"},
                        {"asset": "Borewell Head", "risk": "Surface runoff floodwater back-siphoning into aquifer", "severity": "LOW"}
                    ],
                    "impact_summary": "Flood inundation could not be confirmed because a verified SAR/multispectral flood raster was unavailable for this scan. This is not evidence that the field is flood-free. General drainage and post-rainfall readiness guidance is provided below.",
                    "action_points": [
                        "Breach peripheral field bund outlets at the lowest contour point to allow gravity runoff into external drainage canals.",
                        "Isolate main power switches to all irrigation motors and ensure electric starter panels are completely dry before energizing.",
                        "Spray Copper Oxychloride (2.5 g/L) or Carbendazim (1 g/L) immediately after drainage to prevent bacterial wilt and fungal blight.",
                        "Apply foliar nutrition spray (1% Urea + 1% Potassium Nitrate KNO3) within 48 hours to revive vegetative metabolism.",
                        "Submit instant crop loss notice within 72 hours via the PMFBY portal or through AgriGuard Government Support."
                    ]
                },
                "drought": {
                    "id": "drought",
                    "name": "Agricultural Drought & Moisture Stress",
                    "icon": "\u2600\ufe0f",
                    "status": drought_status,
                    "score_percentage": drought_score,
                    "satellite_badge": "Open-Meteo Land Surface Model & Regional Baseline",
                    "satellite_metrics": {
                        "Root-Zone Soil Moisture (0-7cm)": sm_drought_str,
                        "Vegetation Condition Index (VCI)": "Data Unavailable (Requires optical NDVI time series)",
                        "Normalized Difference Water Index (NDWI)": "Data Unavailable (Direct optical raster sampling not executed)",
                        "Soil Water Deficit Index (SWDI)": drought_assessment["swdi_status_str"],
                        "Cumulative 30-Day Rainfall Deficit": "Data Unavailable (Long-term climatology baseline required)",
                        "Evapotranspiration Stress Deficit": "Data Unavailable (Requires thermal MODIS/Landsat)",
                        "Synthesized Drought Observation Products": "Available in root drought_observation_products"
                    },
                    "farm_vulnerabilities": [
                        {"asset": "Root System Health", "risk": "Desiccation of fine feeder roots in top 15cm soil profile", "severity": "HIGH" if drought_score > 50 else "MODERATE"},
                        {"asset": "Soil Salinity Profile", "risk": "Upward capillary rise concentrating salts at the root zone", "severity": "MODERATE" if drought_score > 35 else "LOW"},
                        {"asset": "Crop Canopy", "risk": "Stomatal closure, leaf scorch, and irreversible flower/pod drop", "severity": "HIGH" if drought_score > 50 else "MODERATE"},
                        {"asset": "Tubewell Aquifer", "risk": "Localized water table depression and sand cavitation", "severity": "MODERATE"}
                    ],
                    "impact_summary": f"Field exhibits {drought_status.lower()} agricultural drought risk with root-zone soil moisture at {sm_drought_str}. Satellite optical VCI and thermal ET time series are marked Data Unavailable pending cloud-free passes. Immediate moisture conservation guidelines are provided below.",
                    "action_points": [
                        "Apply 5-7 cm layer of organic crop residue mulch (paddy straw, sugarcane trash, or dry leaves) to cut soil evaporation by 40-50%.",
                        "Switch to nocturnal or late-evening drip irrigation cycles to minimize daytime evaporative loss.",
                        "Foliar spray 1% Potassium Nitrate (KNO3) or 0.5% Zinc Sulfate to strengthen crop cell turgor and mitigate drought shock.",
                        "Incorporate biochar or well-rotted farmyard manure (FYM) in furrows to enhance soil water-holding capacity.",
                        "Consult AgriGuard Seed & Crop Recommendation module for drought-hardy contingency crops (e.g. pearl millet, sorghum, blackgram) if current crop viability drops below 40%."
                    ]
                },
                "volcano": {
                    "id": "volcano",
                    "name": "Volcanic Activity & Ash Fall",
                    "icon": "\U0001F30B",
                    "status": volc_status,
                    "score_percentage": volc_score,
                    "satellite_badge": "Regional Volcanic Catalog Baseline",
                    "satellite_metrics": {
                        "Volcanic Center": "Barren Island Arc, Andaman Sea (India's Sole Active Volcano; Mainland India Risk = 0)",
                        "SWIR Band 12 Thermal Radiance": "Data Unavailable (Requires calibrated SWIR L2A tile)",
                        "Aerosol Optical Depth (AOD 550nm)": "Data Unavailable (Requires Sentinel-5P overpass)",
                        "Ash Fall Thickness Estimate": "Data Unavailable",
                        "Eruption Center Distance": f"{volc_dist} km ({volc_event['location_name'] if volc_event else 'Barren Island Arc'})"
                    },
                    "farm_vulnerabilities": [
                        {"asset": "Foliar Photosynthesis", "risk": "Stomatal blockage and reduced light absorption from ash coating", "severity": "LOW"},
                        {"asset": "Topsoil pH", "risk": "Acidification from sulfur dioxide (SO2) dissolution in rain", "severity": "LOW"},
                        {"asset": "Livestock Water Ponds", "risk": "Toxic fluorosis and silicate suspended particulates", "severity": "LOW"},
                        {"asset": "Solar Irrigation Panels", "risk": "Photovoltaic panel soiling reducing daily pumping power", "severity": "LOW"}
                    ],
                    "impact_summary": f"Distance is {volc_dist} km from Barren Island volcanic reference ({volc_event['location_name'] if volc_event else 'arc'}). Mainland India has zero active volcanoes. Satellite thermal and aerosol measurements are unavailable. Precautionary ash-fall guidance is listed below.",
                    "action_points": [
                        "Gently rinse broadleaf crops with overhead micro-sprinklers in early morning to wash away abrasive volcanic ash dust.",
                        "Cover open farm ponds, water harvesting pits, and livestock troughs with tarpaulins to prevent fluoride toxicity.",
                        "Measure soil pH; if volcanic acid rain drops pH below 5.5, broadcast 250 - 300 kg/ha of agricultural limestone (CaCO3).",
                        "Store all harvested grains, fodder, and seed stocks in tightly sealed, airtight godowns to avoid sulfur contamination.",
                        "Wipe dust off solar pump panels with a microfiber sponge to restore full daily irrigation wattage."
                    ]
                },
                "heavy_rain": {
                    "id": "heavy_rain",
                    "name": "Extreme Heavy Rainfall",
                    "icon": "\U0001F327\ufe0f",
                    "status": rain_status,
                    "score_percentage": rain_score,
                    "satellite_badge": "Open-Meteo NWP Forecast",
                    "satellite_metrics": {
                        "Cloud Top Brightness Temp": "Data Unavailable (Requires geostationary IR sensor)",
                        "Expected 24h Precipitation": rain_str,
                        "Runoff Coefficient": "Data Unavailable (Requires local hydrological catchment model)",
                        "Topsoil Infiltration Deficit": "Data Unavailable"
                    },
                    "farm_vulnerabilities": [
                        {"asset": "Tall Standing Crops", "risk": "Stem lodging and snapping in maize, sugarcane, and bananas", "severity": "HIGH" if rain_score > 50 else "MODERATE"},
                        {"asset": "Topsoil Fertility", "risk": "Sheet erosion and washing away of organic matter and fertilizer", "severity": "MODERATE"},
                        {"asset": "Field Terraces & Bunds", "risk": "Hydrostatic pressure breach of earthen embankments", "severity": "LOW"},
                        {"asset": "Young Seedlings", "risk": "Soil crusting and physical drowning in nurseries", "severity": "MODERATE" if rain_score > 50 else "LOW"}
                    ],
                    "impact_summary": f"Weather forecast model indicates {rain_str} expected over the next 24 hours. General runoff diversion and soil protection advice is listed below.",
                    "action_points": [
                        "Suspend all top-dress chemical fertilizer and pesticide applications immediately to prevent complete wash-off loss.",
                        "Stake tall crops (bananas, sugarcane, papaya, maize) with bamboo poles and earth up base soil for wind anchorage.",
                        "Excavate peripheral runoff diversion trenches around nurseries and seedbeds to guide storm torrents safely.",
                        "Check field bund spillways and reinforce weak embankment sections with sandbags or earthen tamped mounds.",
                        "Harvest all mature fruits, vegetables, and ripening grain heads immediately before squall winds arrive."
                    ]
                },
                "landslide": {
                    "id": "landslide",
                    "name": "Landslide & Slope Instability",
                    "icon": "\u26f0\ufe0f",
                    "status": landslide_status,
                    "score_percentage": landslide_score,
                    "satellite_badge": "GSI NLSM Susceptibility & Rainfall Trigger Baseline",
                    "satellite_metrics": {
                        "SAR Phase Coherence / Displacement": "Data Unavailable (Requires bi-temporal InSAR pair; prone to tropical vegetative decorrelation)",
                        "GSI NLSM Susceptibility Class": "Moderate to Low (Regional GSI National Landslide Susceptibility Atlas)",
                        "24h Precipitation Trigger Check": f"{live_rain} mm vs 150mm Critical Debris-Flow Threshold" if live_rain is not None else "Data Unavailable",
                        "Topographic Slope Gradient": "Data Unavailable (Requires 30m Copernicus DEM raster)",
                        "DEM Topographic Slope Gradient": "Data Unavailable (Requires 30m Copernicus DEM raster)",
                        "InSAR Surface Creep Velocity": f"{insar_assessment['annualized_velocity_mm_yr']:+.1f} mm/yr ({insar_assessment['classification'].replace('_', ' ')})"
                    },
                    "farm_vulnerabilities": [
                        {"asset": "Terrace Embankments", "risk": "Tension cracks, slumping, and mudflow breach", "severity": "LOW"},
                        {"asset": "Farm Access Tracks", "risk": "Silt inundation and tractor rollover hazards", "severity": "LOW"},
                        {"asset": "Perennial Orchard Trees", "risk": "Root shear displacement on steep terraced faces", "severity": "LOW"},
                        {"asset": "Masonry Retaining Walls", "risk": "Hydrostatic bulge cracking behind un-drained walls", "severity": "LOW"}
                    ],
                    "impact_summary": "Direct DEM slope gradient and InSAR deformation measurements are unavailable. Observed InSAR displacement is distinguished from inferred GSI geomorphic susceptibility. General slope stability and terracing guidelines apply for hilly terrain.",
                    "action_points": [
                        "Evacuate farm laborers and heavy machinery from steep cut-slopes and ravine beds during sustained rainfall.",
                        "Inspect upper terrace bund rims for tension cracks; immediately seal visible fissures with tamped clay to prevent water ingress.",
                        "Clear all vegetative debris and boulders from contour catch-water drains to maintain unhindered gravity runoff.",
                        "Establish dense root binding by planting Vetiver grass (Khus) or bamboo clumps along vulnerable terrace rims.",
                        "Do not operate heavy tractors or till soil near steep terrace crests until ground saturation drains below 40%."
                    ]
                }
            }
        }

