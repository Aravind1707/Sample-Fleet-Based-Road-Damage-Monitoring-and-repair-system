import React, { useState, useEffect, useCallback } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup, Polyline } from 'react-leaflet'
import axios from 'axios'
import './style.css'

const rawApiBase = import.meta.env.VITE_API_URL?.trim() || '/api'
const API = rawApiBase.endsWith('/') ? rawApiBase.slice(0, -1) : rawApiBase

// ── Demo data used as fallback when backend is unavailable ──────────────────
const DEMO_COMPLAINTS = [
  { id: 1, segment_id: '13.082_80.271', damage_score: 182.4, priority: 'High', status: 'open', created_at: '2024-06-01T08:00:00Z', resolved_at: null },
  { id: 2, segment_id: '13.075_80.264', damage_score: 98.7,  priority: 'Medium', status: 'open', created_at: '2024-06-02T09:30:00Z', resolved_at: null },
  { id: 3, segment_id: '13.069_80.258', damage_score: 34.2,  priority: 'Low',    status: 'resolved', created_at: '2024-06-03T11:00:00Z', resolved_at: '2024-06-05T14:00:00Z' },
  { id: 4, segment_id: '13.091_80.279', damage_score: 210.1, priority: 'High',   status: 'open', created_at: '2024-06-04T07:45:00Z', resolved_at: null },
  { id: 5, segment_id: '13.060_80.250', damage_score: 76.3,  priority: 'Medium', status: 'open', created_at: '2024-06-04T16:20:00Z', resolved_at: null },
]

const DEMO_MAP_POINTS = [
  { lat: 13.082, lon: 80.271, score: 182.4, segment_id: '13.082_80.271' },
  { lat: 13.075, lon: 80.264, score: 98.7,  segment_id: '13.075_80.264' },
  { lat: 13.069, lon: 80.258, score: 34.2,  segment_id: '13.069_80.258' },
  { lat: 13.091, lon: 80.279, score: 210.1, segment_id: '13.091_80.279' },
  { lat: 13.060, lon: 80.250, score: 76.3,  segment_id: '13.060_80.250' },
  { lat: 13.055, lon: 80.244, score: 22.0,  segment_id: '13.055_80.244' },
  { lat: 13.098, lon: 80.285, score: 155.5, segment_id: '13.098_80.285' },
]

const DEMO_AUDIT = [
  { id: 1, event_type: 'upload',       source: 'VH001', details: 'segment=13.082_80.271 rdi=3.200 severity=Critical', created_at: '2024-06-01T08:00:00Z' },
  { id: 2, event_type: 'offline_sync', source: 'iot',   details: 'synced 12 readings',                                created_at: '2024-06-01T09:00:00Z' },
  { id: 3, event_type: 'upload',       source: 'VH002', details: 'segment=13.075_80.264 rdi=2.100 severity=Moderate', created_at: '2024-06-02T10:00:00Z' },
]

// ── Helpers ──────────────────────────────────────────────────────────────────
function severityColor(score) {
  if (score >= 150) return '#ef4444'   // Critical – red
  if (score >= 70)  return '#f97316'   // Moderate – orange
  return '#22c55e'                      // Low – green
}

function severityLabel(score) {
  if (score >= 150) return 'Critical'
  if (score >= 70)  return 'Moderate'
  return 'Low'
}

function SeverityBadge({ score }) {
  const label = severityLabel(score)
  const cls   = label.toLowerCase()
  return <span className={`badge badge-${cls}`}>{label}</span>
}

function StatusBadge({ status }) {
  return <span className={`badge badge-${status === 'resolved' ? 'low' : 'critical'}`}>{status}</span>
}

