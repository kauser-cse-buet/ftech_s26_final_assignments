import { useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { exchangeCodeForTokens } from '../services/auth'
import { useAuth } from '../context/AuthContext'

export default function CallbackPage() {
  const navigate = useNavigate()
  const { handleTokenReceived } = useAuth()
  const called = useRef(false)

  useEffect(() => {
    if (called.current) return
    called.current = true

    const params = new URLSearchParams(window.location.search)
    const code = params.get('code')
    const error = params.get('error')

    if (error) {
      console.error('Cognito error:', error, params.get('error_description'))
      navigate('/login')
      return
    }

    if (!code) {
      navigate('/login')
      return
    }

    exchangeCodeForTokens(code)
      .then((tokens) => {
        handleTokenReceived(tokens.id_token)
        // Full page reload so AuthProvider re-mounts and reads the token
        // from localStorage, bypassing React state timing issues.
        window.location.replace('/')
      })
      .catch((err) => {
        console.error('Token exchange failed:', err.message)
        navigate('/login')
      })
  }, [])

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <p>Completing sign-in…</p>
    </div>
  )
}
