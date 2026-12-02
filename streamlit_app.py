"""TrustHire AI - Streamlit version (reuses the same engine as the FastAPI backend).
Run locally:  streamlit run streamlit_app.py
Streamlit Community Cloud: main file path = streamlit_app.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "backend"))
from app import analyzer, company_kb as kb, extraction, ml  # noqa: E402

st.set_page_config(page_title="TrustHire AI", page_icon="🛡️", layout="wide")


@st.cache_resource
def _load_model():
    ml.load()
    return ml.info()


_load_model()
COLORS = {"Low": "🟢", "Medium": "🟠", "High": "🔴"}

st.title("🛡️ TrustHire AI – Job & Internship Scam Detector")
st.caption("A risk estimate, not a verdict. A real company name does not make an offer genuine, "
           "and 'High risk' means suspected fraud, not confirmed fraud.")

tab_scan, tab_company, tab_about = st.tabs(["Scan a document", "Company check", "About"])

with tab_scan:
    mode = st.radio("Input", ["Upload file", "Paste text"], horizontal=True)
    company = st.text_input("Company named in the offer (optional)", placeholder="e.g. Infosys")
    file, text = None, ""
    if mode == "Upload file":
        file = st.file_uploader("PDF, DOCX, TXT, JPG or PNG", type=["pdf", "docx", "txt", "jpg", "jpeg", "png"])
    else:
        text = st.text_area("Paste the email / message / offer text", height=240)

    if st.button("Analyse", type="primary"):
        content, links = "", []
        try:
            if file is not None:
                ex = extraction.extract(file.name, file.getvalue())
                content, links = ex.text, ex.links
                for w in ex.warnings:
                    st.info(w)
            elif len(text.strip()) >= 20:
                content = text.strip()
            else:
                st.warning("Upload a file or paste at least a few sentences.")
        except extraction.ExtractionError as e:
            st.error(str(e))

        if content:
            r = analyzer.analyze(content, links=links, claimed_company=company.strip())
            c1, c2 = st.columns([1, 3])
            c1.metric("Risk score", f"{r['score']} / 100")
            c1.progress(r["score"] / 100)
            c2.subheader(f"{COLORS[r['level']]} {r['label']}")
            c2.write(r["summary"])
            st.warning(r["disclaimer"])

            st.markdown(f"### Warning signs ({len(r['indicators'])})")
            if not r["indicators"]:
                st.write("No warning signs detected. This does not prove the offer is genuine.")
            for i in r["indicators"]:
                with st.expander(f"[{i['severity'].upper()}] {i['title']} - {i['category']}"):
                    st.write(i["explanation"])
                    st.code(i["evidence"], language=None)

            if r["positive_signals"]:
                st.markdown("### Neutral / positive signals")
                for p in r["positive_signals"]:
                    st.write("•", p)
            st.markdown("### Safety recommendations")
            for t in r["recommendations"]:
                st.write("✅", t)

            ents = r["entities"]
            if ents["emails"] or ents["links"]:
                st.markdown("### Emails and links found")
                st.table([{"Item": e["value"], "Type": "Email", "Assessment": e["relation"], "Note": e["note"]} for e in ents["emails"]]
                         + [{"Item": l["value"], "Type": "Link", "Assessment": l["relation"], "Note": l["note"]} for l in ents["links"]])
            with st.expander("How the score was produced"):
                st.write(f"Rule score: {r['rule_score']} · ML similarity: "
                         f"{'n/a' if not r['ml']['available'] else str(round(r['ml']['probability'] * 100)) + '%'} · Final: {r['score']}")
            with st.expander("Extracted text"):
                st.text(content[:8000])

with tab_company:
    name = st.text_input("Company name", key="cname")
    email = st.text_input("Recruiter email (optional)")
    url = st.text_input("Link from the message (optional)")
    if st.button("Check company"):
        if len(name.strip()) < 2:
            st.warning("Enter a company name.")
        else:
            res = kb.verify_company(name.strip(), email, url)
            if res["company"]:
                st.success(f"Found in reference list: {res['company']['name']} (this is not a verification of any offer)")
                st.write("Official domains:", ", ".join(res["company"]["official_domains"]))
                st.write("Careers site:", res["company"]["careers_url"])
            else:
                st.info("Not in the reference list.")
            for n in res["notes"]:
                st.write("•", n)
            st.caption(res["caution"])

with tab_about:
    st.markdown("""
**How it works:** text is extracted (OCR for images), then rules check fees, sender domains, links, pay claims,
pressure tactics and more. A small ML model adds 20% of the score.

**Limits:** small hand-curated company list, small seed ML dataset, OCR can misread text.
If you lost money to a job scam in India, call **1930** and report at **cybercrime.gov.in**.
""")
