import { useState, useEffect, useCallback } from 'react'
import { fetchZones, fetchStats, fetchPipelineRuns } from '../api'

export function useZones(filters = {}) {
  const [zones, setZones]   = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError]   = useState(null)

  const load = useCallback(async () => {
    try {
      setLoading(true)
      const data = await fetchZones(filters)
      setZones(data.zones || [])
      setError(null)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [JSON.stringify(filters)])

  useEffect(() => { load() }, [load])

  return { zones, loading, error, reload: load }
}

export function useStats(pollMs = 30000) {
  const [stats, setStats]   = useState(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    try {
      const data = await fetchStats()
      setStats(data)
    } catch { /* backend may not be ready yet */ }
    finally { setLoading(false) }
  }, [])

  useEffect(() => {
    load()
    const timer = setInterval(load, pollMs)
    return () => clearInterval(timer)
  }, [load, pollMs])

  return { stats, loading }
}

export function usePipelineRuns() {
  const [runs, setRuns]     = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchPipelineRuns()
      .then(setRuns)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  return { runs, loading }
}
