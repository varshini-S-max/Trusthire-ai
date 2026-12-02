import { Link } from 'react-router-dom'
import { ArrowRight, Building2, FileSearch, Gauge, History, IndianRupee, Link2, Mail, ScanText, ShieldAlert } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import ThemeToggle from '../components/ThemeToggle.jsx'
import { Logo } from '../components/ui.jsx'

const FEATURES = [
  [FileSearch, 'PDF, DOCX, TXT, JPG, PNG', 'Upload offer letters, internship confirmations, recruiter emails or job descriptions. Screenshots are read with OCR.'],
  [IndianRupee, 'Payment & data demands', 'Fees, “refundable” deposits, UPI IDs, requests for OTPs, bank details or ID documents.'],
  [Mail, 'Sender domain checks', 'Free-mail recruiters, look-alike domains such as infosys-careers.xyz, and mismatches with the company named.'],
  [Link2, 'Link inspection', 'Shortened links, raw IPs, abused domain endings, look-alike brand URLs and generic form pages.'],
  [Gauge, 'Risk score with reasons', 'A 0–100 score, Low / Medium / High, and the exact text that triggered each warning.'],
  [Building2, 'Company reference check', 'Compare a company name, email domain or link against its known official domains.'],
]

function SampleLetter() {
  const Hit = ({ children, tone = 'high' }) => (
    <mark className={`rounded px-0.5 ${tone === 'high' ? 'bg-high/20 text-ink underline decoration-high decoration-2 underline-offset-2' : 'bg-medium/25 text-ink underline decoration-medium decoration-2 underline-offset-2'}`}>{children}</mark>
  )
  return (
    <div className="card relative overflow-hidden p-5 sm:p-6" aria-label="Illustrative sample analysis">
      <div className="mb-3 flex items-center justify-between text-xs text-muted">
        <span>Illustrative sample — not a real scan</span>
        <span className="rounded-full bg-high/15 px-2.5 py-0.5 font-semibold text-high">Risk 95 · High</span>
      </div>
      <div className="rounded-xl border border-line bg-bg p-4 font-sans text-[13px] leading-7 sm:text-sm sm:leading-7">
        <p className="font-semibold">TCS – HR Department</p>
        <p className="mt-2">Dear Candidate, you are selected as Software Trainee. <Hit tone="amber">No interview, direct joining.</Hit></p>
        <p className="mt-2">To confirm your offer, <Hit>pay Rs 2,500 as refundable security deposit</Hit> <Hit tone="amber">within 24 hours</Hit>.</p>
        <p className="mt-2">Send your documents to <Hit>hr.tcs2026@gmail.com</Hit> or apply at <Hit>tcs-careers-india.xyz</Hit></p>
      </div>
      <ul className="mt-4 space-y-2 text-sm">
        {[['Fee demanded before joining', 'high'], ['Recruiter uses a free email address', 'high'], ['Link imitates TCS but is not a TCS domain', 'high'], ['Selection with no interview · time pressure', 'amber']].map(([t, tone]) => (
          <li key={t} className="flex items-start gap-2.5">
            <ShieldAlert size={16} className={`mt-0.5 shrink-0 ${tone === 'high' ? 'text-high' : 'text-medium'}`} /> {t}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function Landing() {
  const { user } = useAuth()
  const cta = user ? '/dashboard' : '/login'
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-4 sm:px-6">
        <Logo />
        <nav className="hidden items-center gap-6 text-sm text-muted md:flex">
          <a href="#features" className="hover:text-ink">Features</a>
          <a href="#how" className="hover:text-ink">How it works</a>
          <a href="#honesty" className="hover:text-ink">What it can’t do</a>
        </nav>
        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Link to={cta} className="btn-primary hidden sm:inline-flex">{user ? 'Open dashboard' : 'Sign in'}</Link>
        </div>
      </header>

      <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 pb-16 pt-8 sm:px-6 lg:grid-cols-[1.05fr_.95fr] lg:pt-14">
        <div className="animate-rise">
          <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted">
            <ScanText size={14} className="text-accent" /> Built for students and freshers
          </p>
          <h1 className="text-4xl font-extrabold leading-[1.05] sm:text-5xl lg:text-6xl">Check the offer before you pay, share or sign.</h1>
          <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted">
            Upload an offer letter, internship confirmation or recruiter email. TrustHire AI highlights the lines, emails and links that look like fraud — and is upfront about what it cannot confirm.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to={cta} className="btn-primary px-5 py-3 text-base">Scan a document <ArrowRight size={18} /></Link>
            <a href="#how" className="btn-ghost px-5 py-3 text-base">See how it works</a>
          </div>
          <p className="mt-4 text-xs text-muted">Free to run locally. A risk estimate, not a verdict — always verify with the company directly.</p>
        </div>
        <div className="animate-rise [animation-delay:.12s]"><SampleLetter /></div>
      </section>

      <section id="features" className="border-y border-line bg-surface/60 py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="max-w-2xl text-3xl font-bold">What it looks for in a job offer</h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map(([Icon, title, text]) => (
              <div key={title} className="card p-5">
                <span className="mb-3 grid h-10 w-10 place-items-center rounded-xl bg-accent/15 text-accent"><Icon size={20} /></span>
                <h3 className="font-semibold">{title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="how" className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <h2 className="text-3xl font-bold">From upload to evidence in four steps</h2>
        <ol className="mt-8 grid gap-4 md:grid-cols-4">
          {[['Upload or paste', 'Drop a file or paste the message text. Add the company named in the offer, if you know it.'],
            ['Extract the text', 'PDFs, Word files and text are parsed; images and scans are read with OCR.'],
            ['Analyse', 'Rules inspect payments, sender, links and claims; a small ML model adds a second opinion.'],
            ['Review the evidence', 'See the score, each warning with the matching text, and safer next steps.']].map(([t, d], i) => (
            <li key={t} className="card p-5">
              <span className="font-display text-sm font-bold text-accent">Step {i + 1}</span>
              <h3 className="mt-1 font-semibold">{t}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-muted">{d}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="honesty" className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
        <div className="card grid gap-6 p-6 sm:p-8 md:grid-cols-[1fr_1.2fr]">
          <h2 className="text-2xl font-bold sm:text-3xl">Honest by design</h2>
          <ul className="space-y-3 text-sm leading-relaxed text-muted">
            <li><b className="text-ink">A real company name proves nothing.</b> Scammers impersonate TCS, Infosys, Google and others every day.</li>
            <li><b className="text-ink">“High risk” means suspected fraud, not confirmed fraud.</b> Only the company, your bank or the police can confirm.</li>
            <li><b className="text-ink">We never mark an offer “verified”.</b> A matching email domain is shown as consistent, with a reminder that email can be spoofed.</li>
            <li><b className="text-ink">The company list is small and curated</b> and may be out of date. Always use the official careers site.</li>
          </ul>
        </div>
      </section>

      <footer className="border-t border-line py-8 text-center text-sm text-muted">
        <p>© {new Date().getFullYear()} TrustHire AI · If you lost money to a job scam in India, call 1930 and report at cybercrime.gov.in</p>
        <p className="mt-2"><Link to="/about" className="hover:text-ink">About &amp; limitations</Link> · <Link to={cta} className="hover:text-ink">{user ? 'Dashboard' : 'Sign in'}</Link></p>
      </footer>
    </div>
  )
}
