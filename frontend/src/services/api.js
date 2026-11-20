const API_BASE = '/api';

function getAuthHeader() {
  const token = localStorage.getItem('agriguard_token');
  return token ? { 'Authorization': `Bearer ${token}` } : {};
}

async function request(endpoint, options = {}) {
  const headers = {
    ...getAuthHeader(),
    ...(options.headers || {})
  };

  // If body is FormData, do not set Content-Type header (browser will set boundary)
  if (options.body instanceof FormData) {
    delete headers['Content-Type'];
  } else if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(options.body);
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 300000);
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
    signal: controller.signal,
  }).finally(() => clearTimeout(timeoutId));

  if (response.status === 401) {
    // If unauthorized, clear token if expired
    const isLoginAttempt = endpoint.includes('/auth/login') || endpoint.includes('/auth/register');
    if (!isLoginAttempt) {
      localStorage.removeItem('agriguard_token');
      localStorage.removeItem('agriguard_user');
      window.dispatchEvent(new Event('auth_expired'));
    }
  }

  if (!response.ok) {
    let errorDetail = 'Request failed';
    try {
      const errData = await response.json();
      const detail = errData.detail ?? errData.message;
      if (typeof detail === 'string') {
        errorDetail = detail;
      } else if (Array.isArray(detail)) {
        errorDetail = detail.map((item) => {
          const location = Array.isArray(item.loc) ? item.loc.join('.') : '';
          return [location, item.msg || JSON.stringify(item)].filter(Boolean).join(': ');
        }).join('; ');
      } else if (detail !== undefined) {
        errorDetail = JSON.stringify(detail);
      } else {
        errorDetail = JSON.stringify(errData);
      }
    } catch {
      errorDetail = response.statusText || `HTTP ${response.status}`;
    }
    throw new Error(errorDetail);
  }

  if (response.status === 204) {
    return null;
  }

  return await response.json();
}

