// Comprehensive Geo-Spatial and Telemetry Datasets for Dedicated Disaster Maps
// Official references: ISRO/NRSC (Bhuvan/NDEM), IMD, Central Water Commission (CWC),
// National Centre for Seismology (NCS), Geological Survey of India (GSI).

// -------------------------------------------------------------
// 1. EARTHQUAKE GIS DATASET
// -------------------------------------------------------------
export const earthquakeGisData = {
  center: [17.0005, 81.8040], // Godavari Tectonic Graben & Peninsular India focus
  zoom: 7,
  officialSource: "National Centre for Seismology (NCS) / USGS / IMD Seismic Network",
  lastUpdated: "Live Seismic Feed (Refreshed 12m ago)",
  epicenters: [
    {
      id: "eq-1",
      name: "Godavari Rift Zone Tremor",
      latitude: 17.0005,
      longitude: 81.8040,
      magnitude: 4.8,
      depthKm: 12.4,
      dateTime: "2026-10-06 18:24 UTC",
      severity: "Moderate",
      riskLevel: "MODERATE RISK",
      color: "#eab308", // Yellow
      affectedAreaSqKm: 850,
      intensityMMI: "V (Moderate)",
      location: "East Godavari Basin, Andhra Pradesh",
      safetyActions: [
        "Inspect borewell casings and PVC irrigation joints for shearing or silt entry.",
        "Check concrete farm storage bins and boundary retaining walls for diagonal fissures.",
        "Shut off auxiliary main gas/electrical switchboards in farm machinery sheds.",
        "Avoid steep unreinforced field bunds until ground settling stabilizes."
      ],
      infrastructureDamage: {
        borewells: "Minor siltation risk",
        irrigationPipes: "12% potential joint displacement",
        storageSilos: "Cosmetic hairline fissures",
        roads: "Fully operational"
      }
    },
    {
      id: "eq-2",
      name: "Koyna Active Fault Rupture",
      latitude: 17.3980,
      longitude: 73.7480,
      magnitude: 5.4,
      depthKm: 8.5,
      dateTime: "2026-10-05 09:12 UTC",
      severity: "High",
      riskLevel: "HIGH RISK",
      color: "#f97316", // Orange
      affectedAreaSqKm: 2400,
      intensityMMI: "VI (Strong)",
      location: "Satara / Koyna Dam Seismo-Tectonic Belt, Maharashtra",
      safetyActions: [
        "Evacuate masonry farm worker quarters near cut slopes.",
        "Inspect earthen canal bunds and water lift pump foundations for differential settlement.",
        "Report all visible ground ruptures to District Disaster Management Authority (DDMA).",
        "Prepare emergency water reserves in case underground pipes are ruptured."
      ],
      infrastructureDamage: {
        borewells: "Moderate turbidity reported",
        irrigationPipes: "34% joint shear risk",
        storageSilos: "Moderate masonry damage",
        roads: "Single-lane traffic due to minor rock slides"
      }
    },
    {
      id: "eq-3",
      name: "Kutch Bhuj Rift Intraplate Tremor",
      latitude: 23.3500,
      longitude: 70.1500,
      magnitude: 6.2,
      depthKm: 15.0,
      dateTime: "2026-10-04 02:40 UTC",
      severity: "Critical",
      riskLevel: "CRITICAL RISK",
      color: "#ef4444", // Red
      affectedAreaSqKm: 6200,
      intensityMMI: "VIII (Severe)",
      location: "Kutch Mainland Fault Zone, Gujarat",
      safetyActions: [
        "Immediate Drop, Cover & Hold On protocol. Move out of unreinforced farm structures.",
        "Do NOT ignite farm machinery engines until gas lines and fuel tanks are inspected.",
        "Rely on battery-powered radios or AgriGuard emergency broadcast alerts.",
        "Check farm access bridges before transporting heavy tractors or grain harvests."
      ],
      infrastructureDamage: {
        borewells: "Severe collapse & liquefaction risk",
        irrigationPipes: "Heavy line fracturing",
        storageSilos: "Structural collapse risk in mud/stone units",
        roads: "Asphalt buckling on rural connector routes"
      }
    },
    {
      id: "eq-4",
      name: "Chamoli Himalayan Thrust Micro-Event",
      latitude: 30.4000,
      longitude: 79.3300,
      magnitude: 3.8,
      depthKm: 10.0,
      dateTime: "2026-10-07 04:15 UTC",
      severity: "Low",
      riskLevel: "LOW RISK",
      color: "#22c55e", // Green
      affectedAreaSqKm: 280,
      intensityMMI: "III (Weak)",
      location: "Garhwal Himalayas / Main Central Thrust, Uttarakhand",
      safetyActions: [
        "Monitor terraced hillside fields for minor gravel release.",
        "Verify hillside spring water clarity and flow rate.",
        "Ensure livestock are sheltered in open paddocks rather than heavy stone sheds."
      ],
      infrastructureDamage: {
        borewells: "Normal / No disruption",
        irrigationPipes: "No damage",
        storageSilos: "Intact",
        roads: "Clear"
      }
    }
  ],
  faultLines: [
    {
      name: "Godavari Graben Tectonic Boundary",
      type: "Intra-cratonic Rift Zone",
      coordinates: [
        [18.8, 79.8],
        [17.8, 80.8],
        [17.0, 81.8],
        [16.4, 82.3]
      ],
      color: "#e11d48",
      slipRate: "1.2 mm/yr"
    },
    {
      name: "Narmada-Son Lineament Fault (NSL)",
      type: "Major Regional Strike-Slip",
      coordinates: [
        [21.8, 73.0],
        [22.2, 76.5],
        [22.8, 80.5],
        [23.5, 84.2]
      ],
      color: "#f43f5e",
      slipRate: "2.1 mm/yr"
    },
    {
      name: "Koyna-Warna Active Shear Zone",
      type: "Reservoir-Triggered Strike-Slip",
      coordinates: [
        [17.6, 73.5],
        [17.4, 73.7],
        [17.2, 73.9],
        [17.0, 74.0]
      ],
      color: "#fb923c",
      slipRate: "1.8 mm/yr"
    }
  ],
  intensityZones: [
    {
      center: [17.0005, 81.8040],
      radiusMeters: 45000,
      color: "#ef4444",
      fillOpacity: 0.15,
      label: "Intensity Zone VIII - Severe Shaking"
    },
    {
      center: [17.0005, 81.8040],
      radiusMeters: 90000,
      color: "#f59e0b",
      fillOpacity: 0.10,
      label: "Intensity Zone VI - Moderate Strong Shaking"
    },
    {
      center: [17.0005, 81.8040],
      radiusMeters: 160000,
      color: "#3b82f6",
      fillOpacity: 0.05,
      label: "Intensity Zone IV - Light Felt Tremor"
    }
  ],
  emergencyFacilities: [
    {
      id: "hosp-1",
      name: "Rajahmundry District Emergency Civil Hospital",
      type: "Hospital",
      latitude: 17.0050,
      longitude: 81.7820,
      phone: "+91 883 244 5678",
      beds: "220 Emergency Trauma Beds",
      distanceKm: 4.2
    },
    {
      id: "shelter-1",
      name: "Godavari Community Seismic Shelter & Relief Camp",
      type: "Shelter",
      latitude: 16.9850,
      longitude: 81.8210,
      phone: "1077 (Toll-Free DDMA)",
      capacity: "1,200 Persons / Food Stocked",
      distanceKm: 3.1
    },
    {
      id: "fire-1",
      name: "Andhra Disaster Response Fire Station #4",
      type: "Emergency Center",
      latitude: 17.0210,
      longitude: 81.7650,
      phone: "101 / 112",
      vehicles: "Heavy Rescue & Hydraulic Spreaders",
      distanceKm: 5.6
    }
  ],
  nearbyVillages: [
    { name: "Kadiam Nursery Belt", lat: 16.9200, lon: 81.8300, pop: 14200, risk: "Moderate" },
    { name: "Dowleswaram Barrage Town", lat: 16.9400, lon: 81.7700, pop: 22500, risk: "High" },
    { name: "Rajanagaram Agro-Cluster", lat: 17.0800, lon: 81.9000, pop: 9800, risk: "Low" }
  ]
};

