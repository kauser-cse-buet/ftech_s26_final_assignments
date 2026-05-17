import { useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { exchangeCodeForTokens, decodeToken } from '../services/auth'
import { useAuth } from '../context/AuthContext'
import { getUser, createUser } from '../services/api'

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
      .then(async (tokens) => {
        handleTokenReceived(tokens.id_token)

        // Auto-register the user in the backend on first login
        const claims = decodeToken(tokens.id_token)
        const username = claims['cognito:username'] || claims.sub
        try {
          await getUser(username)
        } catch (err) {
          if (err.response?.status === 404) {
            await createUser({
              username,
              firstname: claims.given_name || username,
              lastname: claims.family_name || username,
              balance: 10000,
            })
          }
        }

        navigate('/', { replace: true })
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
