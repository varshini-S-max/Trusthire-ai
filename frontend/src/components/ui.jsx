import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, CheckCircle2, Info, Loader2, ShieldCheck } from 'lucide-react'
import { LEVEL_BG } from '../lib/format.js'

export function Logo({ className = '' }) {
  return (
    <Link to="/" className={`inline-flex items-center gap-2.5 font-display text-lg font-extrabold tracking-tight ${className}`}>
      <span className="grid h-8 w-8 place-items-center rounded-lg bg-accent text-accent-ink"><ShieldCheck size={19} strokeWidth={2.4} /></span>
      TrustHire <span className="-ml-1.5 text-accent">AI</span>
    </Link>
  )
}

export const Spinner = ({ label = 'Loading…' }) => (
  <div className="flex items-center justify-center gap-2 py-16 text-sm text-muted" role="status">
    <Loader2 className="animate-spin" size={18} /> {label}
  </div>
)

export const RiskBadge = ({ level }) => (
  <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${LEVEL_BG[level] || 'bg-raised text-muted'}`}>{level} risk</span>
)

const TONES = {
  info: ['border-accent/30 bg-accent/10', Info, 'text-accent'],
  warn: ['border-medium/40 bg-medium/10', AlertTriangle, 'text-medium'],
  error: ['border-high/40 bg-high/10', AlertTriangle, 'text-high'],
  ok: ['border-low/40 bg-low/10', CheckCircle2, 'text-low'],
}
export function Banner({ tone = 'info', children, className = '' }) {
  const [cls, Icon, ic] = TONES[tone]
  return (
    <div role={tone === 'error' ? 'alert' : undefined} className={`flex gap-3 rounded-xl border p-3.5 text-sm leading-relaxed ${cls} ${className}`}>
      <Icon size={18} className={`mt-0.5 shrink-0 ${ic}`} />
      <div className="min-w-0">{children}</div>
    </div>
  )
}

export const PageHeader = ({ title, subtitle, actions }) => (
  <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
    <div>
      <h1 className="text-2xl font-bold sm:text-3xl">{title}</h1>
      {subtitle && <p className="mt-1 max-w-2xl text-sm text-muted">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
  </div>
)

export const EmptyState = ({ icon: Icon, title, text, action }) => (
  <div className="flex flex-col items-center px-6 py-12 text-center">
    <span className="mb-3 grid h-12 w-12 place-items-center rounded-2xl bg-raised text-muted"><Icon size={22} /></span>
    <h3 className="text-lg font-semibold">{title}</h3>
    <p className="mt-1 max-w-sm text-sm text-muted">{text}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
)

/** Circular 0-100 risk gauge; the ring fills when it appears (a response to the scan finishing). */
export function ScoreGauge({ score, level, size = 168 }) {
  const [shown, setShown] = useState(0)
  useEffect(() => { const t = setTimeout(() => setShown(score), 80); return () => clearTimeout(t) }, [score])
  const r = 54, c = 2 * Math.PI * r
  const stroke = { Low: 'stroke-low', Medium: 'stroke-medium', High: 'stroke-high' }[level] || 'stroke-accent'
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }} role="img" aria-label={`Risk score ${score} out of 100, ${level}`}>
      <svg viewBox="0 0 128 128" className="h-full w-full -rotate-90">
        <circle cx="64" cy="64" r={r} fill="none" strokeWidth="11" className="stroke-raised" />
        <circle cx="64" cy="64" r={r} fill="none" strokeWidth="11" strokeLinecap="round" className={stroke}
          strokeDasharray={c} strokeDashoffset={c - (c * shown) / 100} style={{ transition: 'stroke-dashoffset 1s cubic-bezier(.2,.7,.2,1)' }} />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">
        <div>
          <div className="font-display text-4xl font-extrabold leading-none">{score}</div>
          <div className="mt-1 text-xs font-medium text-muted">out of 100</div>
        </div>
      </div>
    </div>
  )
}

export const Field = ({ label, hint, children }) => (
  <label className="block">
    <span className="label">{label}</span>
    {children}
    {hint && <span className="mt-1 block text-xs text-muted">{hint}</span>}
  </label>
)