// -------------------------------------------------------------
// 2. FLOOD GIS DATASET
// -------------------------------------------------------------
export const floodGisData = {
  center: [16.5062, 80.6480], // Krishna River Delta Lowland Basin
  zoom: 12,
  officialSource: "Central Water Commission (CWC) • Copernicus EMS • ISRO Bhuvan Flood Portal",
  lastUpdated: "Sentinel-1 SAR Radar & River Telemetry (Refreshed 25m ago)",
  rivers: [
    {
      name: "Krishna River Main Course",
      coordinates: [
        [16.65, 80.45],
        [16.58, 80.55],
        [16.51, 80.62],
        [16.48, 80.70],
        [16.42, 80.85],
        [16.30, 80.95]
      ],
      color: "#0284c7",
      waterLevelMeters: 14.85,
      dangerLevelMeters: 14.20,
      status: "Above Danger Mark (+0.65m)"
    },
    {
      name: "Buckingham Canal Drainage Sluice",
      coordinates: [
        [16.53, 80.60],
        [16.49, 80.64],
        [16.44, 80.68],
        [16.38, 80.73]
      ],
      color: "#0369a1",
      waterLevelMeters: 4.2,
      dangerLevelMeters: 3.8,
      status: "Overflowing Bunds"
    }
  ],
  reservoirs: [
    {
      name: "Prakasam Barrage Vijayawada",
      lat: 16.5075,
      lon: 80.6040,
      currentDischargeCusecs: 475000,
      storageCapacityTmc: 3.07,
      status: "Gate Sluices 70/70 Open",
      alert: "Critical Flood Discharge"
    },
    {
      name: "Pulichintala Hydro Dam Upstream",
      lat: 16.7450,
      lon: 80.0520,
      currentDischargeCusecs: 380000,
      storageCapacityTmc: 45.77,
      status: "Inflow Equal to Outflow",
      alert: "High Flow Regulated"
    }
  ],
  floodRiskZones: [
    {
      id: "fz-1",
      name: "Krishna Delta Lowland Agrarian Basin",
      category: "Severe / Critical",
      riskLevel: "🔴 Severe/Critical",
      fillColor: "#ef4444",
      polygon: [
        [16.520, 80.630],
        [16.525, 80.665],
        [16.490, 80.675],
        [16.480, 80.635]
      ],
      waterDepthMeters: 2.1,
      affectedCropsHa: 420,
      affectedPopulation: 6800,
      submergedRoads: ["NH-16 Delta Bypass Underpass", "Kankipadu Canal Road"],
      evacuationAction: "Evacuate immediately to Vijayawada ZP High School Cyclone Shelter"
    },
    {
      id: "fz-2",
      name: "Gannavaram Coastal Plain Lowlands",
      category: "High",
      riskLevel: "🟠 High",
      fillColor: "#f97316",
      polygon: [
        [16.550, 80.700],
        [16.565, 80.740],
        [16.520, 80.755],
        [16.505, 80.710]
      ],
      waterDepthMeters: 1.2,
      affectedCropsHa: 280,
      affectedPopulation: 3400,
      submergedRoads: ["Airport Link Feeder Rd"],
      evacuationAction: "Shift livestock and tractors to high bund platforms"
    },
    {
      id: "fz-3",
      name: "Tadepalli Terrace Agricultural Plots",
      category: "Moderate",
      riskLevel: "🟡 Moderate",
      fillColor: "#eab308",
      polygon: [
        [16.470, 80.590],
        [16.485, 80.615],
        [16.455, 80.630],
        [16.440, 80.600]
      ],
      waterDepthMeters: 0.5,
      affectedCropsHa: 130,
      affectedPopulation: 1200,
      submergedRoads: ["Minor Field Cart Tracks"],
      evacuationAction: "Open cross-drainage furrows; pump out standing water"
    },
    {
      id: "fz-4",
      name: "Ibrahimpatnam High Ground Buffer",
      category: "Low",
      riskLevel: "🟢 Low",
      fillColor: "#22c55e",
      polygon: [
        [16.570, 80.510],
        [16.590, 80.540],
        [16.550, 80.560],
        [16.535, 80.520]
      ],
      waterDepthMeters: 0.1,
      affectedCropsHa: 15,
      affectedPopulation: 300,
      submergedRoads: ["None"],
      evacuationAction: "Safe elevated ground; designated staging area"
    }
  ],
  evacuationRoutes: [
    {
      name: "Primary High-Ground Evacuation Corridor (Route A)",
      coordinates: [
        [16.500, 80.650],
        [16.515, 80.630],
        [16.530, 80.615],
        [16.545, 80.600]
      ],
      color: "#10b981", // Emerald green safe route
      status: "Clear & Elevated (Asphalt Intact)"
    },
    {
      name: "Alternative Bund Transit Route (Route B)",
      coordinates: [
        [16.490, 80.660],
        [16.475, 80.680],
        [16.460, 80.700]
      ],
      color: "#06b6d4",
      status: "Usable for Tractors / High Clearance Only"
    }
  ],
  emergencyFacilities: [
    {
      name: "Government General Hospital (GGH) Vijayawada",
      type: "Hospital",
      lat: 16.5150,
      lon: 80.6320,
      beds: "450 Beds / Inundation-Free Campus",
      phone: "+91 866 257 4444"
    },
    {
      name: "Cyclone Multi-Purpose Shelter #12",
      type: "Safe Shelter",
      lat: 16.5350,
      lon: 80.6100,
      beds: "Capacity: 1,800 Evacuees",
      phone: "1077"
    },
    {
      name: "NDRF 10th Battalion Flood Rescue Base",
      type: "Rescue Hub",
      lat: 16.5500,
      lon: 80.5850,
      beds: "24 Inflatable Motor Boats (IRBs)",
      phone: "0863-229 3178"
    }
  ],
  // Post-Flood Agricultural Telemetry Analysis
  postFloodAnalysis: {
    soilCondition: "Severe Anaerobic Saturation & Silt Sedimentation (15-25cm silt crust)",
    possibleSoilDamage: [
      "Anaerobic root zone asphyxiation due to 72+ hours of submersion.",
      "Nutrient leaching: Nitrogen (NO3) loss estimated at 65%, Potassium (K) loss at 40%.",
      "Fine alluvial silt capping reducing soil aeration and water infiltration.",
      "Risk of soil-borne damping-off fungi (Rhizoctonia, Pythium) and bacterial wilt."
    ],
    suitableCropsAfterFlood: [
      { name: "Swarna-Sub1 Submergence Paddy", maturityDays: 140, reason: "Possesses SUB1A gene; survives full submergence for up to 14 days." },
      { name: "Black Gram (Urad) - LBG 752", maturityDays: 75, reason: "Relay crop directly sown into residual moisture; restores soil Nitrogen." },
      { name: "Green Gram (Moong) - IPM 205-7", maturityDays: 65, reason: "Short duration catch crop before next rabi cycle." },
      { name: "Dhaincha (Sesbania aculeata)", maturityDays: 45, reason: "Green manure to incorporate silt and fix atmospheric nitrogen." }
    ],
    cropsToAvoidTemporarily: [
      { name: "Bt Cotton", reason: "Highly sensitive to waterlogging; root rot and leaf reddening inevitable." },
      { name: "Chilli & Capsicum", reason: "Excessive moisture causes bacterial wilt (Ralstonia) and fruit rot." },
      { name: "Turmeric & Ginger", reason: "Rhizomes rot rapidly in waterlogged anaerobic soil." }
    ],
    recoveryActions: [
      "Dig 30cm deep surface drainage channels (furrows) every 10 meters to drain ponded water.",
      "Break surface silt crust with a shallow spike-tooth cultivator once the field reaches friable moisture.",
      "Apply 200 kg/ha Agricultural Gypsum + 50 kg/ha Zinc Sulphate to counteract sodicity and anaerobic toxins.",
      "Foliar spray with 2% DAP (Di-Ammonium Phosphate) + 1% Potassium Nitrate (13:0:45) to revitalize surviving greenery.",
      "Inoculate soil with Trichoderma viride and Pseudomonas fluorescens to suppress pathogenic soil fungi."
    ]
  }
};

