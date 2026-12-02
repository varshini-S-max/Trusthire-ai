"""Curated company/domain knowledge base + domain classification.

IMPORTANT: this is a small, hand-curated list that may be incomplete or outdated. A domain
match means "consistent with the company's known domains" - it never proves an offer is genuine,
because email senders can be spoofed and accounts can be compromised.
"""
import difflib
import json
import re
from pathlib import Path

COMPANIES = json.loads((Path(__file__).parent / "data" / "companies.json").read_text(encoding="utf-8"))

FREEMAIL = {"gmail.com", "googlemail.com", "yahoo.com", "yahoo.in", "yahoo.co.in", "ymail.com", "outlook.com",
            "hotmail.com", "live.com", "msn.com", "rediffmail.com", "proton.me", "protonmail.com", "icloud.com",
            "aol.com", "mail.com", "gmx.com", "yandex.com", "zohomail.in", "zohomail.com", "tutanota.com"}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rebrand.ly", "is.gd", "shorturl.at", "ow.ly",
              "rb.gy", "tiny.cc", "buff.ly", "lnkd.in"}
CHAT_LINKS = {"wa.me", "t.me", "chat.whatsapp.com", "api.whatsapp.com", "telegram.me"}
HOSTING_FULL = {"forms.gle", "docs.google.com", "sites.google.com", "drive.google.com", "storage.googleapis.com",
                "forms.office.com", "form.jotform.com"}
HOSTING_REG = {"wixsite.com", "weebly.com", "blogspot.com", "wordpress.com", "github.io", "netlify.app",
               "vercel.app", "notion.site", "typeform.com", "000webhostapp.com", "webflow.io", "carrd.co", "jotform.com"}
SUSPICIOUS_TLDS = {"xyz", "top", "click", "work", "online", "site", "icu", "buzz", "loan", "tk", "ml", "gq", "cf",
                   "ga", "cyou", "rest", "monster", "club", "link", "live", "vip", "life"}
_SLD = {"co", "com", "org", "net", "gov", "ac", "edu", "nic", "res"}
_LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "4": "a", "7": "t", "@": "a", "$": "s"})
_HIRING_WORDS = {"hr", "career", "careers", "job", "jobs", "recruit", "recruitment", "recruiter", "hiring", "india",
                 "official", "global", "group", "talent", "offer", "internship", "intern", "apply", "portal",
                 "services", "team", "campus", "placement", "mail", "support", "it"}
_STOP = re.compile(r"\b(?:ltd|limited|pvt|private|inc|corp|corporation|llp|llc|the|company|co)\b\.?", re.I)


def registrable(host: str) -> str:
    host = host.lower().strip(".")
    p = host.split(".")
    if len(p) <= 2:
        return host
    if len(p[-1]) == 2 and p[-2] in _SLD:
        return ".".join(p[-3:])
    return ".".join(p[-2:])


def _keys(c):
    keys = {a.replace(" ", "").replace(".", "") for a in c["aliases"]}
    keys.add(registrable(c["domains"][0]).split(".")[0])
    return keys


def _norm(name: str) -> str:
    return re.sub(r"\s+", " ", _STOP.sub(" ", re.sub(r"[()]", " ", name.lower()))).strip()


def public_company(c):
    return {"name": c["name"], "official_domains": c["domains"], "careers_url": c["careers"]}


def find_company(name: str):
    """Return (company|None, match_type: exact|close|none)."""
    q = _norm(name)
    if not q:
        return None, "none"
    for c in COMPANIES:
        names = {_norm(c["name"])} | {_norm(a) for a in c["aliases"]}
        if q in names or q.replace(" ", "") in {n.replace(" ", "") for n in names}:
            return c, "exact"
    pool = {}
    for c in COMPANIES:
        for n in {_norm(c["name"])} | {_norm(a) for a in c["aliases"]}:
            pool[n] = c
    close = difflib.get_close_matches(q, list(pool), n=1, cutoff=0.8)
    return (pool[close[0]], "close") if close else (None, "none")


def find_companies_in_text(text: str):
    """Companies mentioned in text, most-mentioned first. Returns [(company, count)]."""
    low = text.lower()
    found = []
    for c in COMPANIES:
        n = 0
        for a in c["aliases"]:
            if a in {"meta", "sap", "intel", "oracle", "aws", "hcl", "ltim"} and not re.search(
                    rf"\b{re.escape(a)}\b\s+(?:platforms|careers|india|hr|pvt|recruit)|(?:@|www\.){re.escape(a)}", low):
                if a in {"intel", "oracle", "meta"} and len(re.findall(rf"\b{a}\b", low)) >= 2:
                    n += len(re.findall(rf"\b{a}\b", low))
                continue
            n += len(re.findall(rf"\b{re.escape(a)}\b", low))
        if n:
            found.append((c, n))
    return sorted(found, key=lambda x: -x[1])


def _is_official_for(reg: str, c) -> bool:
    return any(reg == registrable(d) for d in c["domains"])


