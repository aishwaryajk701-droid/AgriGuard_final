"""
Update DisasterWatchView.jsx with Drought and Landslide tabs and actions.
"""

with open("frontend/src/components/DisasterWatchView.jsx", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update filteredDisasters to use includes
old_filter = """  const filteredDisasters = disasters.filter((d) => {
    if (selectedTab === 'all') return true;
    return d.disaster_type.toLowerCase() === selectedTab.toLowerCase();
  });"""

new_filter = """  const filteredDisasters = disasters.filter((d) => {
    if (selectedTab === 'all') return true;
    return (d.disaster_type || '').toLowerCase().includes(selectedTab.toLowerCase());
  });"""

code = code.replace(old_filter, new_filter)

# 2. Update filter tabs list
old_filter_tabs = """        {[
          { id: 'all', label: 'All Hazards' },
          { id: 'flood', label: '🌊 Flood Monitoring' },
          { id: 'earthquake', label: '🌎 Earthquake Monitor' },
          { id: 'volcano', label: '🌋 Volcano Risk' },
          { id: 'extreme rainfall', label: '🌧️ Heavy Rainfall' }
        ].map((tab) => ("""

new_filter_tabs = """        {[
          { id: 'all', label: 'All Hazards' },
          { id: 'flood', label: '🌊 Flood Monitoring' },
          { id: 'drought', label: '☀️ Drought & Heat' },
          { id: 'earthquake', label: '🌎 Earthquake Monitor' },
          { id: 'volcano', label: '🌋 Volcano Risk' },
          { id: 'extreme rainfall', label: '🌧️ Heavy Rainfall' },
          { id: 'landslide', label: '⛰️ Landslide Hazard' }
        ].map((tab) => ("""

code = code.replace(old_filter_tabs, new_filter_tabs)

# 3. Update emergencyActionTab selector
old_action_tabs = """          {[
            { id: 'flood', label: '🌊 Flood Actions' },
            { id: 'earthquake', label: '🌎 Earthquake Actions' },
            { id: 'volcano', label: '🌋 Volcanic Activity' }
          ].map((tab) => ("""

new_action_tabs = """          {[
            { id: 'flood', label: '🌊 Flood Actions' },
            { id: 'drought', label: '☀️ Drought Mitigation' },
            { id: 'earthquake', label: '🌎 Earthquake Actions' },
            { id: 'volcano', label: '🌋 Volcanic Activity' },
            { id: 'landslide', label: '⛰️ Landslide Defense' }
          ].map((tab) => ("""

code = code.replace(old_action_tabs, new_action_tabs)

# 4. Add Drought and Landslide to emergency action lists
old_immediate_actions = """              {emergencyActionTab === 'volcano' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Shake or mist vegetable leaves to wash away abrasive silicate dust.</li>
                  <li>Cover open farm ponds and animal water troughs with tarpaulins immediately.</li>
                  <li>Keep livestock sheltered indoors during heavy atmospheric haze.</li>
                  <li>Wipe dust off solar pump panels to restore irrigation electricity.</li>
                </ul>
              )}"""

new_immediate_actions = """              {emergencyActionTab === 'volcano' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Shake or mist vegetable leaves to wash away abrasive silicate dust.</li>
                  <li>Cover open farm ponds and animal water troughs with tarpaulins immediately.</li>
                  <li>Keep livestock sheltered indoors during heavy atmospheric haze.</li>
                  <li>Wipe dust off solar pump panels to restore irrigation electricity.</li>
                </ul>
              )}

              {emergencyActionTab === 'drought' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Apply 5-7 cm layer of crop residue mulch (paddy straw, sugarcane bagasse) immediately.</li>
                  <li>Shift all irrigation to late-evening or nighttime drip cycles to reduce evaporation.</li>
                  <li>Prioritize protective watering strictly for flowering and pod-filling crop stages.</li>
                  <li>Inspect drip manifolds for mineral carbonate scale and clear emitter blockages.</li>
                </ul>
              )}

              {emergencyActionTab === 'landslide' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Evacuate plantation workers and livestock from steep cut-slopes and ravine beds.</li>
                  <li>Clear all brush and boulders from upper contour catch-water drainage ditches.</li>
                  <li>Inspect retaining wall weep holes; unblock silt to relieve hydrostatic pressure.</li>
                  <li>Seal visible crown tension cracks on terrace ridges with tamped impervious clay.</li>
                </ul>
              )}"""

code = code.replace(old_immediate_actions, new_immediate_actions)

old_longterm_actions = """              {emergencyActionTab === 'volcano' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Broadcast agricultural lime or dolomite if volcanic sulfur rain dropped soil pH below 5.5.</li>
                  <li>Feed livestock only verified uncontaminated fodder stored in closed godowns.</li>
                  <li>Irrigate crops via drip lines to avoid wetting foliar ash deposits.</li>
                  <li>Submit loss proof via AgriGuard Government Schemes for SDRF assistance.</li>
                </ul>
              )}"""

new_longterm_actions = """              {emergencyActionTab === 'volcano' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Broadcast agricultural lime or dolomite if volcanic sulfur rain dropped soil pH below 5.5.</li>
                  <li>Feed livestock only verified uncontaminated fodder stored in closed godowns.</li>
                  <li>Irrigate crops via drip lines to avoid wetting foliar ash deposits.</li>
                  <li>Submit loss proof via AgriGuard Government Schemes for SDRF assistance.</li>
                </ul>
              )}

              {emergencyActionTab === 'drought' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Foliar spray 1% Potassium Nitrate (KNO3) or 0.5% Zinc Sulfate to reduce leaf water loss.</li>
                  <li>Incorporate biochar or well-rotted farmyard manure into furrows to boost moisture retention.</li>
                  <li>Switch failed parcels to short-duration drought-hardy pulses (moong, urad) or millets.</li>
                  <li>Register for PMFBY localized drought relief and interest subvention claims.</li>
                </ul>
              )}

              {emergencyActionTab === 'landslide' && (
                <ul className="text-xs text-slate-300 space-y-2.5 list-disc list-inside">
                  <li>Plant dense deep-rooting Vetiver grass (Khus) bio-mesh along terrace embankment rims.</li>
                  <li>Construct cascading dry-stone check dams across drainage ravines to arrest silt velocity.</li>
                  <li>Divert roof and terrace runoff directly into natural rock-lined drain paths.</li>
                  <li>Submit geo-tagged damage photographs for State Disaster Relief (SDRF) slope restoration funds.</li>
                </ul>
              )}"""

code = code.replace(old_longterm_actions, new_longterm_actions)

# 5. Add Drought option to damage modal
old_damage_options = """                    <option value="Flood">Flood / Inundation</option>
                    <option value="Earthquake">Earthquake / Tremor</option>"""

new_damage_options = """                    <option value="Flood">Flood / Inundation</option>
                    <option value="Drought">Drought / Severe Moisture Deficit</option>
                    <option value="Earthquake">Earthquake / Tremor</option>"""

code = code.replace(old_damage_options, new_damage_options)

with open("frontend/src/components/DisasterWatchView.jsx", "w", encoding="utf-8") as f:
    f.write(code)

print("SUCCESS: Updated DisasterWatchView.jsx with Drought and Landslide support!")
