import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Building2, CheckCircle2, Download, ExternalLink, Printer, Quote, ScanSearch, Trash2 } from 'lucide-react'
import { api } from '../lib/api.js'
import { LEVEL_BG, SEVERITY_BG, fmtDate } from '../lib/format.js'
import { Banner, ScoreGauge, Spinner } from '../components/ui.jsx'

const REL = {
  official: ['Consistent with official domain', 'bg-low/15 text-low'], lookalike: ['Imitates a known brand', 'bg-high/15 text-high'],
  freemail: ['Free email provider', 'bg-medium/15 text-medium'], shortener: ['Shortened link', 'bg-medium/15 text-medium'],
  hosting_platform: ['Generic hosting', 'bg-medium/15 text-medium'], chat_link: ['Chat-app link', 'bg-medium/15 text-medium'],
  ip_address: ['Raw IP address', 'bg-high/15 text-high'], unrelated: ['Not in knowledge base', 'bg-raised text-muted'],
}
const Pill = ({ rel }) => { const [t, c] = REL[rel] || REL.unrelated; return <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${c}`}>{t}</span> }
const STATUS = { suspected_fraud: 'Suspected fraud — not confirmed', needs_verification: 'Needs verification', no_strong_indicators: 'No strong indicators found' }

function Section({ title, children, className = '' }) {
  return <section className={`card p-5 sm:p-6 ${className}`}><h2 className="mb-4 text-lg font-semibold">{title}</h2>{children}</section>
}

export default function Results() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [scan, setScan] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { setScan(null); api.scan(id).then(setScan).catch((e) => setError(e.message)) }, [id])
  if (error) return <div className="space-y-4"><Banner tone="error">{error}</Banner><Link to="/history" className="btn-ghost">Back to history</Link></div>
  if (!scan) return <Spinner label="Loading analysis…" />

  const r = scan.result
  const { emails, links, amounts } = r.entities

  const exportJson = () => {
    const blob = new Blob([JSON.stringify(scan, null, 2)], { type: 'application/json' })
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: `trusthire-scan-${scan.id}.json` })
    a.click(); URL.revokeObjectURL(a.href)
  }
  const remove = async () => {
    if (!window.confirm('Delete this scan from your history?')) return
    try { await api.deleteScan(scan.id); navigate('/history') } catch (e) { setError(e.message) }
  }

  return (
    <div className="space-y-5">
      <div className="no-print flex flex-wrap items-center justify-between gap-2">
        <Link to="/history" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft size={16} /> Scan history</Link>
        <div className="flex flex-wrap gap-2">
          <Link to="/scan" className="btn-ghost"><ScanSearch size={16} /> New scan</Link>
          <button className="btn-ghost" onClick={() => window.print()}><Printer size={16} /> Print</button>
          <button className="btn-ghost" onClick={exportJson}><Download size={16} /> JSON</button>
          <button className="btn-danger" onClick={remove}><Trash2 size={16} /> Delete</button>
        </div>
      </div>

      <div className="card flex flex-col items-center gap-6 p-6 sm:flex-row sm:p-8">
        <ScoreGauge score={r.score} level={r.level} />
        <div className="min-w-0 text-center sm:text-left">
          <div className="flex flex-wrap items-center justify-center gap-2 sm:justify-start">
            <span className={`rounded-full px-3 py-1 text-sm font-bold ${LEVEL_BG[r.level]}`}>{r.level} risk</span>
            <span className="rounded-full bg-raised px-3 py-1 text-xs font-medium text-muted">{STATUS[r.status]}</span>
          </div>
          <h1 className="mt-3 text-2xl font-bold sm:text-3xl">{r.label}</h1>
          <p className="mt-2 text-muted">{r.summary}</p>
          <p className="mt-3 break-all text-xs text-muted">{scan.source_name} · {fmtDate(scan.created_at)} · {r.input?.method} · {r.word_count} words</p>
        </div>
      </div>

      <Banner tone="warn">{r.disclaimer}</Banner>
      {r.input?.warnings?.map((w) => <Banner key={w} tone="info">{w}</Banner>)}

      <Section title={`Warning signs (${r.indicators.length})`}>
        {r.indicators.length === 0 ? (
          <p className="text-sm text-muted">No warning signs were detected in the extracted text. That does not prove the offer is genuine — verify it independently.</p>
        ) : (
          <ul className="space-y-3">
            {r.indicators.map((i) => (
              <li key={i.id} className="rounded-xl border border-line bg-bg p-4">
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${SEVERITY_BG[i.severity]}`}>{i.severity}</span>
                  <h3 className="font-sans text-[15px] font-semibold">{i.title}</h3>
                  <span className="ml-auto text-xs text-muted">{i.category}</span>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-muted">{i.explanation}</p>
                <div className="mt-3 flex gap-2 rounded-lg bg-raised px-3 py-2 text-sm"><Quote size={14} className="mt-1 shrink-0 text-muted" /><span className="break-words">{i.evidence}</span></div>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <div className="grid gap-5 lg:grid-cols-2">
        <Section title="Safety recommendations">
          <ul className="space-y-3 text-sm leading-relaxed">
            {r.recommendations.map((t) => <li key={t} className="flex gap-2.5"><CheckCircle2 size={17} className="mt-0.5 shrink-0 text-accent" />{t}</li>)}
          </ul>
        </Section>
        <div className="space-y-5">
          {r.company && (
            <Section title="Company mentioned">
              <div className="flex items-center gap-2 font-semibold"><Building2 size={18} className="text-accent" />{r.company.name}</div>
              <p className="mt-1 text-sm text-muted">Detected from {r.company.detected_from}. Known official domains: {r.company.official_domains.join(', ')}.</p>
              <a href={r.company.careers_url} target="_blank" rel="noopener noreferrer" className="mt-3 inline-flex items-center gap-1.5 text-sm font-medium text-accent">Official careers site <ExternalLink size={14} /></a>
              <p className="mt-3 text-xs text-muted">A real company name does not make this offer genuine — scammers impersonate well-known employers.</p>
            </Section>
          )}
          {r.positive_signals.length > 0 && (
            <Section title="Neutral / positive signals">
              <ul className="space-y-2 text-sm text-muted">{r.positive_signals.map((t) => <li key={t}>• {t}</li>)}</ul>
              <p className="mt-3 text-xs text-muted">These lower suspicion slightly but never prove an offer is real.</p>
            </Section>
          )}
        </div>
      </div>

      {(emails.length > 0 || links.length > 0) && (
        <Section title="Emails and links found">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px] text-left text-sm">
              <thead className="text-xs text-muted"><tr><th className="pb-2 pr-3 font-medium">Item</th><th className="pb-2 pr-3 font-medium">Type</th><th className="pb-2 pr-3 font-medium">Assessment</th><th className="pb-2 font-medium">Note</th></tr></thead>
              <tbody className="divide-y divide-line align-top">
                {emails.map((e) => <tr key={e.value}><td className="break-all py-2.5 pr-3 font-medium">{e.value}</td><td className="pr-3 text-muted">Email</td><td className="pr-3"><Pill rel={e.relation} /></td><td className="text-muted">{e.note}</td></tr>)}
                {links.map((l) => <tr key={l.host}><td className="break-all py-2.5 pr-3 font-medium">{l.value}</td><td className="pr-3 text-muted">Link</td><td className="pr-3"><Pill rel={l.relation} /></td><td className="text-muted">{l.note}</td></tr>)}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {amounts.length > 0 && (
        <Section title="Amounts detected">
          <ul className="grid gap-2 text-sm sm:grid-cols-2">
            {amounts.map((a, i) => <li key={i} className="rounded-lg bg-raised px-3 py-2"><b>{a.text}</b> <span className="text-muted">≈ ₹{a.monthly_equivalent.toLocaleString('en-IN')}/month (read as per {a.period})</span></li>)}
          </ul>
        </Section>
      )}

      {r.live_checks.length > 0 && (
        <Section title="Live domain checks">
          <ul className="space-y-2 text-sm">
            {r.live_checks.map((l) => (
              <li key={l.domain} className="rounded-lg bg-raised px-3 py-2"><b>{l.domain}</b> — {l.resolves === null ? 'DNS unknown' : l.resolves ? 'resolves' : 'does not resolve'}
                {l.registered_on ? `, registered ${l.registered_on} (${l.age_days} days ago)` : ''}{l.error ? <span className="text-muted"> · {l.error}</span> : null}</li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-muted">Source: {r.live_checks[0].source}</p>
        </Section>
      )}

      <Section title="How this score was produced">
        <dl className="grid gap-3 text-sm sm:grid-cols-3">
          <div className="rounded-lg bg-raised p-3"><dt className="text-xs text-muted">Rule-based score</dt><dd className="font-display text-xl font-bold">{r.rule_score}</dd></div>
          <div className="rounded-lg bg-raised p-3"><dt className="text-xs text-muted">ML similarity to scam text</dt><dd className="font-display text-xl font-bold">{r.ml.available ? `${Math.round(r.ml.probability * 100)}%` : 'Unavailable'}</dd></div>
          <div className="rounded-lg bg-raised p-3"><dt className="text-xs text-muted">Final score</dt><dd className="font-display text-xl font-bold">{r.score}</dd></div>
        </dl>
        <p className="mt-3 text-xs leading-relaxed text-muted">Final = 80% rules + 20% ML when the model is available (otherwise rules only). {r.ml.note}</p>
      </Section>

      <details className="card p-5 sm:p-6 no-print">
        <summary className="cursor-pointer font-semibold">Extracted text ({r.input?.characters} characters)</summary>
        <p className="mt-2 text-xs text-muted">Check that OCR read the document correctly — mistakes here can affect the results.</p>
        <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-raised p-3 font-sans text-sm">{r.extracted_text}</pre>
      </details>
    </div>
  )
}