def classify_domain(host: str, company=None) -> dict:
    """Classify a hostname. relation: official | lookalike | freemail | hosting_platform | shortener |
    chat_link | unrelated. `company` is the claimed company (dict) if known."""
    host = host.lower().strip(".")
    reg = registrable(host)
    out = {"host": host, "registrable": reg, "relation": "unrelated", "company": None, "note": ""}
    if host in SHORTENERS or reg in SHORTENERS:
        out.update(relation="shortener", note="URL shortener hides the real destination.")
        return out
    if host in CHAT_LINKS or reg in CHAT_LINKS:
        out.update(relation="chat_link", note="Link to a personal chat app.")
        return out
    if reg in FREEMAIL:
        out.update(relation="freemail", note="Free public email provider - anyone can create an address here.")
        return out
    if host in HOSTING_FULL or reg in HOSTING_REG:
        out.update(relation="hosting_platform", note="Generic hosting/forms platform - proves nothing about the company.")
        return out
    for c in COMPANIES:
        if _is_official_for(reg, c):
            out.update(relation="official", company=c["name"],
                       note=f"Registered domain matches a known official domain of {c['name']}.")
            return out
    label = reg.split(".")[0]
    tokens = {t for t in re.split(r"[-_.]", host.replace(reg, "")) + re.split(r"[-_]", label) if t}
    norm_label = label.translate(_LEET)
    for c in COMPANIES:
        for key in _keys(c):
            hit = key in tokens or norm_label == key
            if not hit:
                for lab in (label, norm_label):
                    if lab.startswith(key) or lab.endswith(key):
                        rest = lab.replace(key, "", 1)
                        if rest and set(re.split(r"[-_]", rest)) <= (_HIRING_WORDS | {""}):
                            hit = True
            if not hit and len(key) >= 5 and norm_label != key:
                hit = difflib.SequenceMatcher(None, norm_label, key).ratio() >= 0.82
            if hit:
                out.update(relation="lookalike", company=c["name"],
                           note=f"Looks like it imitates {c['name']} but is not one of its known domains "
                                f"(known: {', '.join(c['domains'])}).")
                return out
    if company and not _is_official_for(reg, company):
        out["note"] = f"Not one of {company['name']}'s known domains ({', '.join(company['domains'])})."
    else:
        out["note"] = "Domain is not in the knowledge base - this alone proves nothing either way."
    return out


def has_suspicious_tld(host: str) -> bool:
    return host.lower().rsplit(".", 1)[-1] in SUSPICIOUS_TLDS


def verify_company(query: str, email: str = "", url: str = "", live: bool = False) -> dict:
    """Company lookup with optional email/link cross-checks. Never claims an offer is 'verified'."""
    from . import live as live_mod

    company, match_type = find_company(query)
    result = {
        "query": query,
        "found_in_database": company is not None,
        "match_type": match_type,
        "company": public_company(company) if company else None,
        "email_check": None, "link_check": None, "live_checks": [],
        "caution": "A real company name does not guarantee that a particular offer is genuine - scammers "
                   "routinely impersonate well-known employers. This tool cannot confirm an offer is real.",
    }
    hosts = []
    if email.strip():
        m = re.search(r"@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})\s*$", email.strip())
        if not m:
            result["email_check"] = {"valid": False, "note": "That does not look like a valid email address."}
        else:
            d = classify_domain(m.group(1), company)
            d["valid"] = True
            d["suspicious_tld"] = has_suspicious_tld(d["host"])
            result["email_check"] = d
            hosts.append(d["registrable"])
    if url.strip():
        u = url.strip()
        host = re.sub(r"^[a-z]+://", "", u, flags=re.I).split("/")[0].split("@")[-1].split(":")[0]
        if "." not in host:
            result["link_check"] = {"valid": False, "note": "That does not look like a valid link."}
        else:
            d = classify_domain(host, company)
            d["valid"] = True
            d["https"] = u.lower().startswith("https://") or "://" not in u
            d["suspicious_tld"] = has_suspicious_tld(host)
            result["link_check"] = d
            hosts.append(d["registrable"])
    if live:
        for h in dict.fromkeys(hosts):
            if h not in FREEMAIL:
                result["live_checks"].append(live_mod.check_domain(h))
    # plain-language verdicts (suspicion levels, never "verified")
    notes = []
    if not company:
        notes.append("This company is not in TrustHire's small curated database. That does not mean it is fake "
                     "or genuine - check the company's own website, MCA/LinkedIn presence and reviews.")
    else:
        notes.append(f"{company['name']} is a known company. Always confirm the specific offer through the "
                     f"official careers site: {company['careers']}")
    for key in ("email_check", "link_check"):
        c = result[key]
        if c and c.get("valid", True):
            rel = c["relation"]
            what = "Email domain" if key == "email_check" else "Link domain"
            if rel == "official":
                notes.append(f"{what} is consistent with known official domains. Email can still be spoofed - this is not proof of authenticity.")
            elif rel == "lookalike":
                notes.append(f"{what} imitates a known brand but is NOT an official domain - strong warning sign of suspected impersonation.")
            elif rel == "freemail":
                notes.append(f"{what} is a free public provider; legitimate recruiters normally write from a company domain.")
            elif rel in ("shortener", "hosting_platform", "chat_link"):
                notes.append(f"{what}: {c['note']}")
            elif company:
                notes.append(f"{what} does not match {company['name']}'s known domains - treat as suspicious until verified.")
    result["notes"] = notes
    return result
