const COGNITO_DOMAIN = import.meta.env.VITE_COGNITO_DOMAIN
const CLIENT_ID = import.meta.env.VITE_COGNITO_CLIENT_ID
const CLIENT_SECRET = import.meta.env.VITE_COGNITO_CLIENT_SECRET
const REDIRECT_URI = import.meta.env.VITE_COGNITO_REDIRECT_URI
const LOGOUT_URI = import.meta.env.VITE_COGNITO_LOGOUT_URI
const SCOPE = 'email openid profile'

// ── PKCE helpers ──────────────────────────────────────────────────────────────

function randomBytes(length) {
  return crypto.getRandomValues(new Uint8Array(length))
}

function base64UrlEncode(bytes) {
  return btoa(String.fromCharCode(...bytes))
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=/g, '')
}

async function sha256(plain) {
  const encoder = new TextEncoder()
  const data = encoder.encode(plain)
  return crypto.subtle.digest('SHA-256', data)
}

async function generatePKCE() {
  const verifier = base64UrlEncode(randomBytes(32))
  const hash = await sha256(verifier)
  const challenge = base64UrlEncode(new Uint8Array(hash))
  return { verifier, challenge }
}

// ── Token storage ─────────────────────────────────────────────────────────────

const TOKEN_KEY = 'portfolio_id_token'
const REFRESH_KEY = 'portfolio_refresh_token'

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY)
}

function storeTokens({ id_token, refresh_token }) {
  localStorage.setItem(TOKEN_KEY, id_token)
  if (refresh_token) localStorage.setItem(REFRESH_KEY, refresh_token)
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_KEY)
  sessionStorage.removeItem('pkce_verifier')
}

// ── Login / Logout ────────────────────────────────────────────────────────────

export async function redirectToLogin() {
  const { verifier, challenge } = await generatePKCE()
  sessionStorage.setItem('pkce_verifier', verifier)

  const params = new URLSearchParams({
    response_type: 'code',
    client_id: CLIENT_ID,
    redirect_uri: REDIRECT_URI,
    scope: SCOPE,
    code_challenge: challenge,
    code_challenge_method: 'S256',
  })

  window.location.href = `${COGNITO_DOMAIN}/login?${params}`
}

export function redirectToLogout() {
  clearTokens()
  const params = new URLSearchParams({
    client_id: CLIENT_ID,
    logout_uri: LOGOUT_URI,
  })
  window.location.href = `${COGNITO_DOMAIN}/logout?${params}`
}

// ── Authorization code exchange ───────────────────────────────────────────────

export async function exchangeCodeForTokens(code) {
  const verifier = sessionStorage.getItem('pkce_verifier')
  if (!verifier) throw new Error('Missing PKCE verifier — cannot exchange code')

  const bodyParams = {
    grant_type: 'authorization_code',
    client_id: CLIENT_ID,
    redirect_uri: REDIRECT_URI,
    code,
    code_verifier: verifier,
  }
  if (CLIENT_SECRET) bodyParams.client_secret = CLIENT_SECRET
  const body = new URLSearchParams(bodyParams)

  const response = await fetch(`${COGNITO_DOMAIN}/oauth2/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: body.toString(),
  })

  if (!response.ok) {
    const err = await response.text()
    throw new Error(`Token exchange failed: ${err}`)
  }

  const tokens = await response.json()
  storeTokens(tokens)
  sessionStorage.removeItem('pkce_verifier')
  return tokens
}

// ── JWT decode (no verification — trust Cognito) ──────────────────────────────

export function decodeToken(token) {
  try {
    const payload = token.split('.')[1]
    // Add base64 padding that browsers require
    const base64 = payload.replace(/-/g, '+').replace(/_/g, '/')
    const padded = base64.padEnd(base64.length + (4 - base64.length % 4) % 4, '=')
    return JSON.parse(atob(padded))
  } catch {
    return null
  }
}

export function isTokenExpired(token) {
  const claims = decodeToken(token)
  if (!claims?.exp) return true
  return Date.now() / 1000 > claims.exp
}
