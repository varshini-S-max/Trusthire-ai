import { Link } from 'react-router-dom'
import { PageHeader } from '../components/ui.jsx'

const Block = ({ title, children }) => <section className="card p-5 sm:p-6"><h2 className="text-lg font-semibold">{title}</h2><div className="mt-3 space-y-3 text-sm leading-relaxed text-muted">{children}</div></section>

export default function About() {
  return (
    <>
      <PageHeader title="About TrustHire AI" subtitle="A scam-risk checker for job and internship offers — built to be transparent about what it knows and what it doesn’t." />
      <div className="grid max-w-3xl gap-5">
        <Block title="How the risk score works">
          <p>Each document is converted to text (PDF/DOCX/TXT directly, images with OCR). A rule engine looks for fee demands, sensitive-data requests, sender-domain problems, risky links, unrealistic earnings, guarantees, pressure tactics and missing details. Every finding is shown with the exact text that triggered it.</p>
          <p>Findings are combined into a 0–100 rule score. A small machine-learning model (TF-IDF + logistic regression) adds a second opinion worth 20%. If the model is unavailable, the rule score is used alone.</p>
          <ul className="list-inside list-disc"><li><b className="text-low">Low (0–29)</b>: no strong indicators found</li><li><b className="text-medium">Medium (30–59)</b>: suspicious — verify before proceeding</li><li><b className="text-high">High (60–100)</b>: suspected fraud</li></ul>
        </Block>
        <Block title="What it cannot do">
          <p><b className="text-ink">It cannot confirm fraud or authenticity.</b> “High risk” means the document matches common scam patterns. Only the company, your bank or law enforcement can confirm fraud — and a low score never proves an offer is real.</p>
          <p>A real company name does not make an offer genuine. A matching email domain is shown as “consistent with”, because email senders can be spoofed and accounts can be hacked.</p>
          <p>The company list is small and hand-curated and may be outdated. The ML model is trained on a small seed dataset and is only a secondary signal. OCR can misread images. Live domain checks (DNS and registration age) work only if enabled and the server has internet access.</p>
        </Block>
        <Block title="If you think you have been scammed">
          <p>Stop all payments and do not share OTPs. Call your bank immediately, dial <b className="text-ink">1930</b> (India’s cyber-fraud helpline) and file a report at <b className="text-ink">cybercrime.gov.in</b>. Inform your college placement cell.</p>
        </Block>
        <Block title="Try it with the sample files">
          <p>The project’s <code className="rounded bg-raised px-1.5 py-0.5">samples/</code> folder contains fictional test documents: a scam letter, a legitimate-style offer, a suspicious email, an official-domain invite, a PDF, a DOCX and two images. <Link to="/scan" className="font-medium text-accent">Scan one now</Link>.</p>
        </Block>
        <Block title="Built with">
          <p>React, Vite, Tailwind CSS and Recharts on the front end; Python FastAPI, SQLite, scikit-learn, pypdf, python-docx and Tesseract OCR on the back end.</p>
        </Block>
      </div>
    </>
  )
}
