export default function PipelinePanel({ runs }) {
  if (!runs.length) return (
    <div style={PANEL}>
      <div style={SECTION_LABEL}>PIPELINE RUNS</div>
      <div style={{ color: '#374151', fontSize: '12px', fontFamily: 'monospace', textAlign: 'center', padding: '20px 0' }}>
        No runs yet. Trigger DAG in Airflow.
      </div>
    </div>
  )

  return (
    <div style={PANEL}>
      <div style={SECTION_LABEL}>PIPELINE RUNS</div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
        {runs.slice(0, 10).map(run => (
          <div key={run.id} style={{
            background: '#0d1117',
            border: '1px solid #1f2937',
            borderRadius: '8px',
            padding: '10px 12px',
            display: 'grid',
            gridTemplateColumns: '1fr auto',
            alignItems: 'center',
            gap: '8px',
          }}>
            <div>
              <div style={{ fontSize: '11px', fontFamily: 'monospace', color: '#9ca3af', fontWeight: 600 }}>
                {run.dag_id}
              </div>
              <div style={{ fontSize: '10px', fontFamily: 'monospace', color: '#4b5563', marginTop: '2px' }}>
                {run.zones_scored ?? 0} zones · {run.duration_sec != null ? `${run.duration_sec.toFixed(1)}s` : '—'}
              </div>
            </div>
            <span style={{
              padding: '3px 8px',
              borderRadius: '10px',
              fontSize: '10px',
              fontFamily: 'monospace',
              fontWeight: 700,
              background: run.status === 'success' ? '#22c55e22' : run.status === 'failed' ? '#ef444422' : '#f9731622',
              color:      run.status === 'success' ? '#22c55e' : run.status === 'failed' ? '#ef4444' : '#f97316',
            }}>{run.status}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

const PANEL = {
  background: 'rgba(17,24,39,0.8)',
  border: '1px solid #1f2937',
  borderRadius: '14px',
  padding: '16px',
}

const SECTION_LABEL = {
  fontSize: '10px',
  fontWeight: 700,
  letterSpacing: '0.12em',
  color: '#6b7280',
  fontFamily: 'monospace',
  marginBottom: '10px',
}