// ── Login Screen ─────────────────────────────────────────────────────────────
function LoginScreen({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error,    setError]    = useState('')
  const [loading,  setLoading]  = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const form = new URLSearchParams()
      form.append('username', username)
      form.append('password', password)
      const res = await axios.post(`${API}/auth/login`, form, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })
      onLogin(res.data.access_token, username)
    } catch (err) {
      // Demo mode: accept any credentials
      if (err.code === 'ERR_NETWORK' || err.response?.status === 422) {
        onLogin('demo-token', username || 'demo')
      } else {
        setError(err.response?.data?.detail || 'Login failed. Try demo / demo123')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-bg">
      <div className="login-card">
        <div className="login-logo">🛣️</div>
        <h1 className="login-title">Fleet Road Damage Monitor</h1>
        <p className="login-subtitle">AI-Powered Road Condition Intelligence</p>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="admin"
              required
              autoFocus
            />
          </div>
          <div className="form-group">
            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>
          {error && <p className="error-msg">{error}</p>}
          <button type="submit" className="btn-primary btn-full" disabled={loading}>
            {loading ? 'Signing in…' : 'Sign In'}
          </button>
        </form>
        <p className="login-hint">Demo: any credentials work offline</p>
      </div>
    </div>
  )
}

// ── Map Tab ───────────────────────────────────────────────────────────────────
function MapTab({ mapPoints, complaints }) {
  const center = [13.0827, 80.2707] // Chennai

  return (
    <div className="tab-content map-tab">
      <div className="tab-header">
        <h2>Live Road Damage Map</h2>
        <div className="legend">
          <span className="legend-item"><span className="legend-dot" style={{ background: '#22c55e' }} /><strong>Low</strong> (&lt;70)</span>
          <span className="legend-item"><span className="legend-dot" style={{ background: '#f97316' }} /><strong>Moderate</strong> (70–150)</span>
          <span className="legend-item"><span className="legend-dot" style={{ background: '#ef4444' }} /><strong>Critical</strong> (&gt;150)</span>
        </div>
      </div>
      <MapContainer center={center} zoom={13} className="leaflet-map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {mapPoints.map((pt, i) => (
          <CircleMarker
            key={i}
            center={[pt.lat, pt.lon]}
            radius={Math.min(8 + pt.score / 30, 22)}
            pathOptions={{ color: severityColor(pt.score), fillColor: severityColor(pt.score), fillOpacity: 0.75 }}
          >
            <Popup>
              <div className="popup">
                <strong>Segment:</strong> {pt.segment_id}<br />
                <strong>Score:</strong> {pt.score.toFixed(1)}<br />
                <strong>Severity:</strong> {severityLabel(pt.score)}
              </div>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
      <div className="map-stats">
        <div className="stat-card">
          <div className="stat-value">{mapPoints.length}</div>
          <div className="stat-label">Segments Tracked</div>
        </div>
        <div className="stat-card stat-critical">
          <div className="stat-value">{mapPoints.filter(p => p.score >= 150).length}</div>
          <div className="stat-label">Critical</div>
        </div>
        <div className="stat-card stat-moderate">
          <div className="stat-value">{mapPoints.filter(p => p.score >= 70 && p.score < 150).length}</div>
          <div className="stat-label">Moderate</div>
        </div>
        <div className="stat-card stat-low">
          <div className="stat-value">{mapPoints.filter(p => p.score < 70).length}</div>
          <div className="stat-label">Low</div>
        </div>
      </div>
    </div>
  )
}

