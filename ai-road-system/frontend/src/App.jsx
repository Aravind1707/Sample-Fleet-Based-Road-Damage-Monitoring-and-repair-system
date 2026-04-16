import React, { useState, useEffect, useCallback, useMemo } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup, Polyline, Marker, useMap } from 'react-leaflet'
import L from 'leaflet'
import axios from 'axios'
import './style.css'

const rawApiBase = import.meta.env.VITE_API_URL?.trim() || '/api'
const API = rawApiBase.endsWith('/') ? rawApiBase.slice(0, -1) : rawApiBase

function getRoleFromToken(token) {
  if (!token) return ''
  try {
    const payload = JSON.parse(atob(token.split('.')[1]))
    return payload?.role || ''
  } catch {
    return ''
  }
}

function isInvalidTokenError(err) {
  const status = err?.response?.status
  const detail = String(err?.response?.data?.detail || '').toLowerCase()
  if (status !== 401) return false
  return detail.includes('invalid token') || detail.includes('could not validate credentials') || detail.includes('token')
}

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

const DEMO_DAMAGE_POINTS = [
  { id: 1, vehicle_id: 'VH001', segment_id: '13.082_80.271', road_name: 'Anna Salai', area: 'Anna Salai', city: 'Chennai', lat: 13.082, lon: 80.271, score: 182.4, severity: 'Critical', complaint_status: 'open' },
  { id: 2, vehicle_id: 'VH002', segment_id: '13.075_80.264', road_name: 'Anna Salai', area: 'T. Nagar', city: 'Chennai', lat: 13.075, lon: 80.264, score: 98.7, severity: 'Moderate', complaint_status: 'open' },
  { id: 3, vehicle_id: 'VH003', segment_id: '13.069_80.258', road_name: 'Cathedral Road', area: 'Mylapore', city: 'Chennai', lat: 13.069, lon: 80.258, score: 34.2, severity: 'Low', complaint_status: 'resolved' },
  { id: 4, vehicle_id: 'VH004', segment_id: '13.091_80.279', road_name: 'Poonamallee High Road', area: 'Kilpauk', city: 'Chennai', lat: 13.091, lon: 80.279, score: 210.1, severity: 'Critical', complaint_status: 'open' },
  { id: 5, vehicle_id: 'VH005', segment_id: '13.060_80.250', road_name: 'Mount Road', area: 'Saidapet', city: 'Chennai', lat: 13.060, lon: 80.250, score: 76.3, severity: 'Moderate', complaint_status: 'open' },
  { id: 6, vehicle_id: 'VH006', segment_id: '13.055_80.244', road_name: 'Old Mahabalipuram Road', area: 'Sholinganallur', city: 'Chennai', lat: 13.055, lon: 80.244, score: 22.0, severity: 'Low', complaint_status: null },
  { id: 7, vehicle_id: 'VH007', segment_id: '13.098_80.285', road_name: 'Velachery Main Road', area: 'Velachery', city: 'Chennai', lat: 13.098, lon: 80.285, score: 155.5, severity: 'Critical', complaint_status: 'open' },
]

function buildRoadOverlaysFromDamagePoints(points) {
  const grouped = new Map()
  const source = points?.length ? points : DEMO_DAMAGE_POINTS
  source
    .slice()
    .sort((a, b) => new Date(a.timestamp || 0).getTime() - new Date(b.timestamp || 0).getTime())
    .forEach((point, index) => {
    const roadName = point.road_name || `Road ${index + 1}`
    if (!grouped.has(roadName)) {
      grouped.set(roadName, { road_name: roadName, score: 0, points: [] })
    }
    const entry = grouped.get(roadName)
    entry.score = Math.max(entry.score, Number(point.score || 0))
    entry.points.push([point.lat, point.lon])
    })
  return Array.from(grouped.values())
    .filter((road) => road.points.length >= 2)
    .map((road) => ({
      ...road,
      severity: severityLabel(road.score),
    }))
    .sort((a, b) => b.score - a.score)
}

