import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { getUser, createUser, getPortfoliosByUser, createPortfolio, deletePortfolio } from '../services/api'
import NavBar from '../components/NavBar'

export default function PortfoliosPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [portfolios, setPortfolios] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ name: '', description: '' })
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState(null)

  const load = () => {
    if (!user) return
    setLoading(true)
    setError(null)

    const run = async () => {
      // Auto-register on first login — no-op on subsequent loads
      try {
        await getUser(user.username)
      } catch (err) {
        if (err.response?.status === 404) {
          await createUser({
            username: user.username,
            firstname: user.email?.split('@')[0] || user.username,
            lastname: user.username,
            balance: 10000,
          }).catch(() => {})  // ignore if a concurrent request already created it
        }
      }
      const res = await getPortfoliosByUser(user.username)
      setPortfolios(res.data)
    }

    run()
      .catch((err) => setError(err.response?.data?.error_msg || 'Failed to load portfolios'))
      .finally(() => setLoading(false))
  }

  useEffect(load, [user])

  const handleCreate = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setFormError(null)
    try {
      await createPortfolio({ name: form.name, description: form.description, username: user.username })
      setForm({ name: '', description: '' })
      setShowForm(false)
      load()
    } catch (err) {
      setFormError(err.response?.data?.error_msg || 'Failed to create portfolio')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (p) => {
    if (p.investments_count > 0) {
      alert(`Cannot delete "${p.name}" — it still has ${p.investments_count} holding(s). Sell all positions first.`)
      return
    }
    if (!window.confirm(`Delete portfolio "${p.name}"?`)) return
    try {
      await deletePortfolio(p.id)
      load()
    } catch (err) {
      alert(err.response?.data?.error_msg || 'Delete failed')
    }
  }

  return (
    <>
      <NavBar />
      <div style={styles.page}>
        <div style={styles.header}>
          <h2>My Portfolios</h2>
          <button style={styles.primaryBtn} onClick={() => setShowForm(!showForm)}>
            {showForm ? 'Cancel' : '+ New Portfolio'}
          </button>
        </div>

        {showForm && (
          <form onSubmit={handleCreate} style={styles.form}>
            <h3 style={{ marginTop: 0 }}>Create Portfolio</h3>
            {formError && <div style={styles.errMsg}>{formError}</div>}
            <input
              style={styles.input}
              placeholder="Portfolio name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              required
              maxLength={30}
            />
            <textarea
              style={{ ...styles.input, height: '80px', resize: 'vertical' }}
              placeholder="Description"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              required
              maxLength={500}
            />
            <button style={styles.primaryBtn} type="submit" disabled={submitting}>
              {submitting ? 'Creating…' : 'Create'}
            </button>
          </form>
        )}

        {loading && <p>Loading…</p>}
        {error && <div style={styles.errMsg}>{error}</div>}

        {!loading && !error && portfolios.length === 0 && (
          <p style={{ color: '#888' }}>No portfolios yet. Create one to get started.</p>
        )}

        <div style={styles.grid}>
          {portfolios.map((p) => (
            <div key={p.id} style={styles.card}>
              <div style={styles.cardBody} onClick={() => navigate(`/portfolios/${p.id}`)}>
                <h3 style={styles.cardTitle}>{p.name}</h3>
                <p style={styles.cardDesc}>{p.description}</p>
                <span style={styles.badge}>{p.investments_count} holding(s)</span>
              </div>
              <div style={styles.cardActions}>
                <button style={styles.viewBtn} onClick={() => navigate(`/portfolios/${p.id}`)}>
                  View
                </button>
                <button style={styles.deleteBtn} onClick={() => handleDelete(p)}>
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </>
  )
}

const styles = {
  page: { maxWidth: '900px', margin: '2rem auto', padding: '0 1rem' },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' },
  form: { background: '#f9f9f9', padding: '1.5rem', borderRadius: '6px', marginBottom: '1.5rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' },
  input: { padding: '0.6rem', border: '1px solid #ccc', borderRadius: '4px', fontSize: '0.95rem', width: '100%', boxSizing: 'border-box' },
  primaryBtn: { padding: '0.6rem 1.2rem', background: '#232f3e', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '0.95rem' },
  errMsg: { background: '#fff0f0', border: '1px solid #f88', color: '#c00', padding: '0.5rem 0.75rem', borderRadius: '4px', fontSize: '0.9rem' },
  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(260px, 1fr))', gap: '1rem' },
  card: { background: '#fff', border: '1px solid #e0e0e0', borderRadius: '6px', overflow: 'hidden', boxShadow: '0 1px 4px rgba(0,0,0,0.06)' },
  cardBody: { padding: '1rem', cursor: 'pointer' },
  cardTitle: { margin: '0 0 0.4rem', fontSize: '1.1rem' },
  cardDesc: { margin: '0 0 0.75rem', color: '#555', fontSize: '0.9rem' },
  badge: { background: '#eef', color: '#33a', padding: '0.2rem 0.6rem', borderRadius: '12px', fontSize: '0.8rem' },
  cardActions: { display: 'flex', borderTop: '1px solid #eee' },
  viewBtn: { flex: 1, padding: '0.6rem', background: 'transparent', border: 'none', cursor: 'pointer', color: '#232f3e', fontWeight: 600 },
  deleteBtn: { flex: 1, padding: '0.6rem', background: 'transparent', border: 'none', borderLeft: '1px solid #eee', cursor: 'pointer', color: '#c00' },
}
