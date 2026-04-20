import { useState } from 'react'
import KPICards      from './components/KPICards'
import MapView       from './components/MapView'
import ScoreBreakdown from './components/ScoreBreakdown'
import ZoneTable     from './components/ZoneTable'
import PipelinePanel from './components/PipelinePanel'
import { useZones, useStats, usePipelineRuns } from './hooks/useData'

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN || ''

export default function App() {
  const [selectedZone, setSelectedZone] = useState(null)
  const [decisionFilter, setDecisionFilter] = useState(null)
  const [activeTab, setActiveTab] = useState('map') // 'map' | 'table'

  const { zones, loading: zonesLoading }   = useZones(decisionFilter ? { decision: decisionFilter } : {})
  const { stats }                          = useStats(30000)
  const { runs }                           = usePipelineRuns()

  return (
    <div style={{
      minHeight: '100vh',
      background: '#060a0f',
      color: '#e5e7eb',
      fontFamily: "'Space Grotesk', monospace, sans-serif",
      display: 'flex',
      flexDirection: 'column',
      padding: '20px',
      gap: '16px',
      boxSizing: 'border-box',
    }}>

      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700;800&display=swap');
        * { box-sizing: border-box; }
        ::-webkit-scrollbar { width: 5px; height: 5px; }
        ::-webkit-scrollbar-track { background: #0d1117; }
        ::-webkit-scrollbar-thumb { background: #1f2937; border-radius: 3px; }
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
        @keyframes fadeIn { from{opacity:0;transform:translateY(-6px)} to{opacity:1;transform:translateY(0)} }
      `}</style>

      {/* ── Header ── */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid #1f2937', paddingBottom: '14px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{
            width: '40px', height: '40px', borderRadius: '12px',
            background: 'linear-gradient(135deg, #60a5fa, #a78bfa)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '20px',
          }}>🏙</div>
          <div>
            <div style={{ fontSize: '18px', fontWeight: 800, letterSpacing: '-0.02em' }}>
              Urban Intelligence Platform
            </div>
            <div style={{ fontSize: '11px', color: '#4b5563', fontFamily: 'monospace' }}>
              Infrastructure Scoring · GIS Analysis · Decision Support
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <StatusBadge label="API"     url={`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/health`} />
          <StatusBadge label="AIRFLOW" url="http://localhost:8080/health" />
        </div>
      </div>

      {/* ── KPIs ── */}
      <KPICards stats={stats} />

      {/* ── Main content ── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: '16px', flex: 1, minHeight: '600px' }}>

        {/* Left: Map + Table */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>

          {/* Tab switcher */}
          <div style={{ display: 'flex', gap: '4px' }}>
            {['map', 'table'].map(tab => (
              <button key={tab} onClick={() => setActiveTab(tab)} style={{
                padding: '7px 18px',
                borderRadius: '8px',
                border: `1px solid ${activeTab === tab ? '#60a5fa' : '#1f2937'}`,
                background: activeTab === tab ? '#60a5fa22' : 'transparent',
                color: activeTab === tab ? '#60a5fa' : '#6b7280',
                fontSize: '11px', fontFamily: 'monospace', fontWeight: 700,
                cursor: 'pointer', textTransform: 'uppercase',
              }}>{tab}</button>
            ))}
            {zonesLoading && (
              <div style={{ marginLeft: '8px', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: '#4b5563', fontFamily: 'monospace' }}>
                <span style={{ animation: 'pulse 1s infinite' }}>◌</span> Loading zones...
              </div>
            )}
          </div>

          {activeTab === 'map' ? (
            <div style={{ flex: 1, minHeight: '540px', border: '1px solid #1f2937', borderRadius: '14px', overflow: 'hidden' }}>
              <MapView
                zones={zones}
                selectedZone={selectedZone}
                onSelectZone={setSelectedZone}
                mapboxToken={MAPBOX_TOKEN}
              />
            </div>
          ) : (
            <ZoneTable
              zones={zones}
              selectedZone={selectedZone}
              onSelectZone={setSelectedZone}
              onFilterChange={setDecisionFilter}
            />
          )}

          {/* Pipeline panel below */}
          <PipelinePanel runs={runs} />
        </div>

        {/* Right: Score breakdown */}
        <ScoreBreakdown zone={selectedZone} />
      </div>
    </div>
  )
}

function StatusBadge({ label, url }) {
  const [ok, setOk] = useState(null)
  useState(() => {
    fetch(url).then(r => setOk(r.ok)).catch(() => setOk(false))
  })
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: '6px',
      padding: '5px 12px',
      background: 'rgba(17,24,39,0.7)',
      border: '1px solid #1f2937',
      borderRadius: '20px',
      fontSize: '10px', fontFamily: 'monospace', color: '#6b7280',
    }}>
      <div style={{
        width: '6px', height: '6px', borderRadius: '50%',
        background: ok === null ? '#6b7280' : ok ? '#22c55e' : '#ef4444',
        boxShadow: ok ? '0 0 5px #22c55e88' : 'none',
      }} />
      {label}
    </div>
  )
}
