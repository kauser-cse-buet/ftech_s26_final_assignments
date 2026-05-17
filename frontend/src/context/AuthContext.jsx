import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import {
  getStoredToken,
  isTokenExpired,
  decodeToken,
  clearTokens,
  redirectToLogin,
  redirectToLogout,
} from '../services/auth'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken())
  const [user, setUser] = useState(null)

  useEffect(() => {
    if (token && !isTokenExpired(token)) {
      const claims = decodeToken(token)
      setUser({
        username: claims['cognito:username'] || claims.sub,
        email: claims.email,
      })
    } else if (token) {
      clearTokens()
      setToken(null)
      setUser(null)
    }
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
      value={{ isAuthenticated, user, token, handleTokenReceived, logout }}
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
