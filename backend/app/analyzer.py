"""Rule-based + ML scam-risk analysis for job / internship documents.

Design principles
- Output is a *risk estimate* with evidence, never a confirmed finding.
- Every indicator carries the exact text snippet that triggered it.
- A company name or an official-looking domain is never treated as proof of authenticity.
"""
import re
from urllib.parse import urlparse

from . import company_kb as kb
from . import live as live_mod
from . import ml

DISCLAIMER = ("This is an automated risk assessment, not a legal or forensic finding. 'High risk' means the "
              "document shows patterns commonly seen in job scams (suspected fraud) - it is not confirmed fraud. "
              "A low score does not prove an offer is genuine. Always verify through the company's official channels.")

URL_RE = re.compile(r"(?i)\b((?:https?://|www\.)[^\s<>\"')\]]+|(?:bit\.ly|tinyurl\.com|t\.co|goo\.gl|cutt\.ly|rebrand\.ly|is\.gd|"
                    r"shorturl\.at|rb\.gy|wa\.me|t\.me|forms\.gle)/[^\s<>\"')\]]*)")
BARE_RE = re.compile(r"(?i)(?<![@\w./\-])((?:[a-z0-9][a-z0-9\-]{1,62}\.)+(?:co\.in|com|in|net|org|co|io|xyz|top|click|work|online|site|icu|buzz|info|biz|live|club|link|vip|shop|app|jobs|careers|cyou|rest))(?:/[^\s<>\"')\]]*)?(?![\w@\-])")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@([A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+)\b")
MONEY_RE = re.compile(r"(?i)(?:₹|\brs\.?|\binr\b|\busd\b|\$)\s*([\d][\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|lpa|k\b|/-)?")
LPA_RE = re.compile(r"(?i)\b(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?\s*per\s*annum|lacs?\s*per\s*annum)\b")
NEG_RE = re.compile(r"\b(?:no|not|never|without|don'?t|do not|doesn'?t|does not|zero|free of|nor|any)\s*$", re.I)

PAY_FEE = (r"(?:registration|processing|security|refundable|training|joining|onboarding|verification|application|"
           r"administrative|admin|document|kit|laptop|courier|insurance|certificate|interview|id\s*card|background\s*check|"
           r"course|placement)\s*(?:fee|fees|charges?|deposit|amount|cost)")
PAY_ACTION = r"(?:pay|deposit|transfer|send|remit)\s+(?:an?\s+|the\s+|a\s+sum\s+of\s+)?(?:amount\s+of\s+)?(?:₹|rs\.?|inr)\s*[\d,]+"
UPI = r"\b[\w.\-]{2,}@(?:ok(?:axis|hdfcbank|icici|sbi)|ybl|ibl|axl|paytm|upi|apl|fbl|pnb|barodampay|axisbank|sbi|icici|hdfcbank|postbank)\b"

# (key, category, title, weight, pattern, negatable, explanation)
RULES = [
 ("pay_fee", "Payment demand", "Fee or deposit mentioned", 0.6, PAY_FEE, True,
  "Genuine employers do not charge candidates for offers, training, kits or onboarding. 'Refundable' deposits are a classic scam tactic."),
 ("pay_action", "Payment demand", "Asks you to transfer money", 0.6, PAY_ACTION, True,
  "A request to pay money to secure a job or internship is the strongest single warning sign."),
 ("pay_upi", "Payment demand", "Personal UPI / wallet ID shared for payment", 0.5, UPI, False,
  "Payments to personal UPI IDs are hard to trace or reverse. Companies do not collect job-related payments this way."),
 ("pay_bank", "Payment demand", "Bank account details given for payment", 0.4,
  r"(?:pay|deposit|transfer)[^.\n]{0,60}(?:account\s*(?:no|number)|a/c|ifsc)", True,
  "Candidates should never need to deposit money into an account to obtain a job."),
 ("otp", "Sensitive data request", "Asks for OTP / PIN / password / CVV", 0.55,
  r"(?:share|send|provide|enter|tell|give|submit)[^.\n]{0,40}\b(?:otp|one[- ]time password|cvv|upi pin|atm pin|password|net ?banking)\b", True,
  "No recruiter needs your OTP, PIN or password. Sharing them lets criminals access your bank account."),
 ("bank_req", "Sensitive data request", "Asks for bank / card details", 0.4,
  r"(?:share|send|provide|submit|give)[^.\n]{0,40}(?:bank account|account number|debit card|credit card|atm card)", True,
  "Bank or card details should only be shared with a verified employer's payroll team after a confirmed, verified offer."),
 ("id_req", "Sensitive data request", "Requests identity documents", 0.2,
  r"(?:share|send|provide|submit|upload)[^.\n]{0,40}(?:aadhaar|aadhar|pan card|passport|voter id|driving licen[cs]e)", True,
  "ID documents are asked for at genuine onboarding, but sending them to an unverified recruiter risks identity theft."),
 ("guarantee", "Misleading claim", "Guaranteed job / income claim", 0.35,
  r"(?:100\s*%|guaranteed|assured|sure[- ]shot)\s*(?:job|placement|selection|offer|income|returns?|hiring)|guaranteed\s+(?:job|placement|selection)", True,
  "No legitimate employer can guarantee a job or income before assessing you."),
 ("no_interview", "Misleading claim", "Selection without interview or test", 0.35,
  r"(?:no|without)\s+(?:any\s+)?(?:interview|exam|test|written test|selection process)|direct\s+(?:selection|joining|placement|hiring)|selected\s+without", False,
  "Large companies run structured selection. 'No interview, direct joining' offers are a common lure."),
 ("wfh_noexp", "Misleading claim", "Work-from-home with no qualification needed", 0.25,
  r"work\s+from\s+home[\s\S]{0,200}no\s+(?:experience|qualification|skills?)\s+(?:required|needed)|no\s+(?:experience|qualification)\s+(?:required|needed)[\s\S]{0,200}work\s+from\s+home", False,
  "Easy remote work with no requirements and high pay is a frequent scam pitch."),
 ("task_scam", "Scam pattern", "Task-based / easy-money job pattern", 0.4,
  r"(?:like|subscribe|rate|review)\s+(?:and\s+)?(?:youtube|videos?|products?|hotels?|apps?)|(?:data entry|typing|copy[- ]paste|form filling|captcha)[^.\n]{0,80}(?:earn|income|per day|daily)|(?:earn|make)\s+(?:up to\s+)?(?:₹|rs\.?|inr)?\s*[\d,]+\s*(?:/|per\s+)(?:day|daily|week)", False,
  "Paid 'tasks' such as liking videos or typing are widely used to lure victims into paying or investing."),
 ("lottery", "Scam pattern", "Prize / lottery language in a job message", 0.4,
  r"\b(?:lottery|lucky draw|prize money|you have won|bonus claim)\b", False,
  "Job offers do not involve prizes or lucky draws."),
 ("crypto", "Scam pattern", "Crypto / investment angle", 0.3,
  r"\b(?:crypto|bitcoin|usdt|forex|stock trading|investment)\b[^.\n]{0,80}(?:earn|profit|returns?|task)", False,
  "Jobs that involve investing your own money are almost always scams."),
 ("urgency", "Pressure tactics", "Pressure / urgency language", 0.2,
  r"(?:within|in)\s+(?:the\s+next\s+)?(?:24|12|48|2|3)\s*(?:hours|hrs)|\burgent(?:ly)?\b|\bimmediate(?:ly)?\b|last\s+(?:date|chance)|offer\s+(?:will\s+)?expires?|\bhurry\b|act\s+now|limited\s+(?:seats|slots|vacancies)|today\s+only|final\s+warning", False,
  "Scammers rush victims so they do not have time to verify."),
 ("chat_channel", "Contact channel", "Hiring handled through WhatsApp / Telegram", 0.3,
  r"(?:contact|message|text|reach|chat|connect|join|reply|apply)[^.\n]{0,40}(?:whatsapp|telegram|signal)|(?:whatsapp|telegram)\s*(?:no\.?|number|id|group|channel|link)|interview[^.\n]{0,40}(?:whatsapp|telegram|chat)", False,
  "Established companies use official email and portals for offers and interviews, not personal chat apps."),
 ("placeholder", "Document inconsistencies", "Template placeholders left in text", 0.3,
  r"\[(?:name|company|date|candidate|your|insert)[^\]]*\]|\{\{.*?\}\}|\bx{4,}\b|lorem ipsum|<company[^>]*>", False,
  "Unfilled placeholders suggest a copy-pasted or forged template."),
 ("generic_salutation", "Document inconsistencies", "Generic salutation instead of your name", 0.1,
  r"\bdear\s+(?:candidate|applicant|student|user|sir\s*/\s*madam|sir|madam|job\s*seeker)\b", False,
  "Individual offer letters normally address you by name (a weak signal on its own)."),
]


def _snip(text: str, m, pad: int = 50) -> str:
    s, e = max(0, m.start() - pad), min(len(text), m.end() + pad)
    out = re.sub(r"\s+", " ", text[s:e]).strip()
    return ("…" if s > 0 else "") + out + ("…" if e < len(text) else "")


def _sev(w: float) -> str:
    return "critical" if w >= 0.5 else "high" if w >= 0.3 else "medium" if w >= 0.15 else "low"


def _num(val: str, unit: str) -> float:
    n = float(val.replace(",", ""))
    u = (unit or "").lower()
    if u.startswith(("lakh", "lac", "lpa")):
        n *= 100_000
    elif u == "k":
        n *= 1_000
    return n


def _salary_indicators(text: str, add):
    """Heuristic checks for unrealistic earnings claims. Thresholds are conservative on purpose."""
    low = text.lower()
    is_intern = bool(re.search(r"\bintern(?:ship)?\b|\btrainee\b|\bstipend\b", low))
    is_fresher = bool(re.search(r"\bfresher|entry[- ]level|no experience|graduate trainee|campus", low))
    amounts = []
    for m in MONEY_RE.finditer(text):
        ctx = low[max(0, m.start() - 70): m.end() + 70]
        if re.search(r"fee|deposit|charges?|refund|security|kit|courier", ctx[:80]):
            continue
        if not re.search(r"salary|stipend|ctc|package|earn|income|paid|pay\b|compensation|remuneration|per month|monthly|per day|daily|lpa", ctx):
            continue
        amount = _num(m.group(1), m.group(2))
        period = ("day" if re.search(r"per day|/day|daily|a day", ctx) else
                  "week" if re.search(r"per week|weekly|/week", ctx) else
                  "year" if re.search(r"lpa|per annum|annual|a year|per year|ctc|package", ctx) or (m.group(2) or "").lower().startswith(("lakh", "lac", "lpa")) else
                  "month")
        monthly = {"day": amount * 26, "week": amount * 4.3, "month": amount, "year": amount / 12}[period]
        amounts.append({"text": m.group(0).strip(), "amount": amount, "period": period, "monthly_equivalent": round(monthly)})
        if period in ("day", "week") and amount >= 1500 and re.search(r"earn|income|make", ctx):
            add("salary_daily", "Salary / earnings claim", "Unusually high daily/weekly earnings claim", 0.35, _snip(text, m),
                "Promises of high daily earnings for simple work are a hallmark of task and advance-fee scams.")
        elif is_intern and monthly > 100_000:
            add("salary_intern", "Salary / earnings claim", "Very high internship stipend", 0.25, _snip(text, m),
                "Stipends above ₹1,00,000/month are very rare for interns. Some top firms do pay well, so verify directly.")
        elif (is_fresher or is_intern) and monthly * 12 > 3_000_000:
            add("salary_fresher", "Salary / earnings claim", "Very high pay for a fresher / entry-level role", 0.25, _snip(text, m),
                "Packages above ₹30 LPA for freshers exist at a few firms but are unusual - confirm through official channels.")
    for m in LPA_RE.finditer(text):
        val = float(m.group(1)) * 100_000
        if (is_fresher or is_intern) and val > 3_000_000:
            add("salary_lpa", "Salary / earnings claim", "Very high pay for a fresher / entry-level role", 0.25, _snip(text, m),
                "Packages above ₹30 LPA for freshers exist at a few firms but are unusual - confirm through official channels.")
    return amounts


def _extract_hosts(text: str, extra_links):
    hosts = {}
    raws = list(URL_RE.findall(text)) + [m.group(0) for m in BARE_RE.finditer(text)] + list(extra_links or [])
    for raw in raws:
        raw = raw.rstrip(".,;:!?")
        u = raw if re.match(r"(?i)https?://", raw) else "http://" + raw
        try:
            host = (urlparse(u).hostname or "").lower()
        except ValueError:
            continue
        if "." in host and host not in hosts:
            hosts[host] = {"value": raw, "https": not raw.lower().startswith("http://")}
    return hosts


def analyze(text: str, links=None, claimed_company: str = "", live_checks: bool = False) -> dict:
    text = text.strip()
    inds, positives = [], []
    seen_keys = set()

    def add(key, category, title, weight, evidence, explanation):
        if (key, evidence[:40]) in seen_keys:
            return
        seen_keys.add((key, evidence[:40]))
        inds.append({"id": f"{key}-{len(inds)+1}", "key": key, "category": category, "title": title,
                     "weight": round(weight, 2), "severity": _sev(weight), "evidence": evidence,
                     "explanation": explanation})

    # ---- 1. pattern rules
    for key, cat, title, weight, pattern, negatable, expl in RULES:
        for m in re.finditer(pattern, text, re.I):
            if negatable and NEG_RE.search(text[max(0, m.start() - 30): m.start()]):
                continue
            add(key, cat, title, weight, _snip(text, m), expl)
            break  # one finding per rule keeps the report readable

    # ---- 2. company context
    low = text.lower()
    company, match_type = (kb.find_company(claimed_company) if claimed_company.strip() else (None, "none"))
    mentioned = kb.find_companies_in_text(text)
    if company is None and mentioned:
        company = mentioned[0][0]
    offerish = bool(re.search(r"offer letter|appointment letter|internship|joining|selected|congratulations|letter of intent|shortlisted", low))

    # ---- 3. emails
    emails = []
    for m in EMAIL_RE.finditer(text):
        domain, local = m.group(1).lower(), m.group(0).split("@")[0].lower()
        if any(e["value"].lower() == m.group(0).lower() for e in emails):
            continue
        before = low[max(0, m.start() - 60): m.start()]
        candidate_ctx = bool(re.search(r"(?:(?:^|\n)\s*(?:to|cc|bcc)\s*:|your e-?mail(?: id| address)?\s*:?|registered e-?mail(?: id)?\s*:?|candidate(?:'s)? e-?mail(?: id)?\s*:?)\s*$", before))
        d = kb.classify_domain(domain, company)
        d["suspicious_tld"] = kb.has_suspicious_tld(domain)
        emails.append({"value": m.group(0), "domain": domain, **{k: d[k] for k in ("relation", "company", "note", "suspicious_tld")}})
        rel, snip = d["relation"], _snip(text, m, 40)
        hr_like = bool(re.search(r"hr|recruit|career|hiring|talent|jobs?|offer|admin|support|team|onboard|info", local)) or \
                  bool(re.search(r"hr|recruit|career|hiring|talent|offer|contact|reply|reach|apply|from|team|send", before))
        if rel == "lookalike":
            add("email_lookalike", "Email domain", f"Email domain imitates {d['company']}", 0.5, snip,
                f"{domain} is not an official {d['company']} domain but resembles it - a typical impersonation technique.")
        elif rel == "freemail" and not candidate_ctx and (hr_like or company):
            w = 0.35 if (company or offerish) else 0.15
            add("email_freemail", "Email domain", "Recruiter / HR contact uses a free email provider", w, snip,
                "Real companies send offers from their own domain, not Gmail/Yahoo/Outlook addresses."
                + (f" The document names {company['name']}, whose staff use company email." if company else ""))
        elif rel == "official":
            if company and d["company"] != company["name"]:
                add("email_mismatch", "Email domain", f"Email belongs to {d['company']} but document names {company['name']}", 0.4, snip,
                    "The sender domain and the company named in the document do not match.")
            else:
                positives.append(f"Email {m.group(0)} uses a domain consistent with {d['company']} (emails can still be spoofed).")
        elif rel == "hosting_platform":
            add("email_hosting", "Email domain", "Email on a generic hosting domain", 0.15, snip, d["note"])
        elif rel == "unrelated":
            if company:
                add("email_unrelated", "Email domain", f"Email domain does not match {company['name']}", 0.3, snip,
                    f"{domain} is not one of {company['name']}'s known domains ({', '.join(company['domains'])}). "
                    "It could be a subsidiary/recruiting partner, but verify before trusting it.")
            if d["suspicious_tld"]:
                add("email_tld", "Email domain", "Email uses a domain ending often abused in scams", 0.25, snip,
                    f".{domain.rsplit('.',1)[-1]} domains are cheap and frequently used for throwaway scam sites.")

    # ---- 4. links
    link_hosts = _extract_hosts(text, links)
    link_info = []
    email_domains = {e["domain"] for e in emails}
    for host, info in link_hosts.items():
        if host in email_domains and "@" in text and f"@{host}" in text and not re.search(rf"(?i)https?://{re.escape(host)}|www\.{re.escape(host)}", text):
            continue
        d = kb.classify_domain(host, company)
        sus_tld = kb.has_suspicious_tld(host)
        raw_ip = bool(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host))
        link_info.append({"value": info["value"], "host": host, "relation": "ip_address" if raw_ip else d["relation"],
                          "company": d["company"], "note": "Raw IP address instead of a domain name." if raw_ip else d["note"],
                          "https": info["https"], "suspicious_tld": sus_tld})
        ev = info["value"]
        if raw_ip:
            add("link_ip", "Suspicious link", "Link points to a raw IP address", 0.35, ev, "Legitimate career pages use domain names.")
        elif host.startswith("xn--") or ".xn--" in host:
            add("link_punycode", "Suspicious link", "Link uses an internationalised (punycode) domain", 0.35, ev,
                "Look-alike characters from other alphabets are used to imitate real brands.")
        elif d["relation"] == "lookalike":
            add("link_lookalike", "Suspicious link", f"Link imitates {d['company']}", 0.5, ev, d["note"])
        elif d["relation"] == "shortener":
            add("link_shortener", "Suspicious link", "Shortened link hides the destination", 0.25, ev, d["note"])
        elif d["relation"] == "chat_link":
            add("link_chat", "Contact channel", "Link moves the conversation to a chat app", 0.3, ev,
                "Official hiring processes do not run through personal WhatsApp/Telegram chats.")
        elif d["relation"] == "hosting_platform":
            add("link_hosting", "Suspicious link", "Link goes to a generic form / hosting platform", 0.15, ev,
                "Anyone can create pages here, so it says nothing about the company.")
        elif d["relation"] == "official":
            positives.append(f"Link {host} is consistent with a known official domain of {d['company']} (still verify the page itself).")
        elif sus_tld:
            add("link_tld", "Suspicious link", "Link uses a domain ending often abused in scams", 0.25, ev,
                f".{host.rsplit('.',1)[-1]} domains are cheap and frequently used for throwaway scam sites.")
        elif company:
            add("link_unrelated", "Suspicious link", f"Link domain does not match {company['name']}", 0.2, ev, d["note"])
        if not info["https"] and d["relation"] not in ("official",) and not raw_ip:
            add("link_http", "Suspicious link", "Link is not encrypted (http)", 0.1, ev, "Legitimate portals that collect personal data use HTTPS.")

    # ---- 5. salary
    amounts = _salary_indicators(text, add)

    # ---- 6. document quality (only for offer-like documents)
    if offerish and len(text) > 120:
        if not re.search(r"regards|sincerely|yours (?:faithfully|truly|sincerely)|authori[sz]ed signatory|signature|hr manager|human resources|talent acquisition|recruit", low):
            add("no_signoff", "Document inconsistencies", "No sign-off or authorised signatory", 0.1, "(no closing / signatory text found)",
                "Formal letters normally end with a named, authorised signatory. Missing details can indicate a forged or hastily built document.")
        if not re.search(r"\b\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", low):
            add("no_date", "Document inconsistencies", "No dates mentioned", 0.08, "(no date found)",
                "Genuine offers state issue and joining dates.")
    caps = re.findall(r"\b[A-Z]{4,}\b", text)
    if len(text.split()) > 40 and (len(caps) / max(1, len(text.split())) > 0.12 or text.count("!!") >= 2):
        add("shouting", "Document inconsistencies", "Excessive capital letters / exclamation marks", 0.08, "(formatting pattern)",
            "Professional correspondence is rarely written in this style.")

    # ---- 7. optional live checks
    live_results = []
    if live_checks:
        doms = []
        for d in [*(e["domain"] for e in emails), *link_hosts]:
            r = kb.registrable(d)
            if r not in doms and r not in kb.FREEMAIL and kb.classify_domain(r)["relation"] not in ("official",):
                doms.append(r)
        for dom in doms[:5]:
            r = live_mod.check_domain(dom)
            live_results.append(r)
            if r["resolves"] is False:
                add("live_dns", "Email domain", f"Domain {dom} does not resolve", 0.2, dom, "The domain has no DNS records - it may be fake or abandoned.")
            if r["age_days"] is not None and r["age_days"] < 90:
                add("live_age", "Email domain", f"Domain {dom} was registered {r['age_days']} days ago", 0.35, dom,
                    "Scam domains are typically very new. Established employers have long-registered domains.")
            elif r["age_days"] is not None and r["age_days"] < 365:
                add("live_age", "Email domain", f"Domain {dom} is less than a year old", 0.15, dom, "Fairly new domain - treat with caution.")

    # ---- 8. scoring (noisy-OR, max 2 strongest per category so repeats do not pile up)
    by_cat = {}
    for i in inds:
        by_cat.setdefault(i["category"], []).append(i["weight"])
    surv = 1.0
    for ws in by_cat.values():
        for w in sorted(ws, reverse=True)[:2]:
            surv *= (1 - w)
    rule_score = round(100 * (1 - surv))
    p = ml.predict(text)
    score = round(0.8 * rule_score + 0.2 * p * 100) if p is not None else rule_score
    score = max(0, min(100, score))
    level = "High" if score >= 60 else "Medium" if score >= 30 else "Low"
    status = {"High": "suspected_fraud", "Medium": "needs_verification", "Low": "no_strong_indicators"}[level]
    label = {"High": "High risk - suspected fraud (not confirmed)", "Medium": "Medium risk - verify before proceeding",
             "Low": "Low risk - no strong scam indicators found"}[level]

    inds.sort(key=lambda i: -i["weight"])
    cats = list(dict.fromkeys(i["category"] for i in inds))
    if level == "High":
        summary = f"{len(inds)} warning signs found, mainly: {', '.join(cats[:3])}. This combination is typical of job scams."
    elif level == "Medium":
        summary = f"{len(inds)} warning sign(s) found ({', '.join(cats[:3])}). Not conclusive - verify the sender and company independently."
    else:
        summary = ("No strong scam indicators were detected." if not inds else
                   f"Only minor signals found ({', '.join(cats[:2])}). ") + " This does not prove the offer is genuine - still verify it."

    cname = company["name"] if company else None
    recs = []
    if any(i["category"] == "Payment demand" for i in inds):
        recs.append("Do NOT pay anything. Genuine employers never charge candidates for jobs, training, kits or verification.")
    if any(i["category"] == "Sensitive data request" for i in inds):
        recs.append("Never share OTPs, PINs, passwords or card details. Share ID documents only with an employer you have verified.")
    if any(i["category"] == "Email domain" for i in inds):
        recs.append("Look up the company's official website yourself (don't use links in the message) and contact HR via the details published there.")
    if any(i["category"] == "Suspicious link" for i in inds):
        recs.append("Do not click the links or enter personal information on them. Open the company's careers page by typing its address.")
    if any(i["category"] in ("Contact channel", "Pressure tactics") for i in inds):
        recs.append("Be wary of pressure to respond quickly or to move to WhatsApp/Telegram. Take time to verify.")
    if company:
        recs.append(f"Confirm this specific offer on {company['name']}'s official careers site: {company['careers']}")
    else:
        recs.append("Verify the company: official website, registration (MCA), LinkedIn page, employee reviews, and how long it has existed.")
    recs.append("Ask for the recruiter's official company email and a verifiable interview process; check with your college placement cell.")
    if level in ("High", "Medium"):
        recs.append("If you lost money or shared banking details, call your bank immediately, dial 1930 (India cyber-fraud helpline) and report at cybercrime.gov.in.")
    if not positives and not inds:
        positives.append("No payment demands, sensitive-data requests or suspicious links were detected.")

    return {
        "score": score, "level": level, "status": status, "label": label, "summary": summary, "disclaimer": DISCLAIMER,
        "rule_score": rule_score,
        "ml": {"available": p is not None, "probability": None if p is None else round(p, 3), **{k: v for k, v in ml.info().items() if k in ("trained_on", "note")}},
        "indicators": inds, "positive_signals": positives,
        "entities": {"emails": emails, "links": link_info, "amounts": amounts[:8]},
        "company": ({**kb.public_company(company), "detected_from": "your input" if claimed_company.strip() and match_type != "none" else "document text"} if company else None),
        "live_checks": live_results, "recommendations": recs, "word_count": len(text.split()),
    }
