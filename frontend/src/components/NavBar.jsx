import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function NavBar() {
  const { user, logout } = useAuth()

  return (
    <nav style={styles.nav}>
      <Link to="/" style={styles.brand}>Portfolio Manager</Link>
      <div style={styles.right}>
        {user && <span style={styles.user}>{user.username}</span>}
        <button style={styles.logoutBtn} onClick={logout}>Sign out</button>
      </div>
    </nav>
  )
}

const styles = {
  nav: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: '0.75rem 1.5rem',
    background: '#232f3e',
    color: '#fff',
  },
  brand: { color: '#ff9900', fontWeight: 700, fontSize: '1.1rem', textDecoration: 'none' },
  right: { display: 'flex', alignItems: 'center', gap: '1rem' },
  user: { fontSize: '0.9rem', color: '#ccc' },
  logoutBtn: {
    padding: '0.35rem 0.85rem',
    background: 'transparent',
    border: '1px solid #ccc',
    color: '#fff',
    borderRadius: '4px',
    cursor: 'pointer',
    fontSize: '0.85rem',
  },
}
