import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, Loader2, ScanSearch, Trash2, UploadCloud } from 'lucide-react'
import { api } from '../lib/api.js'
import { ACCEPT, ALLOWED_EXT, fmtSize } from '../lib/format.js'
import { Banner, Field, PageHeader } from '../components/ui.jsx'

export default function Upload() {
  const navigate = useNavigate()
  const inputRef = useRef(null)
  const [tab, setTab] = useState('file')
  const [file, setFile] = useState(null)
  const [text, setText] = useState('')
  const [company, setCompany] = useState('')
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [maxMb, setMaxMb] = useState(8)

  useEffect(() => { api.health().then((h) => setMaxMb(h.max_upload_mb)).catch(() => {}) }, [])

  function pick(f) {
    setError('')
    if (!f) return
    const ext = f.name.split('.').pop().toLowerCase()
    if (!ALLOWED_EXT.includes(ext)) return setError(`“.${ext}” files are not supported. Use PDF, DOCX, TXT, JPG or PNG.`)
    if (f.size === 0) return setError('That file is empty.')
    if (f.size > maxMb * 1048576) return setError(`That file is larger than ${maxMb} MB.`)
    setFile(f)
  }

  async function submit(e) {
    e.preventDefault()
    setError('')
    if (tab === 'file' && !file) return setError('Choose a file to analyse.')
    if (tab === 'text' && text.trim().length < 20) return setError('Paste at least a few sentences of the message.')
    setBusy(true)
    try {
      const scan = await api.analyze({ file: tab === 'file' ? file : null, text: tab === 'text' ? text : '', company: company.trim() })
      navigate(`/results/${scan.id}`)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <>
      <PageHeader title="Scan a document" subtitle="Upload an offer letter, internship confirmation, recruitment email or job description — or paste the message text." />
      <form onSubmit={submit} className="grid gap-5 lg:grid-cols-[1.5fr_1fr]">
        <div className="card p-5 sm:p-6">
          <div role="tablist" className="mb-5 inline-flex rounded-xl border border-line bg-raised p-0.5 text-sm font-medium">
            {[['file', 'Upload file'], ['text', 'Paste text']].map(([k, l]) => (
              <button type="button" key={k} role="tab" aria-selected={tab === k} onClick={() => { setTab(k); setError('') }}
                className={`rounded-[10px] px-4 py-1.5 transition ${tab === k ? 'bg-surface shadow-sm' : 'text-muted'}`}>{l}</button>
            ))}
          </div>

          {tab === 'file' ? (
            file ? (
              <div className="flex items-center gap-3 rounded-xl border border-line bg-bg p-4">
                <span className="grid h-11 w-11 place-items-center rounded-xl bg-accent/15 text-accent"><FileText size={22} /></span>
                <div className="min-w-0 flex-1"><div className="truncate font-medium">{file.name}</div><div className="text-xs text-muted">{fmtSize(file.size)}</div></div>
                <button type="button" onClick={() => setFile(null)} className="rounded-lg p-2 text-muted hover:bg-raised hover:text-high" aria-label="Remove file"><Trash2 size={18} /></button>
              </div>
            ) : (
              <div onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
                onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]) }}
                className={`grid place-items-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition ${drag ? 'border-accent bg-accent/10' : 'border-line bg-bg'}`}>
                <div>
                  <UploadCloud size={34} className="mx-auto text-accent" />
                  <p className="mt-3 font-medium">Drag and drop a file here</p>
                  <p className="mt-1 text-sm text-muted">PDF, DOCX, TXT, JPG or PNG · up to {maxMb} MB</p>
                  <button type="button" className="btn-ghost mt-4" onClick={() => inputRef.current?.click()}>Browse files</button>
                  <input ref={inputRef} type="file" accept={ACCEPT} className="hidden" onChange={(e) => { pick(e.target.files?.[0]); e.target.value = '' }} />
                </div>
              </div>
            )
          ) : (
            <Field label="Message or document text">
              <textarea className="input min-h-[260px] resize-y font-sans leading-relaxed" value={text} onChange={(e) => setText(e.target.value)}
                placeholder="Paste the email, WhatsApp message or offer-letter text here…" maxLength={60000} />
            </Field>
          )}

          <div className="mt-5">
            <Field label="Company named in the offer (optional)" hint="Helps check whether email domains and links match that company.">
              <input className="input" value={company} onChange={(e) => setCompany(e.target.value)} placeholder="e.g. Infosys" maxLength={120} />
            </Field>
          </div>

          {error && <Banner tone="error" className="mt-5">{error}</Banner>}
          {busy && <Banner tone="info" className="mt-5">Reading the document and running the analysis… images and scans can take a few seconds.</Banner>}
          <button className="btn-primary mt-5 w-full py-3 sm:w-auto" disabled={busy}>
            {busy ? <Loader2 size={17} className="animate-spin" /> : <ScanSearch size={17} />} {busy ? 'Analysing…' : 'Analyse document'}
          </button>
        </div>

        <aside className="space-y-4">
          <div className="card p-5">
            <h2 className="font-semibold">What gets checked</h2>
            <ul className="mt-3 space-y-2 text-sm text-muted">
              {['Fees, deposits and payment requests', 'Sender email and domain', 'Links and shortened URLs', 'Salary and earnings claims', 'Guarantees and “no interview” promises', 'Pressure tactics and chat-app contact', 'Missing or placeholder details'].map((t) => <li key={t} className="flex gap-2"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />{t}</li>)}
            </ul>
          </div>
          <Banner tone="info">Uploaded files are analysed in memory and not stored. Only the result and a text excerpt are saved to your history, which you can delete any time.</Banner>
        </aside>
      </form>
    </>
  )
}
