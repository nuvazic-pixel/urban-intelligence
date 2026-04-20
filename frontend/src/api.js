import axios from 'axios'

const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const api = axios.create({ baseURL: `${BASE}/api` })

export const fetchZones = (params = {}) =>
  api.get('/zones', { params }).then(r => r.data)

export const fetchStats = () =>
  api.get('/stats').then(r => r.data)

export const fetchZone = (id) =>
  api.get(`/zones/${id}`).then(r => r.data)

export const fetchPipelineRuns = () =>
  api.get('/pipeline/runs').then(r => r.data)

export const rescorePreview = (payload) =>
  api.post('/zones/rescore', payload).then(r => r.data)