function buildHeatPointsFromDamagePoints(points) {
  const source = points?.length ? points : DEMO_DAMAGE_POINTS
  return source.map((point) => ({
    ...point,
    severity: point.severity || severityLabel(point.score),
  }))
}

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

function formatIST(value) {
  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'medium',
    hour12: true,
    timeZone: 'Asia/Kolkata',
  }).format(new Date(value))
}

const searchPinIcon = L.divIcon({
  className: 'search-pin-icon',
  html: '📍',
  iconSize: [24, 24],
  iconAnchor: [12, 24],
})

function SearchFocusPin({ target }) {
  const map = useMap()

  useEffect(() => {
    if (target) {
      map.flyTo([target.lat, target.lon], target.zoom || 17, { duration: 0.9 })
    }
  }, [target, map])

  if (!target) return null

  return (
    <Marker position={[target.lat, target.lon]} icon={searchPinIcon}>
      <Popup>
        <div className="popup">
          <strong>{target.title || 'Selected Location'}</strong><br />
          {target.subtitle && <>{target.subtitle}<br /></>}
          <strong>Lat/Lon:</strong> {target.lat.toFixed(5)}, {target.lon.toFixed(5)}
        </div>
      </Popup>
    </Marker>
  )
}

function HeatMapLayer({ points }) {
  const map = useMap()

  useEffect(() => {
    if (!map || !Array.isArray(points) || points.length === 0) return undefined

    let isActive = true
    let heatLayer = null

    const weightedPoints = points
      .map((pt) => {
        const score = Number(pt.score || 0)
        const baseIntensity = Math.max(0, Math.min(1, score / 220))
        const complaintBoost = pt.complaint_status === 'open' ? 0.2 : pt.complaint_status === 'resolved' ? 0.05 : 0
        const intensity = Math.min(1, baseIntensity + complaintBoost)
        return [Number(pt.lat), Number(pt.lon), intensity]
      })
      .filter(([lat, lon, intensity]) => Number.isFinite(lat) && Number.isFinite(lon) && Number.isFinite(intensity))

    if (weightedPoints.length === 0) return undefined

    const ensureHeatPlugin = async () => {
      if (typeof L.heatLayer === 'function') return true

      const existing = document.querySelector('script[data-leaflet-heat="1"]')
      if (existing) {
        await new Promise((resolve, reject) => {
          if (typeof L.heatLayer === 'function') {
            resolve()
            return
          }
          existing.addEventListener('load', resolve, { once: true })
          existing.addEventListener('error', reject, { once: true })
        })
        return typeof L.heatLayer === 'function'
      }

      await new Promise((resolve, reject) => {
        const script = document.createElement('script')
        script.src = 'https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js'
        script.async = true
        script.defer = true
        script.dataset.leafletHeat = '1'
        script.onload = resolve
        script.onerror = reject
        document.head.appendChild(script)
      })

      return typeof L.heatLayer === 'function'
    }

    const renderHeat = async () => {
      try {
        const ready = await ensureHeatPlugin()
        if (!ready || !isActive) return

        heatLayer = L.heatLayer(weightedPoints, {
          radius: 28,
          blur: 22,
          maxZoom: 18,
          minOpacity: 0.35,
          gradient: {
            0.2: '#22c55e',
            0.5: '#f97316',
            0.8: '#ef4444',
            1.0: '#b91c1c',
          },
        })

        heatLayer.addTo(map)
      } catch {}
    }

    renderHeat()

    return () => {
      isActive = false
      if (heatLayer) {
        map.removeLayer(heatLayer)
      }
    }
  }, [map, points])

  return null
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
      if (err.code === 'ERR_NETWORK') {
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
function MapTab({ token, mapPoints, roadOverlays }) {
  const center = [13.0827, 80.2707] // Chennai
  const hasRoadOverlay = roadOverlays.length > 0
  const [mapView, setMapView] = useState('road')
  const showRoadView = mapView === 'road' && hasRoadOverlay
  const showHeatView = mapView === 'heat'
  const showSegmentView = mapView === 'segments' || (!showRoadView && !showHeatView)
  const scoreSource = (showRoadView ? roadOverlays : mapPoints).map(p => p.score)
  const [coordForm, setCoordForm] = useState({ lat: '13.0827', lon: '80.2707' })
  const [coordResult, setCoordResult] = useState(null)
  const [searchError, setSearchError] = useState('')
  const [searchLoading, setSearchLoading] = useState(false)
  const [searchTarget, setSearchTarget] = useState(null)
  const [selectedRoadName, setSelectedRoadName] = useState('')

  const roadDamageSegments = useMemo(() => {
    const byRoad = new Map()

    mapPoints.forEach((point) => {
      const roadName = (point.road_name || '').trim()
      const lat = Number(point.lat)
      const lon = Number(point.lon)
      if (!roadName || !Number.isFinite(lat) || !Number.isFinite(lon)) return

      if (!byRoad.has(roadName)) byRoad.set(roadName, [])
      byRoad.get(roadName).push({
        lat,
        lon,
        score: Number(point.score || 0),
        ts: new Date(point.timestamp || 0).getTime(),
      })
    })

    const segments = new Map()

    roadOverlays.forEach((road) => {
      const roadName = (road.road_name || '').trim()
      if (!roadName) return

      const ranked = (byRoad.get(roadName) || [])
        .slice()
        .sort((a, b) => {
          if (a.ts && b.ts && a.ts !== b.ts) return a.ts - b.ts
          if (a.lat !== b.lat) return a.lat - b.lat
          return a.lon - b.lon
        })

      if (ranked.length >= 2) {
        const items = []
        for (let index = 0; index < ranked.length - 1; index += 1) {
          const current = ranked[index]
          const next = ranked[index + 1]
          items.push({
            key: `${roadName}-${index}`,
            positions: [[current.lat, current.lon], [next.lat, next.lon]],
            score: Number(((current.score + next.score) / 2).toFixed(2)),
          })
        }
        segments.set(roadName, items)
        return
      }

      const fallbackPoints = (road.points || [])
        .map((pair) => [Number(pair?.[0]), Number(pair?.[1])])
        .filter(([lat, lon]) => Number.isFinite(lat) && Number.isFinite(lon))

      if (fallbackPoints.length >= 2) {
        const items = []
        for (let index = 0; index < fallbackPoints.length - 1; index += 1) {
          items.push({
            key: `${roadName}-fallback-${index}`,
            positions: [fallbackPoints[index], fallbackPoints[index + 1]],
            score: Number(road.score || 0),
          })
        }
        segments.set(roadName, items)
      }
    })

    return segments
  }, [mapPoints, roadOverlays])

  useEffect(() => {
    if (!hasRoadOverlay && mapView === 'road') {
      setMapView('segments')
    }
  }, [hasRoadOverlay, mapView])

  const lookupByCoords = async (e) => {
    e.preventDefault()
    setSearchError('')
    setSearchLoading(true)
    setCoordResult(null)
    try {
      const lat = parseFloat(coordForm.lat)
      const lon = parseFloat(coordForm.lon)
      const res = await axios.get(`${API}/vehicle/roads/lookup`, {
        params: { lat, lon },
        headers: { Authorization: `Bearer ${token}` },
      })
      setCoordResult(res.data)
      setSelectedRoadName(res.data.road_name || '')
      setSearchTarget({
        lat: res.data.lat,
        lon: res.data.lon,
        title: res.data.road_name,
        subtitle: `${res.data.area}, ${res.data.city}`,
        zoom: 18,
      })
    } catch (err) {
      setSearchError(err.response?.data?.detail || 'Failed to lookup road by coordinates')
    } finally {
      setSearchLoading(false)
    }
  }

  return (
    <div className="tab-content map-tab">
      <div className="tab-header">
        <h2>Live Road Damage Map</h2>
        <div className="view-toggle" role="group" aria-label="Map view mode">
          <button
            type="button"
            className={`btn-sm ${showRoadView ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setMapView('road')}
            disabled={!hasRoadOverlay}
            title={hasRoadOverlay ? 'Show road-level colored lines' : 'Road View needs at least 2 points on a road'}
          >
            Road View
          </button>
          <button
            type="button"
            className={`btn-sm ${showSegmentView ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setMapView('segments')}
          >
            Segment Points
          </button>
          <button
            type="button"
            className={`btn-sm ${showHeatView ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => setMapView('heat')}
          >
            Heat Map
          </button>
        </div>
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
        {showRoadView && roadOverlays.map((road) => {
          const isSelected = selectedRoadName && road.road_name?.toLowerCase() === selectedRoadName.toLowerCase()
          const segmentItems = roadDamageSegments.get(road.road_name) || []
          return (
            <React.Fragment key={road.road_name}>
              <Polyline
                positions={road.points}
                pathOptions={{
                  color: '#111827',
                  weight: isSelected ? 16 : 13,
                  opacity: isSelected ? 0.58 : 0.4,
                  lineCap: 'round',
                }}
              />
              <Polyline
                positions={road.points}
                pathOptions={{
                  color: isSelected ? '#1d4ed8' : '#2563eb',
                  weight: isSelected ? 12 : 9,
                  opacity: 0.95,
                  lineCap: 'round',
                }}
              >
                <Popup>
                  <div className="popup">
                    <strong>Road:</strong> {road.road_name}<br />
                    <strong>Score:</strong> {road.score.toFixed(1)}<br />
                    <strong>Severity:</strong> {road.severity}
                  </div>
                </Popup>
              </Polyline>
              {segmentItems.map((segment) => (
                <Polyline
                  key={segment.key}
                  positions={segment.positions}
                  pathOptions={{
                    color: severityColor(segment.score),
                    weight: isSelected ? 8 : 7,
                    opacity: 0.96,
                    lineCap: 'round',
                  }}
                >
                  <Popup>
                    <div className="popup">
                      <strong>Road:</strong> {road.road_name}<br />
                      <strong>Segment score:</strong> {segment.score.toFixed(1)}<br />
                      <strong>Severity:</strong> {severityLabel(segment.score)}
                    </div>
                  </Popup>
                </Polyline>
              ))}
            </React.Fragment>
          )
        })}
        {showSegmentView && mapPoints.map((pt, i) => (
          <CircleMarker
            key={i}
            center={[pt.lat, pt.lon]}
            radius={Math.min(8 + pt.score / 30, 22)}
            pathOptions={{ color: severityColor(pt.score), fillColor: severityColor(pt.score), fillOpacity: 0.75 }}
          >
            <Popup>
              <div className="popup">
                <strong>Segment:</strong> {pt.segment_id}<br />
                {pt.road_name && <><strong>Road:</strong> {pt.road_name}<br /></>}
                <strong>Score:</strong> {pt.score.toFixed(1)}<br />
                <strong>Severity:</strong> {severityLabel(pt.score)}
                {pt.complaint_status && <><br /><strong>Complaint:</strong> {pt.complaint_status}</>}
              </div>
            </Popup>
          </CircleMarker>
        ))}
        {showHeatView && mapPoints.map((pt, i) => (
          <CircleMarker
            key={`heat-detail-${i}`}
            center={[pt.lat, pt.lon]}
            radius={4}
            pathOptions={{
              color: '#111827',
              fillColor: severityColor(pt.score),
              fillOpacity: 0.8,
              weight: 1,
            }}
          >
            <Popup>
              <div className="popup">
                <strong>Damage Hotspot</strong><br />
                <strong>Segment:</strong> {pt.segment_id}<br />
                {pt.road_name && <><strong>Road:</strong> {pt.road_name}<br /></>}
                <strong>Score:</strong> {pt.score.toFixed(1)}<br />
                <strong>Severity:</strong> {severityLabel(pt.score)}
                {pt.complaint_status && <><br /><strong>Complaint:</strong> {pt.complaint_status}</>}
              </div>
            </Popup>
          </CircleMarker>
        ))}
        {showHeatView && <HeatMapLayer points={mapPoints} />}
        <SearchFocusPin target={searchTarget} />
      </MapContainer>

      <div className="map-search-grid">
        <form className="map-search-card" onSubmit={lookupByCoords}>
          <h3>Lat/Lon → Road</h3>
          <div className="form-grid-2">
            <div className="form-group">
              <label>Latitude</label>
              <input
                type="number"
                step="0.0001"
                value={coordForm.lat}
                onChange={(e) => setCoordForm(prev => ({ ...prev, lat: e.target.value }))}
                required
              />
            </div>
            <div className="form-group">
              <label>Longitude</label>
              <input
                type="number"
                step="0.0001"
                value={coordForm.lon}
                onChange={(e) => setCoordForm(prev => ({ ...prev, lon: e.target.value }))}
                required
              />
            </div>
          </div>
          <button className="btn-secondary" type="submit" disabled={searchLoading}>Find Road</button>
          {coordResult && (
            <div className="map-search-result">
              <p><strong>Road:</strong> {coordResult.road_name}</p>
              <p><strong>Area:</strong> {coordResult.area}</p>
              <p><strong>City:</strong> {coordResult.city}</p>
              {coordResult.severity && <p><strong>Severity:</strong> {coordResult.severity}</p>}
            </div>
          )}
        </form>
      </div>
      {searchError && <p className="error-msg">{searchError}</p>}

      <div className="map-stats">
        <div className="stat-card">
          <div className="stat-value">{showRoadView ? roadOverlays.length : mapPoints.length}</div>
          <div className="stat-label">{showRoadView ? 'Roads Tracked' : showHeatView ? 'Hotspots' : 'Segments Tracked'}</div>
        </div>
        <div className="stat-card stat-critical">
          <div className="stat-value">{scoreSource.filter(score => score >= 150).length}</div>
          <div className="stat-label">Critical</div>
        </div>
        <div className="stat-card stat-moderate">
          <div className="stat-value">{scoreSource.filter(score => score >= 70 && score < 150).length}</div>
          <div className="stat-label">Moderate</div>
        </div>
        <div className="stat-card stat-low">
          <div className="stat-value">{scoreSource.filter(score => score < 70).length}</div>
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
function PredictionsTab({ token, knownSegments, latestSegmentId }) {
  const defaultSegment = knownSegments[0] || '13.082_80.271'
  const [segmentId, setSegmentId] = useState(defaultSegment)
  const [result,    setResult]    = useState(null)
  const [loading,   setLoading]   = useState(false)
  const [error,     setError]     = useState('')

  useEffect(() => {
    if (!segmentId && defaultSegment) {
      setSegmentId(defaultSegment)
    }
  }, [defaultSegment, segmentId])

  const fetchPrediction = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const cleanSegmentId = segmentId.trim()
      const res = await axios.get(`${API}/vehicle/predict/segment/${encodeURIComponent(cleanSegmentId)}`, {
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
      } else if (err.response?.status === 404) {
        setError('Segment not found. Upload a reading first, then use that segment ID here.')
      } else {
        setError(err.response?.data?.detail || 'Prediction failed')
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
          {latestSegmentId && (
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setSegmentId(latestSegmentId)}
            >
              Use Latest Upload
            </button>
          )}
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
        {(knownSegments.length > 0 ? knownSegments.slice(0, 6) : ['13.082_80.271', '13.075_80.264', '13.091_80.279']).map(s => (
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
function UploadTab({ token, onUploaded, onAuthExpired }) {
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
        severity: parseFloat(form.severity),
        length: parseFloat(form.length),
        vibration: parseFloat(form.vibration),
        speed: parseFloat(form.speed),
        traffic_density: parseFloat(form.traffic_density),
      }
      const res = await axios.post(`${API}/vehicle/upload`, payload, {
        headers: { Authorization: `Bearer ${token}` },
      })
      setResult(res.data)
      if (onUploaded) onUploaded(res.data.segment_id)
    } catch (err) {
      if (isInvalidTokenError(err)) {
        setError('Session expired or invalid token. Please sign in again.')
        if (onAuthExpired) onAuthExpired()
      } else if (err.response?.status === 401) {
        setError('Unauthorized. Please sign in again.')
        if (onAuthExpired) onAuthExpired()
      } else
      if (err.code === 'ERR_NETWORK' || err.response?.status >= 500) {
        // Demo fallback
        const normalizedSeverity = form.severity <= 1 ? form.severity * 100 : form.severity
        const rdi = (normalizedSeverity * form.length * (1 + form.vibration / 10) * (1 + form.traffic_density * 0.5)).toFixed(4)
        const seg = `${parseFloat(form.lat).toFixed(3)}_${parseFloat(form.lon).toFixed(3)}`
        const rdiValue = parseFloat(rdi)
        setResult({
          segment_id: seg,
          segment_severity: rdiValue >= 150 ? 'Critical' : rdiValue >= 70 ? 'Moderate' : 'Low',
          rdi_score: rdiValue,
          recommended_action: rdiValue >= 150 ? 'Immediate repair required. Auto-complaint filed.' : rdiValue >= 70 ? 'Schedule repair within 2 weeks.' : 'Monitor regularly.',
          prediction_7day: rdiValue * 7,
        })
        if (onUploaded) onUploaded(seg)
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
              <span className="result-value">{result.segment_severity || <SeverityBadge score={result.rdi_score * 50} />}</span>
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
function AuditTab({ token, userRole, onAuthExpired }) {
  const [logs,    setLogs]    = useState(DEMO_AUDIT)
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState('')

  const fetchAudit = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await axios.get(`${API}/audit/`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      setLogs(res.data)
    } catch (err) {
      if (isInvalidTokenError(err) || err.response?.status === 401) {
        setError('Session expired or invalid token. Please sign in again.')
        if (onAuthExpired) onAuthExpired()
      } else if (err.response?.status === 403) {
        setError('Audit access is allowed only for admin role.')
      } else if (err.code === 'ERR_NETWORK' || err.response?.status >= 500) {
        setError('Audit service unavailable. Showing demo logs.')
      } else {
        setError(err.response?.data?.detail || 'Failed to load audit logs.')
      }
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    fetchAudit()
  }, [fetchAudit])

  useEffect(() => {
    const timer = setInterval(() => {
      fetchAudit()
    }, 30000)
    return () => clearInterval(timer)
  }, [fetchAudit])

  return (
    <div className="tab-content">
      <div className="tab-header">
        <h2>Audit Log</h2>
        <span className="badge badge-low">{logs.length} entries</span>
        <button className="btn-secondary" onClick={fetchAudit} disabled={loading}>↻ Refresh</button>
      </div>
      {userRole && userRole !== 'admin' && <p className="loading-hint">Current role: {userRole}. Admin role is required for live audit data.</p>}
      {loading && <p className="loading-hint">Loading…</p>}
      {error && <p className="error-msg">{error}</p>}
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
                <td>{formatIST(l.created_at)}</td>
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
  const [userRole,   setUserRole]   = useState(() => getRoleFromToken(localStorage.getItem('rd_token') || ''))
  const [activeTab,  setActiveTab]  = useState('map')
  const [complaints, setComplaints] = useState(DEMO_COMPLAINTS)
  const [mapPoints,  setMapPoints]  = useState(DEMO_DAMAGE_POINTS)
  const [roadOverlays, setRoadOverlays] = useState(buildRoadOverlaysFromDamagePoints(DEMO_DAMAGE_POINTS))
  const [latestSegmentId, setLatestSegmentId] = useState('')

  const knownSegments = Array.from(new Set([
    ...mapPoints.map((p) => p.segment_id),
    ...complaints.map((c) => c.segment_id),
  ].filter(Boolean)))

  const handleLogout = () => {
    setToken('')
    setUsername('')
    setUserRole('')
    localStorage.removeItem('rd_token')
    localStorage.removeItem('rd_user')
  }

  const loadDashboardData = useCallback(async () => {
    if (!token) return
    const [complaintsRes, roadsRes, damageRes] = await Promise.allSettled([
      axios.get(`${API}/vehicle/complaints`, { headers: { Authorization: `Bearer ${token}` } }),
      axios.get(`${API}/vehicle/roads/overlay`, { headers: { Authorization: `Bearer ${token}` } }),
      axios.get(`${API}/vehicle/damage-points`, { headers: { Authorization: `Bearer ${token}` } }),
    ])

    const authFailed = [complaintsRes, roadsRes, damageRes].some(
      (result) => result.status === 'rejected' && isInvalidTokenError(result.reason),
    )
    if (authFailed) {
      handleLogout()
      return
    }

    const complaintData = complaintsRes.status === 'fulfilled' && Array.isArray(complaintsRes.value.data) && complaintsRes.value.data.length > 0
      ? complaintsRes.value.data
      : DEMO_COMPLAINTS
    setComplaints(complaintData)

    const damagePoints = damageRes.status === 'fulfilled' && Array.isArray(damageRes.value.data) && damageRes.value.data.length > 0
      ? damageRes.value.data
      : DEMO_DAMAGE_POINTS

    setMapPoints(damagePoints)

    const overlays = roadsRes.status === 'fulfilled' && Array.isArray(roadsRes.value.data) && roadsRes.value.data.length > 0
      ? roadsRes.value.data
      : buildRoadOverlaysFromDamagePoints(damagePoints)
    setRoadOverlays(overlays)
  }, [token])

  // Fetch live complaints and road overlays on login
  useEffect(() => {
    loadDashboardData()
  }, [loadDashboardData])

  useEffect(() => {
    if (!token) return undefined
    const timer = setInterval(() => {
      loadDashboardData()
    }, 30000)
    return () => clearInterval(timer)
  }, [token, loadDashboardData])

  const handleUploaded = async (segmentId) => {
    setLatestSegmentId(segmentId)
    await loadDashboardData()
  }

  const handleLogin = (tok, user) => {
    const resolvedRole = getRoleFromToken(tok) || 'vehicle'
    setToken(tok)
    setUsername(user)
    setUserRole(resolvedRole)
    localStorage.setItem('rd_token', tok)
    localStorage.setItem('rd_user', user)
  }

  if (!token) return <LoginScreen onLogin={handleLogin} />

  const tabs = [
    { id: 'map',        label: '🗺️  Map' },
    { id: 'complaints', label: '📋 Complaints' },
    { id: 'predictions',label: '🔮 Predictions' },
    { id: 'upload',     label: '📤 Upload' },
    { id: 'audit',      label: '🔍 Audit' },
  ]

  const roleTabAccess = {
    vehicle: ['map', 'upload'],
    manager: ['map', 'complaints', 'predictions'],
    admin: ['map', 'complaints', 'predictions', 'upload', 'audit'],
  }

  const allowedTabIds = roleTabAccess[userRole] || roleTabAccess.vehicle
  const visibleTabs = tabs.filter((tab) => allowedTabIds.includes(tab.id))

  useEffect(() => {
    if (!allowedTabIds.includes(activeTab)) {
      setActiveTab(allowedTabIds[0] || 'map')
    }
  }, [activeTab, allowedTabIds])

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
          {visibleTabs.map(t => (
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
            {visibleTabs.map(t => (
              <button
                key={`mobile-${t.id}`}
                className={`mobile-tab ${activeTab === t.id ? 'active' : ''}`}
                onClick={() => setActiveTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </div>
          {activeTab === 'map' && allowedTabIds.includes('map') && <MapTab token={token} mapPoints={mapPoints} roadOverlays={roadOverlays} />}
          {activeTab === 'complaints' && allowedTabIds.includes('complaints') && <ComplaintsTab token={token} complaints={complaints} setComplaints={setComplaints} />}
          {activeTab === 'predictions' && allowedTabIds.includes('predictions') && <PredictionsTab token={token} knownSegments={knownSegments} latestSegmentId={latestSegmentId} />}
          {activeTab === 'upload' && allowedTabIds.includes('upload') && <UploadTab token={token} onUploaded={handleUploaded} onAuthExpired={handleLogout} />}
          {activeTab === 'audit' && allowedTabIds.includes('audit') && <AuditTab token={token} userRole={userRole} onAuthExpired={handleLogout} />}
        </main>
      </div>
    </div>
  )
}
