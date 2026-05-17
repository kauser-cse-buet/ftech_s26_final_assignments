import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { getPortfolio, getPortfolioTransactions, placeBuyOrder, placeSellOrder } from '../services/api'
import NavBar from '../components/NavBar'

export default function PortfolioDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [portfolio, setPortfolio] = useState(null)
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('holdings')

  // Trade form state
  const [tradeType, setTradeType] = useState(null) // 'buy' | 'sell'
  const [sellTicker, setSellTicker] = useState('')
  const [tradeForm, setTradeForm] = useState({ ticker: '', quantity: '' })
  const [tradeMsg, setTradeMsg] = useState(null)
  const [tradeError, setTradeError] = useState(null)
  const [trading, setTrading] = useState(false)

  const load = () => {
    setLoading(true)
    setError(null)
    Promise.all([
      getPortfolio(id),
      getPortfolioTransactions(id),
    ])
      .then(([pRes, tRes]) => {
        setPortfolio(pRes.data)
        setTransactions(tRes.data)
      })
      .catch((err) => {
        if (err.response?.status === 404) navigate('/')
        else setError(err.response?.data?.error_msg || 'Failed to load portfolio')
      })
      .finally(() => setLoading(false))
  }

  useEffect(load, [id])

  const openBuy = () => {
    setTradeType('buy')
    setTradeForm({ ticker: '', quantity: '' })
    setTradeMsg(null)
    setTradeError(null)
  }

  const openSell = (ticker = '') => {
    setTradeType('sell')
    setSellTicker(ticker)
    setTradeForm({ ticker, quantity: '' })
    setTradeMsg(null)
    setTradeError(null)
  }

  const closeTrade = () => {
    setTradeType(null)
    setTradeMsg(null)
    setTradeError(null)
  }

  const handleTrade = async (e) => {
    e.preventDefault()
    setTrading(true)
    setTradeMsg(null)
    setTradeError(null)
    const payload = { portfolio_id: Number(id), ticker: tradeForm.ticker.toUpperCase(), quantity: Number(tradeForm.quantity) }
    try {
      if (tradeType === 'buy') {
        await placeBuyOrder(payload)
        setTradeMsg(`Bought ${payload.quantity} share(s) of ${payload.ticker}`)
      } else {
        await placeSellOrder(payload)
        setTradeMsg(`Sold ${payload.quantity} share(s) of ${payload.ticker}`)
      }
      load()
    } catch (err) {
      setTradeError(err.response?.data?.error_msg || 'Trade failed')
    } finally {
      setTrading(false)
    }
  }

  if (loading) return <><NavBar /><div style={styles.page}><p>Loading…</p></div></>
  if (error) return <><NavBar /><div style={styles.page}><div style={styles.errMsg}>{error}</div></div></>
  if (!portfolio) return null

  return (
    <>
      <NavBar />
      <div style={styles.page}>
        <div style={styles.breadcrumb}>
          <Link to="/" style={styles.link}>Portfolios</Link> / {portfolio.name}
        </div>

        <div style={styles.header}>
          <div>
            <h2 style={{ margin: 0 }}>{portfolio.name}</h2>
            <p style={{ color: '#555', margin: '0.3rem 0 0' }}>{portfolio.description}</p>
          </div>
          <div style={styles.actions}>
            <button style={styles.buyBtn} onClick={openBuy}>+ Buy</button>
          </div>
        </div>

        {/* Trade panel */}
        {tradeType && (
          <div style={styles.tradePanel}>
            <h3 style={{ marginTop: 0 }}>
              {tradeType === 'buy' ? 'Place Buy Order' : 'Place Sell Order'}
            </h3>
            {tradeMsg && <div style={styles.successMsg}>{tradeMsg}</div>}
            {tradeError && <div style={styles.errMsg}>{tradeError}</div>}
            <form onSubmit={handleTrade} style={styles.tradeForm}>
              <input
                style={styles.input}
                placeholder="Ticker (e.g. AAPL)"
                value={tradeForm.ticker}
                onChange={(e) => setTradeForm({ ...tradeForm, ticker: e.target.value })}
                required
                maxLength={10}
              />
              <input
                style={styles.input}
                type="number"
                placeholder="Quantity"
                value={tradeForm.quantity}
                onChange={(e) => setTradeForm({ ...tradeForm, quantity: e.target.value })}
                required
                min={1}
              />
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button style={tradeType === 'buy' ? styles.buyBtn : styles.sellBtn} type="submit" disabled={trading}>
                  {trading ? 'Processing…' : tradeType === 'buy' ? 'Buy' : 'Sell'}
                </button>
                <button style={styles.cancelBtn} type="button" onClick={closeTrade}>Cancel</button>
              </div>
            </form>
          </div>
        )}

        {/* Tabs */}
        <div style={styles.tabs}>
          <button style={activeTab === 'holdings' ? styles.activeTab : styles.tab} onClick={() => setActiveTab('holdings')}>Holdings</button>
          <button style={activeTab === 'transactions' ? styles.activeTab : styles.tab} onClick={() => setActiveTab('transactions')}>Transactions</button>
        </div>

        {/* Holdings tab */}
        {activeTab === 'holdings' && (
          <div>
            {portfolio.investments?.length === 0 && (
              <p style={{ color: '#888' }}>No holdings. Place a buy order to get started.</p>
            )}
            {portfolio.investments?.length > 0 && (
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th style={styles.th}>Ticker</th>
                    <th style={styles.th}>Quantity</th>
                    <th style={styles.th}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {portfolio.investments.map((inv) => (
                    <tr key={inv.ticker}>
                      <td style={styles.td}><strong>{inv.ticker}</strong></td>
                      <td style={styles.td}>{inv.quantity}</td>
                      <td style={styles.td}>
                        <button style={styles.sellSmBtn} onClick={() => openSell(inv.ticker)}>Sell</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}

        {/* Transactions tab */}
        {activeTab === 'transactions' && (
          <div>
            {transactions.length === 0 && <p style={{ color: '#888' }}>No transactions yet.</p>}
            {transactions.length > 0 && (
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th style={styles.th}>Date</th>
                    <th style={styles.th}>Ticker</th>
                    <th style={styles.th}>Type</th>
                    <th style={styles.th}>Qty</th>
                    <th style={styles.th}>Price</th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.map((t) => (
                    <tr key={t.transaction_id}>
                      <td style={styles.td}>{new Date(t.date_time).toLocaleString()}</td>
                      <td style={styles.td}><strong>{t.ticker}</strong></td>
                      <td style={styles.td}>
                        <span style={t.transaction_type === 'BUY' ? styles.buyBadge : styles.sellBadge}>
                          {t.transaction_type}
                        </span>
                      </td>
                      <td style={styles.td}>{t.quantity}</td>
                      <td style={styles.td}>${Number(t.price).toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </div>
    </>
  )
}

const styles = {
  page: { maxWidth: '900px', margin: '2rem auto', padding: '0 1rem' },
  breadcrumb: { marginBottom: '1rem', color: '#888', fontSize: '0.9rem' },
  link: { color: '#232f3e', textDecoration: 'none', fontWeight: 600 },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem' },
  actions: { display: 'flex', gap: '0.5rem' },
  buyBtn: { padding: '0.5rem 1rem', background: '#1a7f37', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 600 },
  sellBtn: { padding: '0.5rem 1rem', background: '#c0392b', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontWeight: 600 },
  sellSmBtn: { padding: '0.3rem 0.7rem', background: '#c0392b', color: '#fff', border: 'none', borderRadius: '4px', cursor: 'pointer', fontSize: '0.85rem' },
  cancelBtn: { padding: '0.5rem 1rem', background: '#eee', color: '#333', border: 'none', borderRadius: '4px', cursor: 'pointer' },
  tradePanel: { background: '#f9f9f9', border: '1px solid #ddd', borderRadius: '6px', padding: '1.25rem', marginBottom: '1.5rem' },
  tradeForm: { display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'flex-end' },
  input: { padding: '0.6rem', border: '1px solid #ccc', borderRadius: '4px', fontSize: '0.95rem', minWidth: '140px' },
  successMsg: { background: '#e6f4ea', border: '1px solid #b2dfb2', color: '#276827', padding: '0.5rem 0.75rem', borderRadius: '4px', marginBottom: '0.75rem', fontSize: '0.9rem' },
  errMsg: { background: '#fff0f0', border: '1px solid #f88', color: '#c00', padding: '0.5rem 0.75rem', borderRadius: '4px', marginBottom: '0.75rem', fontSize: '0.9rem' },
  tabs: { display: 'flex', borderBottom: '2px solid #e0e0e0', marginBottom: '1.25rem' },
  tab: { padding: '0.6rem 1.25rem', background: 'none', border: 'none', cursor: 'pointer', color: '#666', fontSize: '0.95rem' },
  activeTab: { padding: '0.6rem 1.25rem', background: 'none', border: 'none', borderBottom: '2px solid #232f3e', cursor: 'pointer', color: '#232f3e', fontWeight: 700, fontSize: '0.95rem', marginBottom: '-2px' },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: '0.9rem' },
  th: { textAlign: 'left', padding: '0.6rem 0.75rem', background: '#f5f5f5', borderBottom: '2px solid #ddd', fontWeight: 600 },
  td: { padding: '0.6rem 0.75rem', borderBottom: '1px solid #eee' },
  buyBadge: { background: '#e6f4ea', color: '#276827', padding: '0.15rem 0.5rem', borderRadius: '12px', fontSize: '0.8rem', fontWeight: 600 },
  sellBadge: { background: '#fdecea', color: '#c0392b', padding: '0.15rem 0.5rem', borderRadius: '12px', fontSize: '0.8rem', fontWeight: 600 },
}