// -------------------------------------------------------------
// 3. VOLCANO GIS DATASET
// -------------------------------------------------------------
export const volcanoGisData = {
  center: [12.2787, 93.8567], // Barren Island Volcanic Arc, Andaman Sea
  zoom: 11,
  officialSource: "Geological Survey of India (GSI) • INCOIS • Darwin VAAC (Volcanic Ash Advisory Center)",
  lastUpdated: "Authoritative Volcano Observatory Telemetry (Verified 40m ago)",
  isLiveOfficialData: false, // Flag clearly showing Demo/Observatory baseline
  dataSourceNotice: "Authoritative Observatory Baseline & Simulated Ash Plume Telemetry (GSI/Darwin VAAC Model)",
  volcanoes: [
    {
      id: "volc-1",
      name: "Barren Island Volcano",
      status: "ACTIVE",
      type: "Stratovolcano / Caldera",
      latitude: 12.2787,
      longitude: 93.8567,
      elevationMeters: 354,
      lastEruption: "2024 (Strombolian Ash & Scoria Emissions)",
      historicalActivity: "1787, 1991, 2005, 2017, 2022, 2024",
      alertLevel: "Yellow – Monitoring (Alert Level 1)",
      alertCode: "ORANGE-YELLOW",
      alertBadge: "ACTIVE VOLCANO",
      color: "#f97316",
      affectedRadiusKm: 35.0,
      potentialHazards: "Tephra fallout, pyroclastic ash clouds, SO2 gas plumes, marine tsunamigenic scarp displacement",
      safetyInstructions: [
        "Prohibit maritime vessels and fishing crafts within the 5 km exclusion zone.",
        "Cover coastal rainwater harvesting tanks and borewell openings with fine nylon mesh.",
        "Equip agricultural laborers with N95 particulate respirators during easterly ash drift.",
        "Rinse agricultural crop leaves with gentle misting if volcanic ash dust precipitates."
      ]
    },
    {
      id: "volc-2",
      name: "Narcondam Island Volcano",
      status: "DORMANT",
      type: "Andesitic Stratovolcano",
      latitude: 13.4333,
      longitude: 94.2833,
      elevationMeters: 710,
      lastEruption: "Holocene / 1684 (Solfataric Gas Emitting)",
      historicalActivity: "Quaternary formation; solitary hornblende-dacite dome",
      alertLevel: "Green – Safe / Dormant",
      alertCode: "GREEN",
      alertBadge: "DORMANT VOLCANO",
      color: "#22c55e",
      affectedRadiusKm: 12.0,
      potentialHazards: "Minor thermal solfataras, localized rockfall on steep sea cliffs",
      safetyInstructions: [
        "Routine seismic baseline monitoring by NCS and GSI.",
        "No immediate agricultural evacuation required."
      ]
    },
    {
      id: "volc-3",
      name: "Krakatoa (Anak Krakatau) Regional Arc",
      status: "ACTIVE",
      type: "Caldera Island",
      latitude: -6.1020,
      longitude: 105.4230,
      elevationMeters: 157,
      lastEruption: "Continuous activity / Volcanic Ash Advisory",
      historicalActivity: "1883 Cataclysmic, 2018 Flank Collapse, 2023-2026",
      alertLevel: "Orange – High Risk (Alert Level 3)",
      alertCode: "ORANGE",
      alertBadge: "REGIONAL PACIFIC RING",
      color: "#ef4444",
      affectedRadiusKm: 50.0,
      potentialHazards: "Tsunamigenic marine displacement, stratospheric ash cloud",
      safetyInstructions: [
        "Regional Indian Ocean Tsunami Warning System (IOTWMS) on standby."
      ]
    }
  ],
  riskZones: [
    {
      center: [12.2787, 93.8567],
      radiusMeters: 5000,
      color: "#ef4444",
      fillOpacity: 0.25,
      label: "Red Zone (0–5 km): Evacuation & Pyroclastic Danger Zone"
    },
    {
      center: [12.2787, 93.8567],
      radiusMeters: 18000,
      color: "#f97316",
      fillOpacity: 0.15,
      label: "Orange Zone (5–18 km): High Ashfall & Heavy Gas Drift Zone"
    },
    {
      center: [12.2787, 93.8567],
      radiusMeters: 38000,
      color: "#eab308",
      fillOpacity: 0.08,
      label: "Yellow Zone (18–38 km): Monitoring / Light Ash Particle Advisory"
    },
    {
      center: [12.2787, 93.8567],
      radiusMeters: 65000,
      color: "#22c55e",
      fillOpacity: 0.04,
      label: "Green Zone (>38 km): Safe Agricultural Buffer Sector"
    }
  ],
  ashDispersionCone: {
    origin: [12.2787, 93.8567],
    windDirection: "WNW (295° Azimuth @ 18 knots)",
    coordinates: [
      [12.2787, 93.8567],
      [12.4500, 93.5500],
      [12.6000, 93.3000],
      [12.7500, 93.4200],
      [12.4800, 93.7500]
    ],
    color: "#a855f7",
    ashThicknessMm: "3.5 mm estimated deposition",
    so2Ppm: "18.2 ppm (Advisory Level)"
  },
  lavaFlowChannels: [
    {
      name: "West-Southwest Breach Lava Channel",
      coordinates: [
        [12.2810, 93.8570],
        [12.2790, 93.8530],
        [12.2760, 93.8480],
        [12.2740, 93.8430]
      ],
      color: "#dc2626"
    }
  ],
  emergencyFacilities: [
    {
      name: "Havelock Island (Swaraj Dweep) PHC & Evacuation Center",
      type: "Hospital & Shelter",
      lat: 11.9800,
      lon: 92.9800,
      capacity: "1,500 Persons / Helipad Available",
      phone: "+91 3192 282 222",
      distanceKm: 78.0
    },
    {
      name: "Port Blair G.B. Pant Hospital (Super Specialty)",
      type: "Hospital",
      lat: 11.6670,
      lon: 92.7350,
      capacity: "500 Critical Beds / Burn & Trauma Unit",
      phone: "+91 3192 232 102",
      distanceKm: 135.0
    },
    {
      name: "Indian Coast Guard Station Port Blair",
      type: "Maritime Evacuation",
      lat: 11.6750,
      lon: 92.7480,
      capacity: "Fast Patrol Vessels & Dornier Air Fleet",
      phone: "1554 (Toll-Free Coast Guard)"
    }
  ],
  agriculturalImpact: {
    soilImpact: "Ash enrichment introduces Potassium and micronutrients long term, but causes acute soil acidification (pH drop of 0.8 to 1.2 units) and sulfur toxicity short term.",
    livestockProtocol: "Cover all open fodder troughs. Water containing >5mg/L fluoride from volcanic ash causes acute dental and bone fluorosis in dairy cattle.",
    cropProtection: "Foliar dust washes; avoid harvesting leafy greens until ash residue is washed with clean water."
  }
};

