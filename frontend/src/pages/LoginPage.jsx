import { redirectToLogin } from '../services/auth'

export default function LoginPage() {
  return (
    <div style={styles.container}>
      <div style={styles.card}>
        <h1 style={styles.title}>Portfolio Manager</h1>
        <p style={styles.subtitle}>Manage your investment portfolios</p>
        <button style={styles.btn} onClick={redirectToLogin}>
          Sign in with AWS Cognito
        </button>
      </div>
    </div>
  )
}

const styles = {
  container: {
    minHeight: '100vh',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    background: '#f5f7fa',
  },
  card: {
    background: '#fff',
    padding: '2.5rem 3rem',
    borderRadius: '8px',
    boxShadow: '0 2px 12px rgba(0,0,0,0.1)',
    textAlign: 'center',
    maxWidth: '380px',
    width: '100%',
  },
  title: { margin: '0 0 0.5rem', fontSize: '1.8rem', color: '#1a1a2e' },
  subtitle: { color: '#666', marginBottom: '2rem' },
  btn: {
    width: '100%',
    padding: '0.75rem',
    background: '#232f3e',
    color: '#fff',
    border: 'none',
    borderRadius: '4px',
    fontSize: '1rem',
    cursor: 'pointer',
  },
}
