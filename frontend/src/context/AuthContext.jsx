import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import {
  getStoredToken,
  isTokenExpired,
  decodeToken,
  clearTokens,
  redirectToLogout,
} from '../services/auth'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken())
  const [user, setUser] = useState(null)
  const [authReady, setAuthReady] = useState(false)

  useEffect(() => {
    if (token && !isTokenExpired(token)) {
      const claims = decodeToken(token)
      if (claims) {
        setUser({
          username: claims['cognito:username'] || claims.sub,
          email: claims.email,
        })
      } else {
        // Token stored but not decodable — clear it
        clearTokens()
        setToken(null)
        setUser(null)
      }
    } else if (token) {
      // Token expired
      clearTokens()
      setToken(null)
      setUser(null)
    }
    setAuthReady(true)
  }, [token])

  const handleTokenReceived = useCallback((newToken) => {
    setToken(newToken)
  }, [])

  const logout = useCallback(() => {
    redirectToLogout()
  }, [])

  const isAuthenticated = !!token && !isTokenExpired(token)

  return (
    <AuthContext.Provider
      value={{ isAuthenticated, authReady, user, token, handleTokenReceived, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
