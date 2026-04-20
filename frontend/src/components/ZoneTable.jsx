import { useState } from 'react'

const DECISION_COLOR = { INVEST: '#22c55e', HOLD: '#f97316', AVOID: '#ef4444' }
const CONFIDENCE_COLOR = { HIGH: '#22c55e', MEDIUM: '#f97316', LOW: '#ef4444' }

export default function ZoneTable({ zones, selectedZone, onSelectZone, onFilterChange }) {
  const [filter, setFilter] = useState('ALL')
  const [search, setSearch] = useState('')

  const filtered = zones.filter(z => {
    const matchDecision = filter === 'ALL' || z.decision === filter
    const matchSearch   = !search || z.name.toLowerCase().includes(search.toLowerCase())
    return matchDecision && matchSearch
  })

  const handleFilter = (f) => {
    setFilter(f)
    onFilterChange?.(f === 'ALL' ? null : f)
  }

  return (
    <div style={{
      background: 'rgba(17,24,39,0.8)',
      border: '1px solid #1f2937',
      borderRadius: '14px',
      overflow: 'hidden',
      display: 'flex',
      flexDirection: 'column',
    }}>
      {/* Toolbar */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: '8px',
        padding: '12px 16px', borderBottom: '1px solid #1f2937',
        flexWrap: 'wrap',
      }}>
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search zones..."
          style={{
            background: '#0d1117', border: '1px solid #1f2937',
            borderRadius: '8px', padding: '6px 10px',
            color: '#e5e7eb', fontSize: '12px', fontFamily: 'monospace',
            outline: 'none', width: '160px',
          }}
        />
        {['ALL', 'INVEST', 'HOLD', 'AVOID'].map(d => (
          <button
            key={d}
            onClick={() => handleFilter(d)}
            style={{
              padding: '5px 12px',
              borderRadius: '20px',
              border: `1px solid ${filter === d ? (DECISION_COLOR[d] || '#60a5fa') : '#1f2937'}`,
              background: filter === d ? `${DECISION_COLOR[d] || '#60a5fa'}22` : 'transparent',
              color: filter === d ? (DECISION_COLOR[d] || '#60a5fa') : '#6b7280',
              fontSize: '11px', fontFamily: 'monospace', fontWeight: 700,
              cursor: 'pointer',
            }}
          >{d}</button>
        ))}
        <span style={{ marginLeft: 'auto', fontSize: '11px', color: '#4b5563', fontFamily: 'monospace' }}>
          {filtered.length} zones
        </span>
      </div>

      {/* Table */}
      <div style={{ overflowY: 'auto', maxHeight: '340px' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead>
            <tr style={{ background: '#0d1117', position: 'sticky', top: 0 }}>
              {['Zone', 'Type', 'Score', 'Decision', 'Confidence', 'Flags'].map(h => (
                <th key={h} style={{
                  padding: '8px 12px', textAlign: 'left',
                  fontSize: '10px', fontWeight: 700, letterSpacing: '0.1em',
                  color: '#4b5563', fontFamily: 'monospace',
                  borderBottom: '1px solid #1f2937',
                }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map(z => {
              const isSelected = selectedZone?.zone_id === z.zone_id
              return (
                <tr
                  key={z.zone_id}
                  onClick={() => onSelectZone(z)}
                  style={{
                    cursor: 'pointer',
                    background: isSelected ? 'rgba(96,165,250,0.08)' : 'transparent',
                    borderLeft: isSelected ? '3px solid #60a5fa' : '3px solid transparent',
                    transition: 'background 0.15s',
                  }}
                  onMouseEnter={e => { if (!isSelected) e.currentTarget.style.background = 'rgba(255,255,255,0.02)' }}
                  onMouseLeave={e => { if (!isSelected) e.currentTarget.style.background = 'transparent' }}
                >
                  <td style={{ padding: '8px 12px', fontSize: '12px', color: '#e5e7eb', fontFamily: 'monospace', fontWeight: 600 }}>
                    {z.name}
                  </td>
                  <td style={{ padding: '8px 12px', fontSize: '11px', color: '#6b7280', fontFamily: 'monospace' }}>
                    {z.zone_type}
                  </td>
                  <td style={{ padding: '8px 12px', fontSize: '12px', color: '#a78bfa', fontFamily: 'monospace', fontWeight: 700 }}>
                    {z.composite_score?.toFixed(3)}
                  </td>
                  <td style={{ padding: '8px 12px' }}>
                    <span style={{
                      padding: '2px 8px', borderRadius: '10px',
                      background: `${DECISION_COLOR[z.decision]}22`,
                      color: DECISION_COLOR[z.decision],
                      fontSize: '10px', fontWeight: 700, fontFamily: 'monospace',
                    }}>{z.decision}</span>
                  </td>
                  <td style={{ padding: '8px 12px' }}>
                    <span style={{
                      fontSize: '10px', fontFamily: 'monospace',
                      color: CONFIDENCE_COLOR[z.confidence] || '#6b7280',
                    }}>{z.confidence}</span>
                  </td>
                  <td style={{ padding: '8px 12px', fontSize: '10px', color: '#f97316', fontFamily: 'monospace' }}>
                    {z.flags?.length ? z.flags.length : '—'}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
