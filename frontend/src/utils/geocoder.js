function normalizeWhitespace(value) {
  return String(value || '').trim().replace(/\s+/g, ' ');
}

export function scoreGeocodeResult(item, query) {
  const q = normalizeWhitespace(query).toLowerCase();
  const name = normalizeWhitespace(item.location_name).toLowerCase();
  const display = normalizeWhitespace(item.display_name).toLowerCase();
  let score = 0;

  if (name && name === q) score += 1000;
  else if (name && name.startsWith(q)) score += 300;
  else if (name && (name.includes(q) || q.includes(name))) score += 200;

  const queryTokens = q.split(' ').filter(Boolean);
  const nameTokens = name.split(' ').filter(Boolean);
  const overlap = queryTokens.filter((token) => nameTokens.includes(token)).length;
  score += overlap * 50;
  if (queryTokens.length > 0 && queryTokens.every((token) => name.includes(token))) score += 200;

  const poiHints = ['college', 'engineering', 'dental', 'university', 'institute', 'school', 'hospital', 'airport', 'station'];
  poiHints.forEach((hint) => {
    if (q.includes(hint) && name.includes(hint)) score += 150;
  });

  if (item.osm_key && ['amenity', 'building', 'office', 'shop', 'tourism', 'leisure', 'man_made', 'historic', 'public_transport', 'railway'].includes(item.osm_key)) {
    score += 100;
  }
  if (item.importance) {
    const importance = Number(item.importance);
    if (Number.isFinite(importance)) score += importance * 10;
  }
  if (display.includes(q)) score += 25;
  score -= name.length * 0.1;
  return score;
}

async function fetchPhotonResults(query) {
  const url = `https://photon.komoot.io/api/?q=${encodeURIComponent(query)}&limit=20&lang=en`;
  const response = await fetch(url, { headers: { Accept: 'application/json' } });
  if (!response.ok) throw new Error(`Photon HTTP ${response.status}`);
  const data = await response.json();
  return (data.features || []).map((feature) => {
    const props = feature.properties || {};
    const coords = feature.geometry?.coordinates || [];
    const lon = Number(coords[0]);
    const lat = Number(coords[1]);
    const name = normalizeWhitespace(props.name || props.street || query);
    const display = [props.name, props.street, props.district, props.city || props.county, props.state, props.country]
      .map(normalizeWhitespace)
      .filter(Boolean)
      .join(', ');
    const key = String(props.osm_key || '').toLowerCase();
    const isBuilding = ['amenity', 'building', 'office', 'shop', 'tourism', 'leisure', 'man_made'].includes(key);
    return {
      display_name: display || name,
      location_name: name,
      lat,
      lon,
      is_building: isBuilding,
      land_category: isBuilding ? 'Building / Built-up Structure' : 'Agricultural Farmland / Open Soil',
      can_cultivate: !isBuilding,
      osm_key: props.osm_key,
      importance: 0,
    };
  }).filter((item) => Number.isFinite(item.lat) && Number.isFinite(item.lon));
}

