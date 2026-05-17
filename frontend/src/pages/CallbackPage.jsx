import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { exchangeCodeForTokens } from '../services/auth'
import { useAuth } from '../context/AuthContext'

export default function CallbackPage() {
  const navigate = useNavigate()
  const { handleTokenReceived } = useAuth()
  const called = useRef(false)
  const [errMsg, setErrMsg] = useState(null)

  useEffect(() => {
    if (called.current) return
    called.current = true

    const params = new URLSearchParams(window.location.search)
    const code = params.get('code')
    const error = params.get('error')

    if (error) {
      setErrMsg(`Cognito error: ${error} — ${params.get('error_description') || ''}`)
      return
    }

    if (!code) {
      navigate('/login')
      return
    }

    exchangeCodeForTokens(code)
      .then((tokens) => {
        if (!tokens.id_token) {
          setErrMsg('Sign-in succeeded but no id_token was returned. Check Cognito app client scopes (openid must be enabled).')
          return
        }
        handleTokenReceived(tokens.id_token)
        window.location.replace('/')
      })
      .catch((err) => {
        console.error('Token exchange failed:', err.message)
        setErrMsg(`Token exchange failed: ${err.message}`)
      })
  }, [])

  if (errMsg) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '1rem', padding: '2rem' }}>
        <p style={{ color: '#c00', background: '#fff0f0', border: '1px solid #f88', padding: '0.75rem 1rem', borderRadius: '6px', maxWidth: '500px', textAlign: 'center' }}>
          {errMsg}
        </p>
        <button
          onClick={() => navigate('/login')}
          style={{ padding: '0.5rem 1.25rem', background: '#232f3e', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
        >
          Back to Login
        </button>
      </div>
    )
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <p>Completing sign-in…</p>
    </div>
  )
}
