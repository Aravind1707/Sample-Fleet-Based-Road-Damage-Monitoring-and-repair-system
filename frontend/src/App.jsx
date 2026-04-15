import React, { useState, useEffect, useCallback } from 'react'
import axios from 'axios'
import { MapContainer, TileLayer, Polyline, CircleMarker, Popup } from 'react-leaflet'

const API_BASE = '/api'

const api = axios.create({ baseURL: API_BASE })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export default function App() {
  const [token, setToken] = useState(localStorage.getItem('token') || '')
  const [loginForm, setLoginForm] = useState({ username: '', password: '' })
  const [loginError, setLoginError] = useState('')
  const [routes, setRoutes] = useState([])
  const [selectedRouteId, setSelectedRouteId] = useState(null)
  const [routePoints, setRoutePoints] = useState([])
  const [complaints, setComplaints] = useState([])
  const [segmentId, setSegmentId] = useState('')
  const [prediction, setPrediction] = useState(null)
  const [syncStatus, setSyncStatus] = useState('')
  const [loading, setLoading] = useState(false)

  const isLoggedIn = !!token

  const handleLogin = async (e) => {
    e.preventDefault()
    setLoginError('')
    try {
      const form = new URLSearchParams()
      form.append('username', loginForm.username)
      form.append('password', loginForm.password)
      const res = await axios.post(`${API_BASE}/auth/login`, form)
      const { access_token } = res.data
      localStorage.setItem('token', access_token)
      setToken(access_token)
    } catch (err) {
      setLoginError(err.response?.data?.detail || 'Login failed')
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    setToken('')
    setRoutes([])
    setComplaints([])
  }

  const fetchRoutes = useCallback(async () => {
    try {
      const res = await api.get('/vehicle/routes')
      setRoutes(res.data)
    } catch (_) {}
  }, [])

  const fetchRoutePoints = useCallback(async (id) => {
    try {
      // CORRECT URL: /vehicle/route/{id}/points
      const res = await api.get(`/vehicle/route/${id}/points`)
      setRoutePoints(res.data)
    } catch (_) {}
  }, [])

  const fetchComplaints = useCallback(async () => {
    try {
      const res = await api.get('/vehicle/complaints')
      setComplaints(res.data)
    } catch (_) {}
  }, [])

  const fetchPrediction = async () => {
    if (!segmentId) return
    try {
      // CORRECT URL: /vehicle/predict/segment/{segmentId}
      const res = await api.get(`/vehicle/predict/segment/${segmentId}`)
      setPrediction(res.data)
    } catch (err) {
      setPrediction({ error: err.response?.data?.detail || 'Not found' })
    }
  }

  const handleOfflineSync = async () => {
    setSyncStatus('')
    setLoading(true)
    try {
      // Offline sample payload MUST include damage_type field
      const payload = [
        {
          vehicle_id: 'offline-vehicle-1',
          lat: 12.9716,
          lon: 77.5946,
          timestamp: new Date().toISOString(),
          damage_score: 0.6,
          severity: 'Medium',
          damage_type: 'pothole',
          confidence: 0.8,
        },
      ]
      const res = await api.post('/vehicle/offline/sync', payload)
      setSyncStatus(`Synced ${res.data.synced} record(s)`)
    } catch (err) {
      setSyncStatus('Sync failed: ' + (err.response?.data?.detail || err.message))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isLoggedIn) {
      fetchRoutes()
      fetchComplaints()
    }
  }, [isLoggedIn, fetchRoutes, fetchComplaints])

  useEffect(() => {
    if (selectedRouteId) fetchRoutePoints(selectedRouteId)
  }, [selectedRouteId, fetchRoutePoints])

  if (!isLoggedIn) {
    return (
      <div className="app">
        <div className="header"><h1>🛣️ Road Damage Monitor</h1></div>
        <div className="main" style={{ justifyContent: 'center', alignItems: 'center' }}>
          <div className="card" style={{ width: 340 }}>
            <h2>Login</h2>
            <form onSubmit={handleLogin}>
              <input
                type="text"
                placeholder="Username"
                value={loginForm.username}
                onChange={(e) => setLoginForm({ ...loginForm, username: e.target.value })}
              />
              <input
                type="password"
                placeholder="Password"
                value={loginForm.password}
                onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })}
              />
              <button type="submit">Login</button>
              {loginError && <div className="error">{loginError}</div>}
            </form>
          </div>
        </div>
      </div>
    )
  }

  const polylinePositions = routePoints.map((p) => [p.lat, p.lon])
  const mapCenter = routePoints.length > 0 ? [routePoints[0].lat, routePoints[0].lon] : [12.9716, 77.5946]

  return (
    <div className="app">
      <div className="header">
        <h1>🛣️ Road Damage Monitor</h1>
        <button onClick={handleLogout} style={{ width: 'auto', padding: '0.4rem 1rem' }}>Logout</button>
      </div>
      <div className="main">
        <div className="sidebar">
          {/* Route List */}
          <div className="card">
            <h2>Routes</h2>
            <button onClick={fetchRoutes} style={{ marginBottom: '0.5rem' }}>Refresh</button>
            {routes.length === 0 && <div style={{ fontSize: '0.85rem', color: '#888' }}>No routes found</div>}
            {routes.map((r) => (
              <div
                key={r.id}
                className="route-item"
                style={{ cursor: 'pointer', fontWeight: selectedRouteId === r.id ? 700 : 400 }}
                onClick={() => setSelectedRouteId(r.id)}
              >
                <div>Route #{r.id} — {r.vehicle_id}</div>
                <div style={{ color: '#888', fontSize: '0.75rem' }}>{r.start_time?.slice(0, 16)}</div>
              </div>
            ))}
          </div>

          {/* Segment Prediction */}
          <div className="card">
            <h2>Segment Prediction</h2>
            <input
              type="number"
              placeholder="Segment ID"
              value={segmentId}
              onChange={(e) => setSegmentId(e.target.value)}
            />
            <button onClick={fetchPrediction}>Get Prediction</button>
            {prediction && !prediction.error && (
              <div className="prediction-box">
                <div><b>Score:</b> {prediction.predicted_score?.toFixed(4)}</div>
                <div><b>Severity:</b> {prediction.severity}</div>
                <div><b>Action:</b> {prediction.action}</div>
                <div><b>Growth Rate:</b> {prediction.growth_rate?.toFixed(6)}/day</div>
              </div>
            )}
            {prediction?.error && <div className="error">{prediction.error}</div>}
          </div>

          {/* Offline Sync */}
          <div className="card">
            <h2>Offline Sync</h2>
            <button onClick={handleOfflineSync} disabled={loading}>
              {loading ? 'Syncing...' : 'Sync Offline Data'}
            </button>
            {syncStatus && (
              <div className={syncStatus.startsWith('Sync failed') ? 'error' : 'success'}>
                {syncStatus}
              </div>
            )}
          </div>

          {/* Complaints */}
          <div className="card" style={{ maxHeight: 280, overflowY: 'auto' }}>
            <h2>Complaints</h2>
            <button onClick={fetchComplaints}>Refresh</button>
            {complaints.length === 0 && <div style={{ fontSize: '0.85rem', color: '#888' }}>No complaints</div>}
            {complaints.map((c) => (
              <div key={c.id} className="complaint-item">
                <span className={`badge badge-${c.severity?.toLowerCase() === 'critical' ? 'critical' : c.severity?.toLowerCase() === 'high' ? 'high' : 'low'}`}>
                  {c.severity}
                </span>{' '}
                #{c.id} — {c.damage_type} — {c.status}
              </div>
            ))}
          </div>
        </div>

        {/* Map */}
        <div className="map-container">
          <MapContainer center={mapCenter} zoom={13} style={{ height: '100%', width: '100%' }}>
            <TileLayer
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            />
            {polylinePositions.length > 1 && (
              <Polyline positions={polylinePositions} color="#1a73e8" weight={4} />
            )}
            {routePoints.map((p, i) => (
              <CircleMarker key={i} center={[p.lat, p.lon]} radius={5} color="#d32f2f">
                <Popup>
                  Pt {p.sequence}<br />
                  {p.lat.toFixed(5)}, {p.lon.toFixed(5)}<br />
                  {p.timestamp?.slice(0, 16)}
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>
      </div>
    </div>
  )
}
