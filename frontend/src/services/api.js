import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL
const api = axios.create({
  baseURL: API_URL ? `${API_URL.replace(/\/$/, '')}/api` : '/api',
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

// ── Health ────────────────────────────────────────────────────────────────────
export const getHealth = () => api.get('/health')

// ── Profiles ──────────────────────────────────────────────────────────────────
export const getProfiles = () => api.get('/profiles')
export const createProfile = (data) => api.post('/profiles', data)
export const updateProfile = (id, data) => api.put(`/profiles/${id}`, data)
export const deleteProfile = (id) => api.delete(`/profiles/${id}`)
export const seedProfiles = () => api.post('/profiles/seed')
export const parseRawUpworkProfile = (raw_text) =>
  api.post('/profiles/parse-raw-upwork', { raw_text })

// ── Matcher ───────────────────────────────────────────────────────────────────
export const matchProfiles = (data) => api.post('/match', data)

// ── Job Suitability Evaluator ─────────────────────────────────────────────────
export const evaluateJob = (data) => api.post('/evaluate', data)

// ── Proposal & Follow-Ups ─────────────────────────────────────────────────────
export const generateProposal = (data) => api.post('/proposal/generate', data)
export const generateProposalStrategy = (data) => api.post('/proposal/strategy', data)
export const generateFollowUps = (data) => api.post('/proposal/followup', data)

// ── Portfolio & Case Studies ──────────────────────────────────────────────────
export const getPortfolioProjects = (profileId) => api.get(`/portfolio/${profileId}`)
export const createPortfolioProject = (data) => api.post('/portfolio', data)
export const updatePortfolioProject = (id, data) => api.put(`/portfolio/${id}`, data)
export const deletePortfolioProject = (id) => api.delete(`/portfolio/${id}`)

export default api

