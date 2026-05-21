import axios from 'axios'

const BASE = import.meta.env.VITE_API_URL || '/api/v1'

const api = axios.create({
  baseURL: BASE,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

// ─── Dashboard ────────────────────────────────────────────────────────────────

export const getDashboardKPIs = (carrierId) =>
  api.get('/dashboard/kpis', { params: { carrier_id: carrierId } }).then(r => r.data)

export const getStatusDistribution = (carrierId) =>
  api.get('/dashboard/status-distribution', { params: { carrier_id: carrierId } }).then(r => r.data)

export const getRiskDistribution = (carrierId) =>
  api.get('/dashboard/risk-distribution', { params: { carrier_id: carrierId } }).then(r => r.data)

export const getStateChart = (carrierId, state = null, topN = 10) =>
  api.get('/dashboard/state-chart', { params: { carrier_id: carrierId, state, top_n: topN } }).then(r => r.data)

export const getVarianceThreshold = (carrierId) =>
  api.get('/dashboard/variance-threshold', { params: { carrier_id: carrierId } }).then(r => r.data)

export const globalSearch = (q, carrierId = null, limit = 10) =>
  api.get('/dashboard/search', { params: { q, carrier_id: carrierId, limit } }).then(r => r.data)

// ─── Policies ────────────────────────────────────────────────────────────────

export const listPolicies = (params) =>
  api.get('/policies', { params }).then(r => r.data)

export const getPolicyDetail = (policyId) =>
  api.get(`/policies/${policyId}`).then(r => r.data)

export const getPolicyByNumber = (policyNumber) =>
  api.get(`/policies/by-number/${policyNumber}`).then(r => r.data)

export const getPremiumVariance = (policyId) =>
  api.get(`/policies/${policyId}/premium-variance`).then(r => r.data)

export const getPayrollVariance = (policyId) =>
  api.get(`/policies/${policyId}/payroll-variance`).then(r => r.data)

export const getClassCodeVariance = (policyId) =>
  api.get(`/policies/${policyId}/class-code-variance`).then(r => r.data)

export const getPayrollReports = (policyId) =>
  api.get(`/policies/${policyId}/payroll-reports`).then(r => r.data)

export const getAIAnalysis = (policyId) =>
  api.get(`/policies/${policyId}/analysis`).then(r => r.data)

// ─── Reference ───────────────────────────────────────────────────────────────

export const listCarriers = () =>
  api.get('/carriers').then(r => r.data)

export const listAgencies = (state = null) =>
  api.get('/agencies', { params: { state } }).then(r => r.data)

// ─── Ingestion ────────────────────────────────────────────────────────────────

export const uploadFile = (formData) =>
  api.post('/ingestion/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data)

export const listIngestionRuns = (params) =>
  api.get('/ingestion/runs', { params }).then(r => r.data)

export const getIngestionRun = (runId) =>
  api.get(`/ingestion/runs/${runId}`).then(r => r.data)

export default api
