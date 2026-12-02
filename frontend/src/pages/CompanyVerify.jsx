import { useEffect, useState } from 'react'
import { Building2, ExternalLink, Loader2, Search } from 'lucide-react'
import { api } from '../lib/api.js'
import { Banner, Field, PageHeader } from '../components/ui.jsx'

const REL = {
  official: ['Consistent with a known official domain', 'text-low', 'bg-low/10 border-low/30'],
  lookalike: ['Imitates a known brand — not an official domain', 'text-high', 'bg-high/10 border-high/30'],
  freemail: ['Free public email provider', 'text-medium', 'bg-medium/10 border-medium/30'],
  shortener: ['URL shortener', 'text-medium', 'bg-medium/10 border-medium/30'],
  hosting_platform: ['Generic hosting / forms platform', 'text-medium', 'bg-medium/10 border-medium/30'],
  chat_link: ['Chat-app link', 'text-medium', 'bg-medium/10 border-medium/30'],
  unrelated: ['Not matched to the company', 'text-muted', 'bg-raised border-line'],
}

function Check({ title, c }) {
  if (!c) return null
  if (c.valid === false) return <Banner tone="warn">{c.note}</Banner>
  const [label, text, box] = REL[c.relation] || REL.unrelated
  return (
    <div className={`rounded-xl border p-4 ${box}`}>
      <div className="text-xs font-medium text-muted">{title}</div>
      <div className="mt-0.5 break-all font-semibold">{c.host}</div>
      <div className={`mt-1 text-sm font-medium ${text}`}>{label}</div>
      <p className="mt-1 text-sm text-muted">{c.note}</p>
      {c.suspicious_tld && <p className="mt-1 text-sm text-medium">This domain ending is frequently abused in scams.</p>}
      {c.https === false && <p className="mt-1 text-sm text-medium">The link is not encrypted (http).</p>}
    </div>
  )
}

export default function CompanyVerify() {
  const [list, setList] = useState([])
  const [form, setForm] = useState({ company: '', email: '', url: '' })
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => { api.companies().then((r) => setList(r.companies)).catch(() => {}) }, [])
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  async function submit(e) {
    e?.preventDefault()
    setError(''); setResult(null)
    if (form.company.trim().length < 2) return setError('Enter a company name.')
    setBusy(true)
    try { setResult(await api.verifyCompany({ company: form.company.trim(), email: form.email.trim(), url: form.url.trim() })) }
    catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  return (
    <>
      <PageHeader title="Company check" subtitle="Compare a company name, a recruiter’s email domain and a link with the company’s known official domains." />
      <Banner tone="warn" className="mb-5">A real company name does not guarantee a genuine offer. This tool shows whether details are <b>consistent</b> with a company’s known domains; it can never confirm that a specific offer is real.</Banner>

      <div className="grid gap-5 lg:grid-cols-[1fr_1.2fr]">
        <form onSubmit={submit} className="card space-y-4 p-5 sm:p-6">
          <Field label="Company name">
            <input className="input" list="companies" value={form.company} onChange={set('company')} placeholder="e.g. TCS, Infosys, Google" maxLength={120} />
            <datalist id="companies">{list.map((c) => <option key={c.name} value={c.name} />)}</datalist>
          </Field>
          <Field label="Recruiter email (optional)"><input className="input" value={form.email} onChange={set('email')} placeholder="hr@company-example.com" maxLength={200} /></Field>
          <Field label="Link from the message (optional)"><input className="input" value={form.url} onChange={set('url')} placeholder="https://…" maxLength={500} /></Field>
          {error && <Banner tone="error">{error}</Banner>}
          <button className="btn-primary w-full py-3" disabled={busy}>{busy ? <Loader2 size={16} className="animate-spin" /> : <Search size={16} />} Check</button>
        </form>

        <div className="space-y-4">
          {!result && !busy && (
            <div className="card p-5 sm:p-6">
              <h2 className="font-semibold">Companies in the reference list</h2>
              <p className="mt-1 text-sm text-muted">Tap one to fill the form. The list is small and curated, and may be incomplete or out of date.</p>
              <div className="mt-4 flex flex-wrap gap-2">
                {list.map((c) => <button key={c.name} type="button" className="rounded-full border border-line bg-bg px-3 py-1.5 text-sm hover:border-accent hover:text-accent" onClick={() => setForm((f) => ({ ...f, company: c.name }))}>{c.name}</button>)}
              </div>
            </div>
          )}
          {result && (
            <div className="card space-y-4 p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-accent/15 text-accent"><Building2 size={22} /></span>
                <div className="min-w-0">
                  <h2 className="text-xl font-bold">{result.company ? result.company.name : result.query}</h2>
                  <p className="text-sm text-muted">
                    {result.company ? (result.match_type === 'close' ? `Closest match in the reference list to “${result.query}”` : 'Found in the reference list') : 'Not in the reference list'}
                    {' '}— this is not a verification of any offer.
                  </p>
                </div>
              </div>
              {result.company && (
                <div className="grid gap-3 text-sm sm:grid-cols-2">
                  <div className="rounded-lg bg-raised p-3"><div className="text-xs text-muted">Known official domains</div><div className="mt-0.5 font-medium">{result.company.official_domains.join(', ')}</div></div>
                  <div className="rounded-lg bg-raised p-3"><div className="text-xs text-muted">Official careers site</div>
                    <a className="mt-0.5 inline-flex items-center gap-1 break-all font-medium text-accent" href={result.company.careers_url} target="_blank" rel="noopener noreferrer">{result.company.careers_url}<ExternalLink size={13} /></a></div>
                </div>
              )}
              <Check title="Email domain" c={result.email_check} />
              <Check title="Link domain" c={result.link_check} />
              {result.live_checks.map((l) => (
                <div key={l.domain} className="rounded-lg bg-raised p-3 text-sm"><b>{l.domain}</b>: {l.resolves === null ? 'DNS unknown' : l.resolves ? 'resolves' : 'does not resolve'}{l.registered_on ? `, registered ${l.registered_on} (${l.age_days} days ago)` : ''}{l.error ? ` · ${l.error}` : ''}</div>
              ))}
              <ul className="space-y-2 text-sm text-muted">{result.notes.map((n) => <li key={n}>• {n}</li>)}</ul>
              <Banner tone="info">{result.caution}</Banner>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
