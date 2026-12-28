import { Platform } from 'react-native';

const DEFAULT_BASE_URL =
  Platform.OS === 'android' ? 'http://10.0.2.2:5000' : 'http://127.0.0.1:5000';

let baseUrl = DEFAULT_BASE_URL;

export function getBaseUrl() {
  return baseUrl;
}

export function setBaseUrl(url) {
  baseUrl = (url || DEFAULT_BASE_URL).replace(/\/+$/, '');
}

async function request(method, path, { params, body } = {}) {
  let url = `${baseUrl}${path}`;
  if (params) {
    const qs = Object.entries(params)
      .filter(([, v]) => v !== undefined && v !== null && String(v).trim() !== '')
      .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
      .join('&');
    if (qs) url += `?${qs}`;
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 9000);
  try {
    const res = await fetch(url, {
      method,
      headers: {
        Accept: 'application/json',
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
    const text = await res.text();
    let data = {};
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = { error: text };
    }
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error(`Backend timeout reaching ${baseUrl}. Make sure run_backend.py is running.`);
    }
    if (err.message && err.message.includes('Failed to fetch')) {
      throw new Error(`Cannot reach Python backend at ${baseUrl}. Start it with: python run_backend.py`);
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  getMeta: () => request('GET', '/api/meta'),
  getHealth: () => request('GET', '/api/health'),
  login: (username, password, preferred_node = 'H1') =>
    request('POST', '/api/auth/login', { body: { username, password, preferred_node } }),

  getDashboard: (active_node) =>
    request('GET', '/api/dashboard', { params: { active_node } }),

  getDoctors: (params) => request('GET', '/api/doctors', { params }),
  createDoctor: (data, actor) => request('POST', '/api/doctors', { body: { ...data, actor } }),
  updateDoctor: (hospital, doctorCode, data, actor) =>
    request('PUT', `/api/doctors/${hospital}/${doctorCode}`, { body: { ...data, actor } }),
  getDoctorSlots: (hospital, doctorCode, date) =>
    request('GET', `/api/doctors/${hospital}/${doctorCode}/slots`, { params: { date } }),

  getPatients: (params) => request('GET', '/api/patients', { params }),
  createPatient: (data, actor) => request('POST', '/api/patients', { body: { ...data, actor } }),
  getPatientHistory: (ghid, active_node) =>
    request('GET', `/api/patients/${ghid}/history`, { params: { active_node } }),

  getAppointments: (params) => request('GET', '/api/appointments', { params }),
  createAppointment: (data, actor) => request('POST', '/api/appointments', { body: { ...data, actor } }),
  updateAppointment: (hospital, code, data, actor) =>
    request('PUT', `/api/appointments/${hospital}/${code}`, { body: { ...data, actor } }),
  deleteAppointment: (hospital, code, actor) =>
    request('DELETE', `/api/appointments/${hospital}/${code}`, { params: { actor } }),

  getReferrals: (params) => request('GET', '/api/referrals', { params }),
  createReferral: (data, actor) => request('POST', '/api/referrals', { body: { ...data, actor } }),
  updateReferral: (toHospital, code, data, actor) =>
    request('PUT', `/api/referrals/${toHospital}/${code}`, { body: { ...data, actor } }),

  getAuditLogs: (params) => request('GET', '/api/audit', { params }),
  simulateNode: (nodeCode, offline) =>
    request('POST', `/api/cluster/nodes/${nodeCode}/simulate`, { body: { offline } }),
  initCluster: (force_seed = false) =>
    request('POST', '/api/cluster/init', { body: { force_seed } }),
};