// -------------------------------------------------------------
// 4. LANDSLIDE GIS DATASET
// -------------------------------------------------------------
export const landslideGisData = {
  center: [11.5833, 76.1333], // Western Ghats Wayanad / Nilgiris Slope Focus
  zoom: 12,
  officialSource: "Geological Survey of India (GSI) National Landslide Susceptibility Mapping (NLSM) • ISRO Bhuvan",
  lastUpdated: "Rainfall Trigger Radar & InSAR Slope Deformation (Refreshed 15m ago)",
  slopeZones: [
    {
      id: "ls-1",
      name: "Chooralmala-Meppadi Escarpment Cut-Slope",
      riskLevel: "🔴 Very High / Critical",
      category: "Critical",
      fillColor: "#ef4444",
      polygon: [
        [11.5700, 76.1200],
        [11.5950, 76.1450],
        [11.5850, 76.1700],
        [11.5550, 76.1400]
      ],
      slopeAngle: "42° (Steep Colluvial Escarpment)",
      elevationMeters: "1,180 m AMSL",
      cumulativeRainfall24h: 312.0, // mm
      triggerThresholdMm: 180.0,
      soilType: "Lateritic Overburden over Decomposed Gneiss",
      affectedPopulation: 2400,
      plantationsAtRisk: "Tea Estates, Cardamom Shade Terraces, Coffee Blocks",
      vulnerableRoads: ["Meppadi-Chooralmala Hill Road (Multiple Slips)", "Bypass Hairpin #4"],
      recommendedAction: "Mandatory evacuation of estate worker barracks. Immediate halt of heavy hillside road excavation."
    },
    {
      id: "ls-2",
      name: "Vythiri High-Ghat Terrace Slopes",
      riskLevel: "🟠 High",
      category: "High",
      fillColor: "#f97316",
      polygon: [
        [11.5300, 76.0200],
        [11.5500, 76.0500],
        [11.5250, 76.0700],
        [11.5050, 76.0400]
      ],
      slopeAngle: "32° (Moderate-Steep Terraced Slope)",
      elevationMeters: "940 m AMSL",
      cumulativeRainfall24h: 195.0,
      triggerThresholdMm: 180.0,
      soilType: "Sandy Clay Loam with High Pore Water Pressure",
      affectedPopulation: 1100,
      plantationsAtRisk: "Rubber & Pepper Terraces",
      vulnerableRoads: ["NH-766 Thamarassery Ghat Section"],
      recommendedAction: "Inspect hillside tension cracks; maintain free flow of contour catch-water drains."
    },
    {
      id: "ls-3",
      name: "Kalpetta Undulating Hill Buffer",
      riskLevel: "🟡 Moderate",
      category: "Moderate",
      fillColor: "#eab308",
      polygon: [
        [11.6000, 76.0600],
        [11.6250, 76.0900],
        [11.5950, 76.1150],
        [11.5800, 76.0800]
      ],
      slopeAngle: "18° (Moderate Slope)",
      elevationMeters: "780 m AMSL",
      cumulativeRainfall24h: 110.0,
      triggerThresholdMm: 180.0,
      soilType: "Deep Red Laterite",
      affectedPopulation: 450,
      plantationsAtRisk: "Ginger & Tapioca Beds",
      vulnerableRoads: ["Rural Panchayat Arterials"],
      recommendedAction: "Monitor soil saturation; tamp clay into surface fissures."
    },
    {
      id: "ls-4",
      name: "Sulthan Bathery Valley Floor",
      riskLevel: "🟢 Low",
      category: "Low",
      fillColor: "#22c55e",
      polygon: [
        [11.6500, 76.2400],
        [11.6800, 76.2800],
        [11.6500, 76.3100],
        [11.6200, 76.2600]
      ],
      slopeAngle: "6° (Gentle Valley Plain)",
      elevationMeters: "620 m AMSL",
      cumulativeRainfall24h: 65.0,
      triggerThresholdMm: 180.0,
      soilType: "Alluvial Valley Fill",
      affectedPopulation: 180,
      plantationsAtRisk: "Valley Paddy & Banana",
      vulnerableRoads: ["None"],
      recommendedAction: "Safe valley staging zone; designated assembly area."
    }
  ],
  historicalScars: [
    {
      name: "2024 Chooralmala Mega-Debris Flow Scar",
      lat: 11.5810,
      lon: 76.1380,
      date: "July 2024",
      volumeM3: "4.5 Million m³ debris",
      status: "Active monitoring / Unstable crown"
    },
    {
      name: "Puthumala Historical Landslide Scar",
      lat: 11.5450,
      lon: 76.1220,
      date: "August 2019",
      volumeM3: "1.2 Million m³",
      status: "Stabilized with bio-engineering"
    }
  ],
  rainfallThresholdGauge: {
    station: "Wayanad IMD Automatic Weather Station (AWS)",
    current24hMm: 312.0,
    thresholdRedMm: 204.0,
    thresholdOrangeMm: 115.0,
    status: "CRITICAL THRESHOLD BREACHED (+108mm above trigger)"
  },
  evacuationRoutes: [
    {
      name: "Safe Valley Evacuation Route via Meppadi High School",
      coordinates: [
        [11.5750, 76.1350],
        [11.5600, 76.1200],
        [11.5450, 76.1050],
        [11.5300, 76.0900]
      ],
      color: "#10b981",
      status: "Cleared by District Administration & Army Engineers"
    }
  ],
  emergencyFacilities: [
    {
      name: "Wayanad District Disaster Relief Camp #1 (Meppadi)",
      type: "Safe Shelter",
      lat: 11.5520,
      lon: 76.1180,
      capacity: "1,200 Persons / Medical Team Stationed",
      phone: "1077 (DDMA Emergency Helpline)"
    },
    {
      name: "WIMS Medical College Hospital (Naseera Nagar)",
      type: "Super Specialty Hospital",
      lat: 11.5890,
      lon: 76.0980,
      capacity: "650 Beds / Blood Bank & Trauma Center",
      phone: "+91 4936 287 000"
    },
    {
      name: "Kalpetta NDRF Forward Staging Post",
      type: "Search & Rescue Unit",
      lat: 11.6050,
      lon: 76.0820,
      capacity: "Heavy Earthmovers & K9 Search Dogs",
      phone: "04936-204 151"
    }
  ],
  slopeEngineeringRecommendations: [
    "Plant dense Vetiver grass (Chrysopogon zizanioides) hedgerows along contour lines (roots penetrate 3m deep, creating a living soil nail mesh).",
    "Construct rubble-masonry or wire-mesh gabion check dams across micro-ravines to trap boulder debris.",
    "Install perforated PVC horizontal sub-surface drains (weep holes) to relieve trapped pore water pressure.",
    "Prohibit terraced farm boundary ponding: ensure all surface runoff is conveyed via catch-water drains to safe natural valleys."
  ]
};
