"""
Update MultiHazardMap.jsx to include Landslide, Drought, and dynamic event rendering.
"""

with open("frontend/src/components/MultiHazardMap.jsx", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update initial layers state
old_layers_state = """  const [layers, setLayers] = useState({
    fields: true,
    flood: true,
    earthquake: true,
    volcano: true,
    rainfall: true,
    cropDamage: true,
    soilHealth: true
  });"""

new_layers_state = """  const [layers, setLayers] = useState({
    fields: true,
    flood: true,
    drought: true,
    earthquake: true,
    volcano: true,
    rainfall: true,
    landslide: true,
    cropDamage: true,
    soilHealth: true
  });"""

code = code.replace(old_layers_state, new_layers_state)

# 2. Update layersGroupRef initialization
old_group_init = """      layersGroupRef.current = {
        fields: L.layerGroup().addTo(map),
        flood: L.layerGroup().addTo(map),
        earthquake: L.layerGroup().addTo(map),
        volcano: L.layerGroup().addTo(map),
        rainfall: L.layerGroup().addTo(map),
        cropDamage: L.layerGroup().addTo(map),
        soilHealth: L.layerGroup().addTo(map)
      };"""

new_group_init = """      layersGroupRef.current = {
        fields: L.layerGroup().addTo(map),
        flood: L.layerGroup().addTo(map),
        drought: L.layerGroup().addTo(map),
        earthquake: L.layerGroup().addTo(map),
        volcano: L.layerGroup().addTo(map),
        rainfall: L.layerGroup().addTo(map),
        landslide: L.layerGroup().addTo(map),
        cropDamage: L.layerGroup().addTo(map),
        soilHealth: L.layerGroup().addTo(map)
      };"""

code = code.replace(old_group_init, new_group_init)

# 3. Add Landslide and Drought rendering logic inside useEffect
old_soil_end = """    // 7. Soil Health Layer
    if (layers.soilHealth) {
      const soilArea = L.circle([16.4800, 80.6200], {
        radius: 20000,
        fillColor: '#10b981',
        color: '#059669',
        weight: 1,
        fillOpacity: 0.2
      });
      soilArea.bindPopup(`
        <div style="font-family: sans-serif; min-width: 170px; color: #0f172a;">
          <strong style="color: #059669; font-size: 13px;">🌱 Alluvial Delta Soil Zone</strong><br/>
          <span style="font-size: 11px;">Organic Carbon: <b>0.82%</b></span><br/>
          <span style="font-size: 11px;">pH: <b>7.2 (Neutral / Healthy)</b></span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: ISRIC SoilGrids 250m</span>
        </div>
      `);
      soilArea.addTo(groups.soilHealth);
    }
  }, [layers, fields, events]);"""

new_soil_end = """    // 7. Soil Health Layer
    if (layers.soilHealth) {
      const soilArea = L.circle([16.4800, 80.6200], {
        radius: 20000,
        fillColor: '#10b981',
        color: '#059669',
        weight: 1,
        fillOpacity: 0.2
      });
      soilArea.bindPopup(`
        <div style="font-family: sans-serif; min-width: 170px; color: #0f172a;">
          <strong style="color: #059669; font-size: 13px;">🌱 Alluvial Delta Soil Zone</strong><br/>
          <span style="font-size: 11px;">Organic Carbon: <b>0.82%</b></span><br/>
          <span style="font-size: 11px;">pH: <b>7.2 (Neutral / Healthy)</b></span><br/>
          <span style="font-size: 10px; color: #64748b;">Source: ISRIC SoilGrids 250m</span>
        </div>
      `);
      soilArea.addTo(groups.soilHealth);
    }

    // 8. Landslide Layer (GSI NLSM Susceptibility & Debris Flow Slopes)
    if (layers.landslide && groups.landslide) {
      const landslidePoints = [
        { lat: 11.5300, lon: 76.1500, title: 'Wayanad Western Ghats Slope', sev: 'SEVERE (Critical)', rad: 25000 },
        { lat: 17.9250, lon: 82.9500, title: 'Eastern Ghats Terraced Slope', sev: 'MODERATE', rad: 20000 },
        { lat: 31.1048, lon: 77.1734, title: 'Shimla Escarpment Debris Flow', sev: 'HIGH', rad: 22000 }
      ];
      landslidePoints.forEach(pt => {
        const marker = L.circle([pt.lat, pt.lon], {
          radius: pt.rad,
          fillColor: '#047857',
          color: '#065f46',
          weight: 1.5,
          fillOpacity: 0.35,
          dashArray: '5, 5'
        });
        marker.bindPopup(`
          <div style="font-family: sans-serif; min-width: 175px; color: #0f172a;">
            <strong style="color: #047857; font-size: 13px;">⛰️ ${pt.title}</strong><br/>
            <span style="font-size: 11px; color: #dc2626;">Risk: <b>${pt.sev}</b></span><br/>
            <span style="font-size: 11px;">Trigger Threshold: <b>150mm / 24h</b></span><br/>
            <span style="font-size: 10px; color: #64748b;">Source: GSI NLSM & State SDMA</span>
          </div>
        `);
        marker.addTo(groups.landslide);
      });
    }

    // 9. Drought Layer (Soil Moisture Deficit & Semi-Arid Stress)
    if (layers.drought && groups.drought) {
      const droughtPoints = [
        { lat: 15.8281, lon: 78.0373, title: 'Rayalaseema Semi-Arid Moisture Deficit', sev: 'MODERATE', rad: 45000 },
        { lat: 19.8762, lon: 75.3433, title: 'Marathwada Kharif Moisture Stress Zone', sev: 'HIGH', rad: 40000 },
        { lat: 25.4484, lon: 78.5685, title: 'Bundelkhand Chronic Pre-Kharif Drought', sev: 'MODERATE', rad: 50000 }
      ];
      droughtPoints.forEach(pt => {
        const marker = L.circle([pt.lat, pt.lon], {
          radius: pt.rad,
          fillColor: '#d97706',
          color: '#b45309',
          weight: 1.5,
          fillOpacity: 0.3,
          dashArray: '4, 4'
        });
        marker.bindPopup(`
          <div style="font-family: sans-serif; min-width: 175px; color: #0f172a;">
            <strong style="color: #d97706; font-size: 13px;">☀️ ${pt.title}</strong><br/>
            <span style="font-size: 11px; color: #ea580c;">Severity: <b>${pt.sev}</b></span><br/>
            <span style="font-size: 11px;">Root-Zone Moisture: <b>< 16% Volumetric</b></span><br/>
            <span style="font-size: 10px; color: #64748b;">Source: NDAMS / ICAR & Open-Meteo LSM</span>
          </div>
        `);
        marker.addTo(groups.drought);
      });
    }

    // 10. Dynamic Events Overlay (render any additional queried events)
    if (events && events.length > 0) {
      events.forEach(ev => {
        const dtype = (ev.disaster_type || '').toLowerCase();
        let targetGroup = null;
        let color = '#3b82f6';
        if (dtype.includes('flood') && layers.flood) { targetGroup = groups.flood; color = '#2563eb'; }
        else if (dtype.includes('drought') && layers.drought) { targetGroup = groups.drought; color = '#d97706'; }
        else if (dtype.includes('earthquake') && layers.earthquake) { targetGroup = groups.earthquake; color = '#ef4444'; }
        else if (dtype.includes('volcano') && layers.volcano) { targetGroup = groups.volcano; color = '#f59e0b'; }
        else if (dtype.includes('rain') && layers.rainfall) { targetGroup = groups.rainfall; color = '#06b6d4'; }
        else if (dtype.includes('landslide') && layers.landslide) { targetGroup = groups.landslide; color = '#059669'; }

        if (targetGroup && ev.latitude && ev.longitude) {
          const marker = L.circleMarker([ev.latitude, ev.longitude], {
            radius: 8,
            fillColor: color,
            color: '#ffffff',
            weight: 2,
            fillOpacity: 0.9
          });
          marker.bindPopup(`
            <div style="font-family: sans-serif; min-width: 170px; color: #0f172a;">
              <strong style="font-size: 12px; color: ${color};">${ev.title}</strong><br/>
              <span style="font-size: 11px;">Severity: <b>${ev.severity}</b></span><br/>
              <span style="font-size: 10px; color: #64748b;">${ev.location_name}</span>
            </div>
          `);
          marker.addTo(targetGroup);
        }
      });
    }
  }, [layers, fields, events]);"""

code = code.replace(old_soil_end, new_soil_end)

# 4. Add layer toggle buttons for landslide and drought
old_pills = """        {[
          { key: 'fields', label: 'Registered Fields', color: 'bg-emerald-500 text-white' },
          { key: 'flood', label: 'Flood Zones', color: 'bg-blue-500 text-white' },
          { key: 'earthquake', label: 'Earthquake Events', color: 'bg-rose-500 text-white' },
          { key: 'volcano', label: 'Volcano Zones', color: 'bg-amber-500 text-white' },
          { key: 'rainfall', label: 'Rainfall Intensity', color: 'bg-cyan-500 text-white' },
          { key: 'cropDamage', label: 'Crop Damage', color: 'bg-rose-600 text-white' },
          { key: 'soilHealth', label: 'Soil Health', color: 'bg-teal-500 text-white' }
        ].map((item) => {"""

new_pills = """        {[
          { key: 'fields', label: 'Registered Fields', color: 'bg-emerald-500 text-white' },
          { key: 'flood', label: 'Flood Zones', color: 'bg-blue-500 text-white' },
          { key: 'drought', label: 'Drought Stress', color: 'bg-amber-600 text-white' },
          { key: 'earthquake', label: 'Earthquake Events', color: 'bg-rose-500 text-white' },
          { key: 'volcano', label: 'Volcano Zones', color: 'bg-amber-500 text-white' },
          { key: 'rainfall', label: 'Rainfall Intensity', color: 'bg-cyan-500 text-white' },
          { key: 'landslide', label: 'Landslide Slopes', color: 'bg-emerald-700 text-white' },
          { key: 'cropDamage', label: 'Crop Damage', color: 'bg-rose-600 text-white' },
          { key: 'soilHealth', label: 'Soil Health', color: 'bg-teal-500 text-white' }
        ].map((item) => {"""

code = code.replace(old_pills, new_pills)

# 5. Add to Legend
old_legend = """          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" />
            <span>Volcanic Hazard Arc</span>
          </div>"""

new_legend = """          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" />
            <span>Volcanic Hazard Arc</span>
          </div>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-700 inline-block" />
            <span>Landslide Susceptibility Zone</span>
          </div>
          <div className="flex items-center space-x-2">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-600 inline-block" />
            <span>Agricultural Drought Zone</span>
          </div>"""

code = code.replace(old_legend, new_legend)

with open("frontend/src/components/MultiHazardMap.jsx", "w", encoding="utf-8") as f:
    f.write(code)

print("SUCCESS: Updated MultiHazardMap.jsx with Landslide and Drought layers!")
