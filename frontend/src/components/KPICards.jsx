const CARD = {
  background: 'rgba(17,24,39,0.8)',
  border: '1px solid #1f2937',
  borderRadius: '14px',
  padding: '18px 20px',
  backdropFilter: 'blur(8px)',
  position: 'relative',
  overflow: 'hidden',
}

function Card({ label, value, sub, accent = '#f97316', icon }) {
  return (
    <div style={CARD}>
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: '2px', background: accent }} />
      <div style={{ fontSize: '10px', fontWeight: 700, letterSpacing: '0.12em', color: '#6b7280', marginBottom: '6px', fontFamily: 'monospace' }}>
        {icon} {label}
      </div>
      <div style={{ fontSize: '28px', fontWeight: 800, color: accent, fontFamily: 'monospace', letterSpacing: '-0.03em' }}>
        {value ?? '—'}
      </div>
      {sub && <div style={{ fontSize: '11px', color: '#4b5563', marginTop: '4px', fontFamily: 'monospace' }}>{sub}</div>}
    </div>
  )
}

export default function KPICards({ stats }) {
  if (!stats) return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5,1fr)', gap: '12px' }}>
      {[...Array(5)].map((_, i) => (
        <div key={i} style={{ ...CARD, height: '90px', background: 'rgba(17,24,39,0.4)', animation: 'pulse 1.5s ease infinite' }} />
      ))}
    </div>
  )

  const investPct = stats.total_zones > 0
    ? Math.round(stats.invest_count / stats.total_zones * 100)
    : 0

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5,1fr)', gap: '12px' }}>
      <Card icon="◉" label="TOTAL ZONES"    value={stats.total_zones}   accent="#60a5fa" sub="analyzed" />
      <Card icon="▲" label="INVEST"         value={stats.invest_count}  accent="#22c55e" sub={`${investPct}% of total`} />
      <Card icon="◈" label="HOLD"           value={stats.hold_count}    accent="#f97316" sub="monitor" />
      <Card icon="▼" label="AVOID"          value={stats.avoid_count}   accent="#ef4444" sub="not viable" />
      <Card icon="∑" label="AVG SCORE"      value={stats.avg_score?.toFixed(3)} accent="#a78bfa"
            sub={`p25: ${stats.score_p25?.toFixed(2)} / p75: ${stats.score_p75?.toFixed(2)}`} />
    </div>
  )
}
