import { useEffect, useRef, useState } from 'react'
import mapboxgl from 'mapbox-gl'
import 'mapbox-gl/dist/mapbox-gl.css'

const DECISION_COLOR = { INVEST: '#22c55e', HOLD: '#f97316', AVOID: '#ef4444' }
const CENTER = [10.8667, 48.0500]

export default function MapView({ zones, selectedZone, onSelectZone, mapboxToken }) {
  const containerRef = useRef(null)
  const mapRef       = useRef(null)
  const markersRef   = useRef([])
  const [mapReady, setMapReady] = useState(false)

  // Init map
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    mapboxgl.accessToken = mapboxToken || 'pk.placeholder'

    mapRef.current = new mapboxgl.Map({
      container: containerRef.current,
      style: 'mapbox://styles/mapbox/dark-v11',
      center: CENTER,
      zoom: 10.5,
    })
    mapRef.current.addControl(new mapboxgl.NavigationControl(), 'top-right')
    mapRef.current.addControl(new mapboxgl.ScaleControl(), 'bottom-left')
    mapRef.current.on('load', () => setMapReady(true))

    return () => { mapRef.current?.remove(); mapRef.current = null }
  }, [mapboxToken])

  // Render markers
  useEffect(() => {
    if (!mapReady || !mapRef.current || !zones.length) return

    markersRef.current.forEach(m => m.remove())
    markersRef.current = []

    zones.forEach(zone => {
      const color  = DECISION_COLOR[zone.decision] || '#6b7280'
      const isSelected = selectedZone?.zone_id === zone.zone_id
      const score  = zone.composite_score?.toFixed(3)

      const el = document.createElement('div')
      el.style.cssText = `
        width: ${isSelected ? '22px' : '14px'};
        height: ${isSelected ? '22px' : '14px'};
        border-radius: 50%;
        background: ${color};
        border: ${isSelected ? '3px solid white' : '2px solid rgba(255,255,255,0.2)'};
        cursor: pointer;
        transition: all 0.15s ease;
        box-shadow: 0 0 ${isSelected ? '12px' : '4px'} ${color}88;
      `
      el.addEventListener('mouseenter', () => { el.style.transform = 'scale(1.4)' })
      el.addEventListener('mouseleave', () => { el.style.transform = 'scale(1)' })
      el.addEventListener('click', () => onSelectZone(zone))

      const popup = new mapboxgl.Popup({ offset: 18, closeButton: false, maxWidth: '220px' })
        .setHTML(`
          <div style="font-family:monospace;font-size:12px;padding:4px 0;background:transparent">
            <div style="font-weight:800;color:${color};margin-bottom:4px">${zone.decision}</div>
            <div style="color:#e5e7eb;font-weight:700">${zone.name}</div>
            <div style="color:#6b7280;font-size:11px">${zone.zone_type}</div>
            <div style="margin-top:6px;color:#a78bfa;font-size:13px;font-weight:700">Score: ${score}</div>
            <div style="color:#6b7280;font-size:10px">Confidence: ${zone.confidence}</div>
            ${zone.flags?.length ? `<div style="margin-top:4px;color:#f97316;font-size:10px">${zone.flags.join(' · ')}</div>` : ''}
          </div>
        `)

      const marker = new mapboxgl.Marker(el)
        .setLngLat([zone.lon, zone.lat])
        .setPopup(popup)
        .addTo(mapRef.current)

      markersRef.current.push(marker)
    })

    // Fit to bounds
    if (zones.length > 1) {
      const lons = zones.map(z => z.lon)
      const lats = zones.map(z => z.lat)
      mapRef.current.fitBounds(
        [[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]],
        { padding: 60, duration: 600 }
      )
    }
  }, [zones, mapReady, selectedZone])

  return (
    <div style={{ position: 'relative', width: '100%', height: '100%' }}>
      <div ref={containerRef} style={{ width: '100%', height: '100%', borderRadius: '14px', overflow: 'hidden' }} />

      {/* Legend */}
      <div style={{
        position: 'absolute', bottom: '16px', left: '16px',
        background: 'rgba(6,10,15,0.88)',
        border: '1px solid #1f2937',
        borderRadius: '10px',
        padding: '10px 14px',
        fontFamily: 'monospace',
        fontSize: '11px',
        backdropFilter: 'blur(8px)',
      }}>
        {Object.entries(DECISION_COLOR).map(([d, c]) => (
          <div key={d} style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
            <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: c, boxShadow: `0 0 6px ${c}88` }} />
            <span style={{ color: '#9ca3af' }}>{d}</span>
          </div>
        ))}
      </div>

      {!mapboxToken && (
        <div style={{
          position: 'absolute', top: '12px', left: '12px',
          background: 'rgba(17,24,39,0.92)',
          border: '1px solid #f9731644',
          borderRadius: '8px',
          padding: '8px 12px',
          fontSize: '11px',
          fontFamily: 'monospace',
          color: '#f97316',
        }}>
          ⚠ Add MAPBOX_TOKEN for satellite tiles
        </div>
      )}
    </div>
  )
}