async function fetchNominatimResults(query) {
  const params = new URLSearchParams({
    q: query,
    format: 'json',
    addressdetails: '1',
    extratags: '1',
    namedetails: '1',
    limit: '20',
    countrycodes: 'in',
    'accept-language': 'en',
  });
  const url = `https://nominatim.openstreetmap.org/search?${params.toString()}`;
  const response = await fetch(url, { headers: { Accept: 'application/json' } });
  if (!response.ok) throw new Error(`Nominatim HTTP ${response.status}`);
  const data = await response.json();
  return (Array.isArray(data) ? data : []).map((item) => {
    const addr = item.address || {};
    const shortParts = [];
    ['building', 'amenity', 'village', 'suburb', 'town', 'city', 'county', 'state_district', 'state'].forEach((key) => {
      if (addr[key] && !shortParts.includes(addr[key])) shortParts.push(addr[key]);
    });
    const shortName = shortParts.length ? shortParts.slice(0, 3).join(', ') : (item.name || String(item.display_name || '').split(',')[0]);
    const cls = String(item.class || '').toLowerCase();
    const poiClasses = new Set(['amenity', 'shop', 'tourism', 'leisure', 'man_made', 'historic', 'public_transport', 'railway', 'aeroway', 'waterway', 'natural', 'place', 'boundary']);
    const isBuilding = poiClasses.has(cls) && ['amenity', 'building', 'office', 'shop'].includes(cls);
    return {
      display_name: item.display_name || '',
      location_name: shortName,
      lat: Number(item.lat),
      lon: Number(item.lon),
      is_building: isBuilding,
      land_category: isBuilding ? 'Building / Built-up Structure' : 'Agricultural Farmland / Open Soil',
      can_cultivate: !isBuilding,
      osm_key: cls,
      importance: item.importance,
    };
  }).filter((item) => Number.isFinite(item.lat) && Number.isFinite(item.lon));
}
export async function geocodeIndianLocations(query) {
  const q = normalizeWhitespace(query);
  if (!q) return [];

  if (/^([-+]?\d{1,2}(?:\.\d+)?)[,\s]+([-+]?\d{1,3}(?:\.\d+)?)$/.test(q)) {
    const match = q.match(/^([-+]?\d{1,2}(?:\.\d+)?)[,\s]+([-+]?\d{1,3}(?:\.\d+)?)$/);
    const lat = Number(match[1]);
    const lon = Number(match[2]);
    if (Number.isFinite(lat) && Number.isFinite(lon) && lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180) {
      return [{
        display_name: `Coordinates (${lat.toFixed(5)}, ${lon.toFixed(5)})`,
        location_name: `Plot at ${lat.toFixed(4)}°, ${lon.toFixed(4)}°`,
        lat,
        lon,
        is_building: false,
        land_category: 'Agricultural Farmland / Open Soil',
        can_cultivate: true,
        osm_key: 'place',
        importance: 0,
      }];
    }
  }

  const googleKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY;
  if (googleKey) {
    try {
      const url = `https://maps.googleapis.com/maps/api/geocode/json?address=${encodeURIComponent(q)}&region=in&key=${googleKey}`;
      const response = await fetch(url);
      const data = await response.json();
      const results = (data.results || []).map((result) => {
        const types = result.types || [];
        const isBuilding = /school|college|university|hospital|building/i.test(types.join(' '));
        return {
          display_name: result.formatted_address || q,
          location_name: (result.address_components?.[0]?.long_name) || result.formatted_address?.split(',')[0] || q,
          lat: Number(result.geometry?.location?.lat),
          lon: Number(result.geometry?.location?.lng),
          is_building: isBuilding,
          land_category: isBuilding ? 'Building / Built-up Structure' : 'Agricultural Farmland / Open Soil',
          can_cultivate: !isBuilding,
          osm_key: types[0] || 'place',
          importance: 0,
        };
      }).filter((item) => Number.isFinite(item.lat) && Number.isFinite(item.lon));
      if (results.length) {
        return results
          .map((item) => ({ ...item, _score: scoreGeocodeResult(item, q) }))
          .sort((a, b) => b._score - a._score)
          .map(({ _score, ...item }) => item);
      }
    } catch (error) {
      console.warn('Google geocoding failed, falling back:', error);
    }
  }

  const mapboxToken = import.meta.env.VITE_MAPBOX_ACCESS_TOKEN;
  if (mapboxToken) {
    try {
      const url = `https://api.mapbox.com/geocoding/v5/mapbox.places/${encodeURIComponent(q)}.json?country=in&limit=20&access_token=${mapboxToken}`;
      const response = await fetch(url);
      const data = await response.json();
      const results = (data.features || []).map((feature) => {
        const placeType = feature.place_type || [];
        const isBuilding = /poi|building/i.test(placeType.join(' '));
        return {
          display_name: feature.place_name || q,
          location_name: feature.text || feature.place_name?.split(',')[0] || q,
          lat: Number(feature.center?.[1]),
          lon: Number(feature.center?.[0]),
          is_building: isBuilding,
          land_category: isBuilding ? 'Building / Built-up Structure' : 'Agricultural Farmland / Open Soil',
          can_cultivate: !isBuilding,
          osm_key: placeType[0] || 'place',
          importance: feature.relevance ? feature.relevance * 10 : 0,
        };
      }).filter((item) => Number.isFinite(item.lat) && Number.isFinite(item.lon));
      if (results.length) {
        return results
          .map((item) => ({ ...item, _score: scoreGeocodeResult(item, q) }))
          .sort((a, b) => b._score - a._score)
          .map(({ _score, ...item }) => item);
      }
    } catch (error) {
      console.warn('Mapbox geocoding failed, falling back:', error);
    }
  }

  try {
    const results = await fetchPhotonResults(q);
    if (results.length) {
      return results
        .map((item) => ({ ...item, _score: scoreGeocodeResult(item, q) }))
        .sort((a, b) => b._score - a._score)
        .map(({ _score, ...item }) => item);
    }
  } catch (error) {
    console.warn('Photon geocoding failed, falling back to Nominatim:', error);
  }

  try {
    const results = await fetchNominatimResults(q);
    return results
      .map((item) => ({ ...item, _score: scoreGeocodeResult(item, q) }))
      .sort((a, b) => b._score - a._score)
      .map(({ _score, ...item }) => item);
  } catch (error) {
    console.error('Nominatim geocoding failed:', error);
    return [];
  }
}