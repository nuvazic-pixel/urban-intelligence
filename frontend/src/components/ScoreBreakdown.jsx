import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell,
} from 'recharts'

const DECISION_COLOR = { INVEST: '#22c55e', HOLD: '#f97316', AVOID: '#ef4444' }
const METRIC_LABELS = {
  population_density:     'Population',
  broadband_coverage:     'Broadband',
  road_quality_index:     'Road Quality',
  public_transport_score: 'Transport',
  avg_income_index:       'Income',
  utility_capacity:       'Utilities',
  building_age_score:     'Buildings',
  green_space_ratio:      'Green Space',
  flood_risk:             'Flood Risk ↓',
  noise_pollution:        'Noise ↓',
}

const STYLE = {
  panel: {
    background: 'rgba(17,24,39,0.8)',
    border: '1px solid #1f2937',
    borderRadius: '14px',
    padding: '20px',
    height: '100%',
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
    overflowY: 'auto',
  },
  label: { fontSize: '10px', fontWeight: 700, letterSpacing: '0.12em', color: '#6b7280', fontFamily: 'monospace' },
  value: { fontSize: '13px', color: '#e5e7eb', fontFamily: 'monospace' },
}

export default function ScoreBreakdown({ zone }) {
  if (!zone) return (
    <div style={{ ...STYLE.panel, alignItems: 'center', justifyContent: 'center' }}>
      <div style={{ color: '#374151', fontSize: '13px', fontFamily: 'monospace', textAlign: 'center' }}>
        ← Click a zone on the map<br />to see score breakdown
      </div>
    </div>
  )

  const color = DECISION_COLOR[zone.decision] || '#6b7280'
  const breakdown = zone.breakdown || []

  const radarData = breakdown.map(m => ({
    metric: METRIC_LABELS[m.metric] || m.metric,
    value:  Math.round(m.normalized * 100),
    full:   100,
  }))

  const barData = [...breakdown]
    .sort((a, b) => b.weighted_score - a.weighted_score)
    .map(m => ({
      name:  METRIC_LABELS[m.metric]?.replace(' ↓', '') || m.metric,
      score: Math.round(m.weighted_score * 1000) / 10,
      norm:  Math.round(m.normalized * 100),
    }))

  return (
    <div style={STYLE.panel}>
      {/* Header */}
      <div>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <div style={{ fontSize: '16px', fontWeight: 800, color: '#e5e7eb', fontFamily: 'monospace' }}>
              {zone.name}
            </div>
            <div style={{ fontSize: '11px', color: '#6b7280', fontFamily: 'monospace', marginTop: '2px' }}>
              {zone.zone_type} · {zone.zone_id}
            </div>
          </div>
          <div style={{
            padding: '6px 14px',
            borderRadius: '20px',
            background: `${color}22`,
            border: `1px solid ${color}55`,
            color,
            fontWeight: 800,
            fontSize: '12px',
            fontFamily: 'monospace',
          }}>
            {zone.decision}
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginTop: '12px' }}>
          <div style={{ background: '#0d1117', borderRadius: '8px', padding: '10px' }}>
            <div style={STYLE.label}>COMPOSITE SCORE</div>
            <div style={{ fontSize: '22px', fontWeight: 800, color, fontFamily: 'monospace' }}>
              {zone.composite_score?.toFixed(4)}
            </div>
          </div>
          <div style={{ background: '#0d1117', borderRadius: '8px', padding: '10px' }}>
            <div style={STYLE.label}>CONFIDENCE</div>
            <div style={{
              fontSize: '18px', fontWeight: 800, fontFamily: 'monospace',
              color: zone.confidence === 'HIGH' ? '#22c55e' : zone.confidence === 'MEDIUM' ? '#f97316' : '#ef4444'
            }}>
              {zone.confidence}
            </div>
          </div>
        </div>
      </div>

      {/* Flags */}
      {zone.flags?.length > 0 && (
        <div>
          <div style={{ ...STYLE.label, marginBottom: '6px' }}>FLAGS</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
            {zone.flags.map(f => (
              <span key={f} style={{
                background: '#f9731622',
                border: '1px solid #f9731644',
                borderRadius: '6px',
                padding: '3px 8px',
                fontSize: '10px',
                fontFamily: 'monospace',
                color: '#f97316',
              }}>{f}</span>
            ))}
          </div>
        </div>
      )}

      {/* Radar chart */}
      <div>
        <div style={{ ...STYLE.label, marginBottom: '8px' }}>METRIC RADAR</div>
        <ResponsiveContainer width="100%" height={200}>
          <RadarChart data={radarData}>
            <PolarGrid stroke="#1f2937" />
            <PolarAngleAxis dataKey="metric" tick={{ fill: '#4b5563', fontSize: 9, fontFamily: 'monospace' }} />
            <Radar name="score" dataKey="value" stroke={color} fill={color} fillOpacity={0.15} strokeWidth={2} />
          </RadarChart>
        </ResponsiveContainer>
      </div>

      {/* Bar breakdown */}
      <div>
        <div style={{ ...STYLE.label, marginBottom: '8px' }}>WEIGHTED CONTRIBUTION (%)</div>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={barData} layout="vertical" margin={{ left: 80, right: 20 }}>
            <XAxis type="number" tick={{ fill: '#4b5563', fontSize: 9, fontFamily: 'monospace' }} />
            <YAxis type="category" dataKey="name" tick={{ fill: '#6b7280', fontSize: 9, fontFamily: 'monospace' }} width={80} />
            <Tooltip
              contentStyle={{ background: '#0d1117', border: '1px solid #1f2937', borderRadius: '8px', fontFamily: 'monospace', fontSize: '11px' }}
              labelStyle={{ color: '#e5e7eb' }}
              formatter={(v) => [`${v}%`, 'contribution']}
            />
            <Bar dataKey="score" radius={[0, 4, 4, 0]}>
              {barData.map((_, i) => (
                <Cell key={i} fill={i < 3 ? color : '#374151'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Raw metrics table */}
      <div>
        <div style={{ ...STYLE.label, marginBottom: '8px' }}>RAW METRICS</div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '4px' }}>
          {breakdown.map(m => (
            <div key={m.metric} style={{
              background: '#0d1117',
              borderRadius: '6px',
              padding: '6px 8px',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}>
              <span style={{ fontSize: '10px', color: '#6b7280', fontFamily: 'monospace' }}>
                {METRIC_LABELS[m.metric]?.replace(' ↓', '') || m.metric}
              </span>
              <span style={{ fontSize: '11px', fontWeight: 700, color: '#9ca3af', fontFamily: 'monospace' }}>
                {typeof m.raw_value === 'number' && m.raw_value > 10
                  ? Math.round(m.raw_value)
                  : m.raw_value?.toFixed(3)}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
