import axios from 'axios'
import { getStoredToken, clearTokens, redirectToLogin } from './auth'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'

const api = axios.create({ baseURL: BASE_URL })

api.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 403) {
      clearTokens()
      redirectToLogin()
    }
    return Promise.reject(err)
  }
)

// ── Users ─────────────────────────────────────────────────────────────────────

export const getUser = (username) => api.get(`/users/${username}`)
export const createUser = (data) => api.post('/users/', data)

// ── Portfolios ────────────────────────────────────────────────────────────────

export const getPortfoliosByUser = (username) =>
  api.get(`/portfolios/user/${username}`)
export const getPortfolio = (id) => api.get(`/portfolios/${id}`)
export const createPortfolio = (data) => api.post('/portfolios/', data)
export const deletePortfolio = (id) => api.delete(`/portfolios/${id}`)

// ── Trades ────────────────────────────────────────────────────────────────────

export const placeBuyOrder = (data) => api.post('/trades/buy', data)
export const placeSellOrder = (data) => api.post('/trades/sell', data)

// ── Transactions ──────────────────────────────────────────────────────────────

export const getPortfolioTransactions = (portfolioId) =>
  api.get(`/portfolios/${portfolioId}/transactions`)

// ── Securities ────────────────────────────────────────────────────────────────

export const getSecurity = (ticker) => api.get(`/securities/${ticker}`)
