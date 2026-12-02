# TrustHire AI – Job & Internship Scam Detector

Upload an offer letter, internship confirmation, recruiter email or job description (PDF, DOCX, TXT, JPG, PNG) and get a **0–100 risk score**, **Low / Medium / High** level, the **exact text evidence** behind every warning, and **safety recommendations**.

> **Honesty rules built into the product**
> - A real company name does **not** make an offer genuine. TrustHire never labels an offer or company "verified".
> - "High risk" means **suspected** fraud, never **confirmed** fraud.
> - A matching email domain is shown only as "consistent with a known domain" (email can be spoofed).
> - A low score never proves an offer is real.

## Features
| Area | What it does |
|---|---|
| Company check | Compares a company name, recruiter email and link with known official domains (TCS, Infosys, Wipro, Accenture, Google, Microsoft, Amazon, IBM + 17 more). Detects look-alike / typo-squatted domains (`infosys-careers.xyz`, `micros0ft.com`). |
| Upload | PDF, DOCX, TXT, JPG, PNG (OCR for images/scanned PDFs) or pasted text. Type, size and file-signature validation. |
| Detection | Fees/deposits, UPI IDs, OTP/PIN/bank-detail requests, free-mail HR, look-alike domains, shortened/IP/odd-TLD links, unrealistic salary/earning claims, "guaranteed / no interview", task-scam and lottery patterns, urgency, WhatsApp/Telegram-only contact, placeholders, missing sign-off. |
| Scoring | Noisy-OR of rule findings (80%) + ML text classifier (20%). Falls back to rules-only if scikit-learn is unavailable. |
| Dashboard | Stat cards, 14-day activity chart, risk donut, top warning categories, recent scans. |
| History | Search, filter, open, delete, clear all. Results page can print or export JSON. |
| UI | React + Tailwind, **Light / Dark / System** themes (saved), responsive sidebar layout. |
| Optional live checks | DNS + domain-registration age (RDAP). Off by default. |

## Stack
React 18 · Vite · Tailwind CSS 3 · Recharts · React Router — Python FastAPI · SQLite · scikit-learn · pypdf · python-docx · Pillow + Tesseract OCR.

## Project layout
```
trusthire-ai/
├── backend/
│   ├── app/            main.py (API), analyzer.py, company_kb.py, extraction.py, ml.py, db.py, security.py, live.py, config.py
│   ├── app/data/       companies.json (editable reference list)
│   ├── scripts/        train_model.py, make_samples.py
│   ├── tests/          test_core.py, test_api.py
│   ├── requirements.txt  .env.example
├── frontend/           Vite + React app (src/pages, components, context, lib)
├── samples/            8 fictional test documents
└── README.md
```

## Prerequisites
- Python **3.10+**, Node.js **18+**
- **Tesseract OCR** (only needed for JPG/PNG/scanned PDFs):
  - Windows: install from <https://github.com/UB-Mannheim/tesseract/wiki>, then set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `backend/.env`
  - macOS: `brew install tesseract` · Ubuntu/Debian: `sudo apt install tesseract-ocr`

## Run it (development)
**1. Backend** (terminal 1)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# generate a secret and paste it as SECRET_KEY in .env:
python -c "import secrets; print(secrets.token_urlsafe(48))"
uvicorn app.main:app --reload --port 8000
```
API docs: <http://127.0.0.1:8000/docs>. The SQLite database and ML model are created automatically on first start.

**2. Frontend** (terminal 2)
```bash
cd frontend
npm install
npm run dev
```
Open <http://localhost:5173>, create an account, and scan files from `samples/`.

## Run as a single server (production-style)
```bash
cd frontend && npm install && npm run build      # creates frontend/dist
cd ../backend && uvicorn app.main:app --host 0.0.0.0 --port 8000
```
FastAPI serves the built app and the API at <http://localhost:8000>. Set a real `SECRET_KEY` and restrict `CORS_ORIGINS`.

## Configuration (`backend/.env`)
| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs login tokens. **Set it.** If empty, a temporary key is used and logins reset on restart. |
| `DATABASE_PATH` | SQLite file (default `backend/data/trusthire.db`) |
| `CORS_ORIGINS` | Comma-separated allowed origins |
| `MAX_UPLOAD_MB` | Upload limit (default 8) |
| `TOKEN_TTL_HOURS` | Login lifetime (default 72) |
| `ENABLE_LIVE_CHECKS` | `true` enables DNS + RDAP domain-age checks (needs internet) |
| `TESSERACT_CMD` | Path to tesseract if not on PATH |

`frontend/.env.example` has the optional `VITE_API_URL`. No API keys are required or hard-coded anywhere.

## Sample documents (`samples/`)
All fictional. Expected results with the default setup:
| File | Expected |
|---|---|
| `01_scam_offer_letter_tcs_impersonation.txt` | High (~95) – fee, UPI, look-alike link, free-mail, no interview |
| `02_legit_style_internship_offer.txt` | Low |
| `03_suspicious_recruiter_email.txt` | Medium – Gmail "Infosys" recruiter, ID request, urgency |
| `04_official_domain_assessment_invite.txt` | Low – shows the "consistent with official domain, still not proof" note |
| `05_work_from_home_task_scam.pdf` | High – PDF extraction |
| `06_fake_internship_confirmation.docx` | High – DOCX, look-alike email and link |
| `07_scam_offer_screenshot.png` | High – OCR |
| `08_legit_style_letter_scan.jpg` | Low – OCR |

## Tests
```bash
cd backend
python -m unittest discover -s tests -v
```
`test_core.py` covers analysis, company/domain logic, extraction validation, hashing/tokens and the database. `test_api.py` exercises every endpoint through FastAPI's TestClient and is skipped automatically if FastAPI/httpx aren't installed.

## API summary
All except `/api/health`, `/api/auth/register` and `/api/auth/login` need `Authorization: Bearer <token>`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login` | Create account / sign in |
| GET/PUT/DELETE | `/api/auth/me`, `/api/auth/profile`, `/api/auth/password`, `/api/auth/account` | Account management |
| GET | `/api/companies` | Reference company list |
| POST | `/api/company/verify` | `{company, email?, url?}` cross-check |
| POST | `/api/analyze` | multipart: `file` or `text`, optional `company` |
| GET/DELETE | `/api/scans`, `/api/scans/{id}` | History |
| GET | `/api/stats` | Dashboard data |

## Customising
- **Add companies:** edit `backend/app/data/companies.json` (name, aliases, official domains, careers URL).
- **Tune rules/weights:** `RULES` table in `backend/app/analyzer.py`.
- **Improve the ML model:** it ships with a tiny seed set (44 messages), used only as a 20% signal. Collect your own labelled data (`text,label` CSV, 1 = scam) and run `python scripts/train_model.py --csv data.csv`.

## Limitations (please read)
- Heuristic risk estimation; it will produce false positives and false negatives.
- The company/domain list is small, hand-curated and can be outdated; unknown ≠ fake.
- OCR can misread text; check the "Extracted text" panel on the results page.
- Uploaded files are processed in memory and not stored; the result and an 8,000-character text excerpt are saved to the user's history (deletable in the app).
- No rate limiting or email verification is included — add them before public deployment.

If you lose money to a job scam in India: call **1930** and report at **cybercrime.gov.in**.
