const API_BASE = '/api';

export function getStoredApiKey() {
  return localStorage.getItem('netpulse_api_key') || '';
}

export function setStoredApiKey(key) {
  if (key) {
    localStorage.setItem('netpulse_api_key', key);
  } else {
    localStorage.removeItem('netpulse_api_key');
  }
}

async function request(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  const apiKey = getStoredApiKey();
  if (apiKey) {
    headers['X-API-Key'] = apiKey;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (res.status === 204) {
    return null;
  }
  const text = await res.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }
  if (!res.ok) {
    const detail = data && typeof data === 'object' ? data.detail : res.statusText;
    throw new Error(detail || `HTTP ${res.status}`);
  }
  return data;
}

export const api = {
  getSummary: () => request('/dashboard/summary'),
  getTrends: (hours = 6) => request(`/dashboard/trends?hours=${hours}`),

  listDevices: () => request('/devices'),
  createDevice: (payload) => request('/devices', { method: 'POST', body: JSON.stringify(payload) }),
  updateDevice: (id, payload) => request(`/devices/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteDevice: (id) => request(`/devices/${id}`, { method: 'DELETE' }),
  probeDevice: (id) => request(`/devices/${id}/probe`, { method: 'POST' }),
  probeAllDevices: () => request('/devices/probe-all', { method: 'POST' }),
  getDeviceLogs: (id, limit = 30) => request(`/devices/${id}/logs?limit=${limit}`),

  listDiagnostics: (limit = 25) => request(`/diagnostics?limit=${limit}`),
  runDiagnostic: (payload) => request('/diagnostics/run', { method: 'POST', body: JSON.stringify(payload) }),

  getInterfaces: () => request('/bandwidth/interfaces'),
  sampleBandwidth: () => request('/bandwidth/sample', { method: 'POST' }),
  getBandwidthHistory: (limit = 80) => request(`/bandwidth/history?limit=${limit}`),

  listAlerts: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.status) qs.set('status', params.status);
    if (params.severity) qs.set('severity', params.severity);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/alerts${suffix}`);
  },
  acknowledgeAlert: (id) => request(`/alerts/${id}/acknowledge`, { method: 'POST' }),
  resolveAlert: (id) => request(`/alerts/${id}/resolve`, { method: 'POST' }),

  listReports: () => request('/reports'),
  generateReport: (payload) => request('/reports/generate', { method: 'POST', body: JSON.stringify(payload) }),
  getChartUrl: (hours = 24, cacheBust = 0) => `${API_BASE}/reports/chart.png?hours=${hours}&t=${cacheBust}`,
  getReportDownloadUrl: (id) => `${API_BASE}/reports/${id}/download`,
};
