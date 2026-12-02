import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { History as HistoryIcon, Search, Trash2 } from 'lucide-react'
import { api } from '../lib/api.js'
import { fmtDate } from '../lib/format.js'
import { Banner, EmptyState, PageHeader, RiskBadge, Spinner } from '../components/ui.jsx'

export default function History() {
  const [scans, setScans] = useState(null)
  const [error, setError] = useState('')
  const [q, setQ] = useState('')
  const [level, setLevel] = useState('All')

  const load = () => api.scans().then((r) => setScans(r.scans)).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  const shown = useMemo(() => (scans || []).filter((s) =>
    (level === 'All' || s.level === level) && `${s.source_name} ${s.company || ''}`.toLowerCase().includes(q.toLowerCase())), [scans, q, level])

  async function remove(id) {
    if (!window.confirm('Delete this scan?')) return
    try { await api.deleteScan(id); setScans((l) => l.filter((s) => s.id !== id)) } catch (e) { setError(e.message) }
  }
  async function clearAll() {
    if (!window.confirm(`Delete all ${scans.length} scans? This cannot be undone.`)) return
    try { await api.clearScans(); setScans([]) } catch (e) { setError(e.message) }
  }

  if (!scans && !error) return <Spinner />
  return (
    <>
      <PageHeader title="Scan history" subtitle="Every document you have analysed. Open one to see the full evidence."
        actions={scans?.length > 0 && <button className="btn-danger" onClick={clearAll}><Trash2 size={16} /> Clear all</button>} />
      {error && <Banner tone="error" className="mb-4">{error}</Banner>}
      {scans && scans.length === 0 ? (
        <div className="card"><EmptyState icon={HistoryIcon} title="Nothing here yet" text="Your analysed documents will appear in this list." action={<Link to="/scan" className="btn-primary">Scan a document</Link>} /></div>
      ) : scans && (
        <>
          <div className="mb-4 flex flex-wrap gap-3">
            <div className="relative min-w-[200px] flex-1"><Search size={16} className="absolute left-3 top-3 text-muted" /><input className="input pl-9" placeholder="Search by file or company" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search scans" /></div>
            <select className="input !w-auto" value={level} onChange={(e) => setLevel(e.target.value)} aria-label="Filter by risk level">
              {['All', 'High', 'Medium', 'Low'].map((l) => <option key={l}>{l}</option>)}
            </select>
          </div>
          {shown.length === 0 ? <p className="card p-8 text-center text-sm text-muted">No scans match your search.</p> : (
            <div className="card divide-y divide-line">
              {shown.map((s) => (
                <div key={s.id} className="flex items-center gap-3 p-4">
                  <Link to={`/results/${s.id}`} className="flex min-w-0 flex-1 items-center gap-4 hover:opacity-80">
                    <div className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-raised font-display text-lg font-extrabold">{s.score}</div>
                    <div className="min-w-0">
                      <div className="truncate font-medium">{s.source_name}</div>
                      <div className="truncate text-xs text-muted">{fmtDate(s.created_at)}{s.company ? ` · ${s.company}` : ''} · {s.source_type.toUpperCase()}</div>
                    </div>
                  </Link>
                  <RiskBadge level={s.level} />
                  <button onClick={() => remove(s.id)} className="rounded-lg p-2 text-muted hover:bg-raised hover:text-high" aria-label={`Delete ${s.source_name}`}><Trash2 size={17} /></button>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </>
  )
}