export const api = {
  // Authentication
  register: (data) => request('/auth/register', { method: 'POST', body: data }),
  verifyEmailOtp: (data) => request('/auth/verify-email-otp', { method: 'POST', body: data }),
  resendEmailOtp: (data) => request('/auth/resend-email-otp', { method: 'POST', body: data }),
  login: (data) => request('/auth/login', { method: 'POST', body: data }),
  getMe: () => request('/auth/me', { method: 'GET' }),
  initiateIdentity: (data) => request('/auth/identity/initiate', { method: 'POST', body: data }),
  verifyIdentity: (data) => request('/auth/identity/verify', { method: 'POST', body: data }),
  getAdminUsers: () => request('/auth/admin/users', { method: 'GET' }),

  // Fields
  getFields: () => request('/fields', { method: 'GET' }),
  getField: (id) => request(`/fields/${id}`, { method: 'GET' }),
  getFieldLatestAnalysis: (id) => request(`/fields/${id}/latest-analysis`, { method: 'GET' }),
  getFieldAnalyses: (id) => request(`/fields/${id}/analyses`, { method: 'GET' }),
  getFieldAnalysisHistory: (id) => request(`/fields/${id}/analysis-history`, { method: 'GET' }),
  createFieldAnalysis: (id, data) => request(`/fields/${id}/analyses`, { method: 'POST', body: data }),
  createField: (data) => request('/fields', { method: 'POST', body: data }),
  initializePrimaryField: () => request('/fields/initialize-primary', { method: 'POST' }),
  updateField: (id, data) => request(`/fields/${id}`, { method: 'PUT', body: data }),
  deleteField: (id) => request(`/fields/${id}`, { method: 'DELETE' }),
  detectLocation: (lat, lon, hint = '') => {
    const q = hint ? `&hint=${encodeURIComponent(hint)}` : '';
    return request(`/fields/detect-location?lat=${lat}&lon=${lon}${q}`, { method: 'GET' });
  },
  searchLocation: (query) => request(`/fields/search-location?q=${encodeURIComponent(query)}`, { method: 'GET' }),

  // Land Soil Analysis
  analyzeLand: (data) => request('/soil/analyze-land', { method: 'POST', body: data }),

  // Satellite Analysis
  analyzeDrawnPolygon: (geometry, options = {}) =>
    request('/live/analyze-polygon', {
      method: 'POST',
      body: { geometry, ...options }
    }),
  analyzeHazardAnomalies: (geometry, bbox = null) =>
    request('/hazards/analyze-polygon', {
      method: 'POST',
      body: { geometry, bbox }
    }),
  searchScenes: (lat, lon) => request(`/satellite/scenes?lat=${lat}&lon=${lon}`, { method: 'GET' }),
  analyzeSatellite: (fieldId, compareHistorical = true) =>
    request('/satellite/analyze', {
      method: 'POST',
      body: { field_id: fieldId, compare_historical: compareHistorical }
    }),
  getSingleSatelliteScan: (fieldId) => request(`/satellite/fields/${fieldId}/multi-hazard-scan`, { method: 'GET' }),
  runSingleSatelliteScan: (fieldId) => request(`/satellite/fields/${fieldId}/multi-hazard-scan`, { method: 'POST' }),
  scanCoordinatesMultiHazard: (data) => request('/satellite/scan-coordinates', { method: 'POST', body: data }),
  getFieldInSARDeformation: (fieldId) => request(`/satellite/fields/${fieldId}/insar-deformation`, { method: 'GET' }),
  getFieldDroughtProducts: (fieldId) => request(`/satellite/fields/${fieldId}/drought-observation-products`, { method: 'GET' }),

  // Soil & Uploaded Image Analysis
  uploadSoilAndAnalyze: (fieldId, imageType, file) => {
    const formData = new FormData();
    formData.append('field_id', fieldId);
    formData.append('image_type', imageType);
    formData.append('file', file);
    return request('/soil/upload-and-analyze', { method: 'POST', body: formData });
  },
  getAnalysisDetails: (analysisId) => request(`/soil/analysis/${analysisId}`, { method: 'GET' }),

  // Crop Engine
  getCropRecs: (analysisId) => request(`/crops/recommendations/${analysisId}`, { method: 'GET' }),
  getFertilizers: (analysisId) => request(`/crops/fertilizers/${analysisId}`, { method: 'GET' }),
  getRisks: (analysisId) => request(`/crops/risks/${analysisId}`, { method: 'GET' }),

  // Seed AI
  uploadSeedAndAnalyze: (seedCropType, file) => {
    const formData = new FormData();
    formData.append('seed_crop_type', seedCropType);
    formData.append('file', file);
    return request('/seeds/analyze', { method: 'POST', body: formData });
  },
  getSeedHistory: () => request('/seeds/history', { method: 'GET' }),
  getSeedDetail: (id) => request(`/seeds/${id}`, { method: 'GET' }),
  deleteSeedScan: (id) => request(`/seeds/${id}`, { method: 'DELETE' }),

  // History
  getUnifiedHistory: (category = null) => {
    const q = category ? `?category=${category}` : '';
    return request(`/history${q}`, { method: 'GET' });
  },

  // Dashboard
  getDashboardSummary: () => request('/dashboard/summary', { method: 'GET' }),

  // Images
  getUserImages: (fieldId = null, imageType = null) => {
    const params = new URLSearchParams();
    if (fieldId) params.append('field_id', fieldId);
    if (imageType) params.append('image_type', imageType);
    const qs = params.toString() ? `?${params.toString()}` : '';
    return request(`/images${qs}`, { method: 'GET' });
  },

  // Disaster Management & Multi-Hazard
  getDisasters: (fieldId = null) => {
    const q = fieldId ? `?field_id=${fieldId}` : '';
    return request(`/disasters${q}`, { method: 'GET' });
  },
  getFieldRisk: (fieldId) => request(`/disasters/fields/${fieldId}/risk`, { method: 'GET' }),
  analyzeFieldDisaster: (fieldId, disasterType = 'Flood') =>
    request(`/disasters/fields/${fieldId}/analyze?disaster_type=${encodeURIComponent(disasterType)}`, { method: 'POST' }),
  simulateDisaster: (scenario = 'flood', fieldId = null) => {
    const fq = fieldId ? `&field_id=${fieldId}` : '';
    return request(`/disasters/simulate?scenario=${encodeURIComponent(scenario)}${fq}`, { method: 'POST' });
  },
  reportFarmDamage: (formData) => request('/disasters/report-damage', { method: 'POST', body: formData }),
  getFieldTimeline: (fieldId) => request(`/disasters/timeline/${fieldId}`, { method: 'GET' }),
  getFieldEvidence: (fieldId) => request(`/disasters/fields/${fieldId}/evidence`, { method: 'GET' }),

  // Government Support & Disaster Damage Reports
  getGovernmentSchemes: (params = {}) => {
    const cleanParams = Object.fromEntries(Object.entries(params).filter(([_, v]) => v !== null && v !== undefined && v !== ''));
    const query = new URLSearchParams(cleanParams).toString();
    return request('/government/schemes' + (query ? '?' + query : ''), { method: 'GET' });
  },
  getGovernmentStates: () => request('/government/states', { method: 'GET' }),
  getGovernmentHazards: () => request('/government/hazards', { method: 'GET' }),
  recommendGovernmentSupport: (data) => request('/government/recommend', { method: 'POST', body: data }),
  getDamageReport: (fieldId, disasterType = 'Flood') =>
    request(`/government/damage-report/${fieldId}?disaster_type=${encodeURIComponent(disasterType)}`, { method: 'GET' }),
  submitSchemeApplication: (data) => request('/government/applications', { method: 'POST', body: data }),
  getMySchemeApplications: () => request('/government/my-applications', { method: 'GET' }),

  // Administrative Command Portal (Protected by Admin Role)
  getAdminFarmers: () => request('/admin/farmers', { method: 'GET' }),
  sendFarmerEmailVerification: (userId) => request(`/admin/farmers/${userId}/send-verification`, { method: 'POST' }),
  getAdminFieldsMonitoring: () => request('/admin/fields-monitoring', { method: 'GET' }),
  getAdminAlertLogs: () => request('/admin/alerts', { method: 'GET' }),
  sendAdminDisasterAlert: (data) => request('/admin/alerts/send', { method: 'POST', body: data }),
  getAdminSchemeApplications: (status = null) =>
    request(`/admin/scheme-applications${status ? `?status_filter=${encodeURIComponent(status)}` : ''}`, { method: 'GET' }),
  reviewAdminSchemeApplication: (appId, data) =>
    request(`/admin/scheme-applications/${appId}/review`, { method: 'PUT', body: data })
};