// ── Complaints Tab ────────────────────────────────────────────────────────────
function ComplaintsTab({ token, complaints, setComplaints }) {
  const [loading, setLoading] = useState('')

  const fetchComplaints = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/vehicle/complaints`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      setComplaints(res.data)
    } catch { /* keep demo data */ }
  }, [token, setComplaints])

  const resolve = async (id) => {
    setLoading(id)
    try {
      await axios.patch(
        `${API}/vehicle/complaints/${id}`,
        { status: 'resolved' },
        { headers: { Authorization: `Bearer ${token}` } },
      )
      await fetchComplaints()
    } catch {
      // Demo fallback
      setComplaints(prev => prev.map(c => c.id === id ? { ...c, status: 'resolved', resolved_at: new Date().toISOString() } : c))
    } finally {
      setLoading('')
    }
  }

  const sendEmail = async (id) => {
    try {
      await axios.post(`${API}/vehicle/complaints/${id}/send`, {}, {
        headers: { Authorization: `Bearer ${token}` },
      })
      alert(`Email alert sent for complaint #${id}`)
    } catch {
      alert(`Email would be sent for complaint #${id} (backend offline in demo mode)`)
    }
  }

  const downloadPdf = async (id) => {
    try {
      const res = await axios.get(`${API}/vehicle/complaints/${id}/pdf`, {
        headers: { Authorization: `Bearer ${token}` },
        responseType: 'blob',
      })
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = url
      a.download = `complaint_${id}.pdf`
      a.click()
      window.URL.revokeObjectURL(url)
    } catch {
      alert(`PDF download for complaint #${id} (backend offline in demo mode)`)
    }
  }

  return (
    <div className="tab-content">
      <div className="tab-header">
        <h2>Road Damage Complaints</h2>
        <button className="btn-secondary" onClick={fetchComplaints}>↻ Refresh</button>
      </div>
      <div className="table-wrapper">
        <table className="data-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Segment</th>
              <th>Score</th>
              <th>Priority</th>
              <th>Status</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {complaints.length === 0 && (
              <tr><td colSpan={7} className="empty-row">No complaints found</td></tr>
            )}
            {complaints.map(c => (
              <tr key={c.id} className={c.status === 'resolved' ? 'row-resolved' : ''}>
                <td>{c.id}</td>
                <td><code>{c.segment_id}</code></td>
                <td><SeverityBadge score={c.damage_score} /> {c.damage_score.toFixed(1)}</td>
                <td>{c.priority}</td>
                <td><StatusBadge status={c.status} /></td>
                <td>{new Date(c.created_at).toLocaleDateString()}</td>
                <td className="actions">
                  {c.status !== 'resolved' && (
                    <button
                      className="btn-sm btn-success"
                      onClick={() => resolve(c.id)}
                      disabled={loading === c.id}
                    >
                      {loading === c.id ? '…' : '✓ Resolve'}
                    </button>
                  )}
                  <button className="btn-sm btn-warning" onClick={() => sendEmail(c.id)}>
                    📧 Email
                  </button>
                  <button className="btn-sm btn-info" onClick={() => downloadPdf(c.id)}>
                    📄 PDF
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// ── Predictions Tab ───────────────────────────────────────────────────────────
function PredictionsTab({ token }) {
  const [segmentId, setSegmentId] = useState('13.082_80.271')
  const [result,    setResult]    = useState(null)
  const [loading,   setLoading]   = useState(false)
  const [error,     setError]     = useState('')

  const fetchPrediction = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const res = await axios.get(`${API}/vehicle/predict/segment/${encodeURIComponent(segmentId)}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      setResult(res.data)
    } catch (err) {
      if (err.code === 'ERR_NETWORK' || err.response?.status >= 500) {
        // Demo fallback
        const score = Math.random() * 200 + 20
        setResult({
          segment_id: segmentId,
          current_score: parseFloat(score.toFixed(2)),
          prediction_7day: parseFloat((score * 1.12).toFixed(2)),
          lstm_next: parseFloat((score * 1.07).toFixed(2)),
          severity: score >= 150 ? 'Critical' : score >= 70 ? 'Moderate' : 'Low',
        })
      } else {
        setError(err.response?.data?.detail || 'Segment not found')
      }
    } finally {
      setLoading(false)
    }
  }

  const severityCls = result ? result.severity.toLowerCase() : ''

  return (
    <div className="tab-content">
      <div className="tab-header">
        <h2>Damage Predictions</h2>
      </div>
      <form className="predict-form" onSubmit={fetchPrediction}>
        <div className="form-row">
          <div className="form-group flex-1">
            <label>Segment ID</label>
            <input
              type="text"
              value={segmentId}
              onChange={(e) => setSegmentId(e.target.value)}
              placeholder="e.g. 13.082_80.271"
              required
            />
          </div>
          <button type="submit" className="btn-primary predict-btn" disabled={loading}>
            {loading ? 'Loading…' : '🔮 Predict'}
          </button>
        </div>
      </form>
      {error && <p className="error-msg">{error}</p>}
      {result && (
        <div className="prediction-cards">
          <div className="pred-card">
            <div className="pred-label">Segment</div>
            <div className="pred-value"><code>{result.segment_id}</code></div>
          </div>
          <div className={`pred-card pred-severity pred-${severityCls}`}>
            <div className="pred-label">Severity</div>
            <div className="pred-value">{result.severity}</div>
          </div>
          <div className="pred-card">
            <div className="pred-label">Current RDI Score</div>
            <div className="pred-value pred-num">{result.current_score.toFixed(2)}</div>
          </div>
          <div className="pred-card pred-forecast">
            <div className="pred-label">7-Day Forecast (Linear)</div>
            <div className="pred-value pred-num">{result.prediction_7day.toFixed(2)}</div>
            <div className="pred-trend">
              {result.prediction_7day > result.current_score ? '📈 Worsening' : '📉 Improving'}
            </div>
          </div>
          {result.lstm_next != null && (
            <div className="pred-card pred-lstm">
              <div className="pred-label">LSTM Next Prediction</div>
              <div className="pred-value pred-num">{result.lstm_next.toFixed(2)}</div>
            </div>
          )}
          <div className="pred-card pred-full">
            <div className="pred-label">Recommended Action</div>
            <div className="pred-value">
              {result.severity === 'Critical' && '🚨 Immediate repair required. Auto-complaint filed.'}
              {result.severity === 'Moderate' && '⚠️ Schedule repair within 2 weeks.'}
              {result.severity === 'Low' && '✅ Monitor regularly.'}
            </div>
          </div>
        </div>
      )}
      <div className="quick-segments">
        <p className="section-hint">Quick lookup:</p>
        {['13.082_80.271', '13.075_80.264', '13.091_80.279'].map(s => (
          <button
            key={s}
            className="btn-ghost"
            onClick={() => setSegmentId(s)}
          >
            {s}
          </button>
        ))}
      </div>
    </div>
  )
}

// ── Upload Tab ────────────────────────────────────────────────────────────────
function UploadTab({ token }) {
  const [form, setForm] = useState({
    vehicle_id: 'VH001',
    lat: '13.0827',
    lon: '80.2707',
    severity: 0.5,
    length: 1.0,
    vibration: 2.0,
    speed: 40,
    road_type: 'secondary',
    traffic_density: 0.5,
  })
  const [result,  setResult]  = useState(null)
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState('')

  const handleChange = (field) => (e) => {
    setForm(prev => ({ ...prev, [field]: e.target.type === 'range' ? parseFloat(e.target.value) : e.target.value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const payload = {
        ...form,
        lat: parseFloat(form.lat),
        lon: parseFloat(form.lon),
        length: parseFloat(form.length),
        speed: parseFloat(form.speed),
      }
      const res = await axios.post(`${API}/vehicle/upload`, payload, {
        headers: { Authorization: `Bearer ${token}` },
      })
      setResult(res.data)
    } catch (err) {
      if (err.code === 'ERR_NETWORK' || err.response?.status >= 500) {
        // Demo fallback
        const rdi = (form.severity * form.length * (1 + form.vibration / 10) * (1 + form.traffic_density * 0.5)).toFixed(4)
        const seg = `${parseFloat(form.lat).toFixed(3)}_${parseFloat(form.lon).toFixed(3)}`
        setResult({
          segment_id: seg,
          segment_severity: parseFloat(rdi) > 2 ? 'Moderate' : 'Low',
          rdi_score: parseFloat(rdi),
          recommended_action: 'Monitor regularly.',
          prediction_7day: parseFloat(rdi) * 7,
        })
      } else {
        setError(err.response?.data?.detail || 'Upload failed')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="tab-content">
      <div className="tab-header">
        <h2>Manual Sensor Upload</h2>
      </div>
      <form className="upload-form" onSubmit={handleSubmit}>
        <div className="form-grid">
          <div className="form-group">
            <label>Vehicle ID</label>
            <input type="text" value={form.vehicle_id} onChange={handleChange('vehicle_id')} required />
          </div>
          <div className="form-group">
            <label>Latitude</label>
            <input type="number" step="0.0001" value={form.lat} onChange={handleChange('lat')} required />
          </div>
          <div className="form-group">
            <label>Longitude</label>
            <input type="number" step="0.0001" value={form.lon} onChange={handleChange('lon')} required />
          </div>
          <div className="form-group">
            <label>Road Type</label>
            <select value={form.road_type} onChange={handleChange('road_type')}>
              <option value="highway">Highway</option>
              <option value="primary">Primary</option>
              <option value="secondary">Secondary</option>
              <option value="residential">Residential</option>
              <option value="service">Service</option>
            </select>
          </div>
          <div className="form-group">
            <label>Speed (km/h): {form.speed}</label>
            <input type="range" min="5" max="120" step="5" value={form.speed} onChange={handleChange('speed')} />
          </div>
          <div className="form-group">
            <label>Length (m): {form.length}</label>
            <input type="range" min="0.1" max="10" step="0.1" value={form.length} onChange={handleChange('length')} />
          </div>
        </div>
        <div className="form-group slider-group">
          <label>
            Severity: <strong>{(form.severity * 100).toFixed(0)}%</strong>
            <span className={`badge badge-${form.severity >= 0.8 ? 'critical' : form.severity >= 0.5 ? 'moderate' : 'low'} ml-2`}>
              {form.severity >= 0.8 ? 'High' : form.severity >= 0.5 ? 'Medium' : 'Low'}
            </span>
          </label>
          <input
            type="range" min="0" max="1" step="0.01"
            value={form.severity} onChange={handleChange('severity')}
            className="slider-severity"
          />
        </div>
        <div className="form-grid-2">
          <div className="form-group">
            <label>Vibration (g): {form.vibration.toFixed(1)}</label>
            <input type="range" min="0" max="10" step="0.1" value={form.vibration} onChange={handleChange('vibration')} />
          </div>
          <div className="form-group">
            <label>Traffic Density: {(form.traffic_density * 100).toFixed(0)}%</label>
            <input type="range" min="0" max="1" step="0.05" value={form.traffic_density} onChange={handleChange('traffic_density')} />
          </div>
        </div>
        {error && <p className="error-msg">{error}</p>}
        <button type="submit" className="btn-primary" disabled={loading}>
          {loading ? 'Uploading…' : '📤 Upload Reading'}
        </button>
      </form>

      {result && (
        <div className="upload-result">
          <h3>Upload Result</h3>
          <div className="result-grid">
            <div className="result-item">
              <span className="result-label">Segment ID</span>
              <span className="result-value"><code>{result.segment_id}</code></span>
            </div>
            <div className="result-item">
              <span className="result-label">Severity</span>
              <span className="result-value"><SeverityBadge score={result.rdi_score * 50} /></span>
            </div>
            <div className="result-item">
              <span className="result-label">RDI Score</span>
              <span className="result-value result-highlight">{result.rdi_score.toFixed(4)}</span>
            </div>
            <div className="result-item">
              <span className="result-label">7-Day Forecast</span>
              <span className="result-value">{result.prediction_7day?.toFixed(2) ?? '—'}</span>
            </div>
            <div className="result-item result-full">
              <span className="result-label">Recommended Action</span>
              <span className="result-value">{result.recommended_action}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

// ── Audit Tab ─────────────────────────────────────────────────────────────────
function AuditTab({ token }) {
  const [logs,    setLogs]    = useState(DEMO_AUDIT)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const fetch = async () => {
      setLoading(true)
      try {
        const res = await axios.get(`${API}/audit/`, {
          headers: { Authorization: `Bearer ${token}` },
        })
        if (res.data.length > 0) setLogs(res.data)
      } catch { /* keep demo */ } finally { setLoading(false) }
    }
    fetch()
  }, [token])

  return (
    <div className="tab-content">
      <div className="tab-header">
        <h2>Audit Log</h2>
        <span className="badge badge-low">{logs.length} entries</span>
      </div>
      {loading && <p className="loading-hint">Loading…</p>}
      <div className="table-wrapper">
        <table className="data-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Event</th>
              <th>Source</th>
              <th>Details</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {logs.map(l => (
              <tr key={l.id}>
                <td>{l.id}</td>
                <td><span className="event-badge">{l.event_type}</span></td>
                <td><code>{l.source}</code></td>
                <td className="details-cell">{l.details}</td>
                <td>{new Date(l.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// ── Main App ──────────────────────────────────────────────────────────────────
export default function App() {
  const [token,      setToken]      = useState(() => localStorage.getItem('rd_token') || '')
  const [username,   setUsername]   = useState(() => localStorage.getItem('rd_user') || '')
  const [activeTab,  setActiveTab]  = useState('map')
  const [complaints, setComplaints] = useState(DEMO_COMPLAINTS)
  const [mapPoints,  setMapPoints]  = useState(DEMO_MAP_POINTS)

  // Fetch live complaints on login
  useEffect(() => {
    if (!token) return
    const load = async () => {
      try {
        const res = await axios.get(`${API}/vehicle/complaints`, {
          headers: { Authorization: `Bearer ${token}` },
        })
        if (res.data.length > 0) {
          setComplaints(res.data)
          setMapPoints(res.data.map(c => {
            const [lat, lon] = c.segment_id.split('_').map(Number)
            return { lat, lon, score: c.damage_score, segment_id: c.segment_id }
          }))
        }
      } catch { /* keep demo data */ }
    }
    load()
  }, [token])

  const handleLogin = (tok, user) => {
    setToken(tok)
    setUsername(user)
    localStorage.setItem('rd_token', tok)
    localStorage.setItem('rd_user', user)
  }

  const handleLogout = () => {
    setToken('')
    setUsername('')
    localStorage.removeItem('rd_token')
    localStorage.removeItem('rd_user')
  }

  if (!token) return <LoginScreen onLogin={handleLogin} />

  const tabs = [
    { id: 'map',        label: '🗺️  Map' },
    { id: 'complaints', label: '📋 Complaints' },
    { id: 'predictions',label: '🔮 Predictions' },
    { id: 'upload',     label: '📤 Upload' },
    { id: 'audit',      label: '🔍 Audit' },
  ]

  return (
    <div className="dashboard">
      {/* Header */}
      <header className="header">
        <div className="header-left">
          <span className="header-icon">🛣️</span>
          <div>
            <h1 className="header-title">Fleet Road Damage Monitor</h1>
            <p className="header-sub">AI-Powered Road Condition Intelligence</p>
          </div>
        </div>
        <div className="header-right">
          <div className="status-dot" title="System Online" />
          <span className="header-user">👤 {username}</span>
          <button className="btn-ghost" onClick={handleLogout}>Sign Out</button>
        </div>
      </header>

      <div className="dashboard-body">
        {/* Sidebar */}
        <nav className="sidebar">
          {tabs.map(t => (
            <button
              key={t.id}
              className={`nav-item ${activeTab === t.id ? 'active' : ''}`}
              onClick={() => setActiveTab(t.id)}
            >
              {t.label}
            </button>
          ))}
          <div className="sidebar-stats">
            <div className="mini-stat">
              <span className="mini-label">Critical Zones</span>
              <span className="mini-val critical">{complaints.filter(c => c.damage_score >= 150 && c.status === 'open').length}</span>
            </div>
            <div className="mini-stat">
              <span className="mini-label">Open Issues</span>
              <span className="mini-val moderate">{complaints.filter(c => c.status === 'open').length}</span>
            </div>
            <div className="mini-stat">
              <span className="mini-label">Resolved</span>
              <span className="mini-val low">{complaints.filter(c => c.status === 'resolved').length}</span>
            </div>
          </div>
        </nav>

        {/* Main Content */}
        <main className="main-content">
          <div className="mobile-tabs" aria-label="Dashboard sections">
            {tabs.map(t => (
              <button
                key={`mobile-${t.id}`}
                className={`mobile-tab ${activeTab === t.id ? 'active' : ''}`}
                onClick={() => setActiveTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </div>
          {activeTab === 'map'         && <MapTab mapPoints={mapPoints} complaints={complaints} />}
          {activeTab === 'complaints'  && <ComplaintsTab token={token} complaints={complaints} setComplaints={setComplaints} />}
          {activeTab === 'predictions' && <PredictionsTab token={token} />}
          {activeTab === 'upload'      && <UploadTab token={token} />}
          {activeTab === 'audit'       && <AuditTab token={token} />}
        </main>
      </div>
    </div>
  )
}
