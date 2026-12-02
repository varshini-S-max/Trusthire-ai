"""Unit tests for the core engine (no web framework needed).  Run:  python -m unittest discover -s tests -v"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_PATH"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import analyzer, company_kb as kb, db, extraction, ml, security  # noqa: E402

SAMPLES = ROOT.parent / "samples"


def run_sample(name):
    ex = extraction.extract(name, (SAMPLES / name).read_bytes())
    return analyzer.analyze(ex.text, links=ex.links)


class AnalyzerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ml.load()

    def keys(self, r):
        return {i["key"] for i in r["indicators"]}

    def test_scam_txt_is_high_with_evidence(self):
        r = run_sample("01_scam_offer_letter_tcs_impersonation.txt")
        self.assertEqual(r["level"], "High")
        self.assertTrue({"pay_fee", "pay_upi", "link_lookalike", "no_interview"} <= self.keys(r))
        self.assertTrue(all(i["evidence"] for i in r["indicators"]))
        self.assertEqual(r["status"], "suspected_fraud")
        self.assertIn("not confirmed", r["label"])

    def test_legit_style_letter_is_low(self):
        self.assertEqual(run_sample("02_legit_style_internship_offer.txt")["level"], "Low")

    def test_freemail_company_is_medium(self):
        r = run_sample("03_suspicious_recruiter_email.txt")
        self.assertEqual(r["level"], "Medium")
        self.assertIn("email_freemail", self.keys(r))

    def test_official_domain_is_low_but_never_called_verified(self):
        r = run_sample("04_official_domain_assessment_invite.txt")
        self.assertEqual(r["level"], "Low")
        self.assertTrue(r["positive_signals"])
        blob = (r["summary"] + r["label"] + " ".join(r["positive_signals"])).lower()
        self.assertNotIn("verified", blob.replace("not verified", ""))
        self.assertIn("spoofed", " ".join(r["positive_signals"]))

    def test_pdf_docx_png_pipeline(self):
        self.assertEqual(run_sample("05_work_from_home_task_scam.pdf")["level"], "High")
        r = run_sample("06_fake_internship_confirmation.docx")
        self.assertEqual(r["level"], "High")
        self.assertIn("email_lookalike", self.keys(r))
        self.assertEqual(run_sample("07_scam_offer_screenshot.png")["level"], "High")  # OCR
        self.assertEqual(run_sample("08_legit_style_letter_scan.jpg")["level"], "Low")

    def test_negated_fee_statement_not_flagged(self):
        r = analyzer.analyze("We never charge any registration fee. Official offers come from the careers portal. Regards, HR. Internship from 1 July 2026.")
        self.assertNotIn("pay_fee", self.keys(r))

    def test_candidate_own_gmail_not_flagged(self):
        r = analyzer.analyze("To: rahul@gmail.com\nSubject: Your internship at Infosys\nDear Rahul, welcome aboard. Regards HR team, 5 June 2026.")
        self.assertNotIn("email_freemail", self.keys(r))

    def test_score_is_bounded_and_deterministic(self):
        t = "Pay Rs 5000 registration fee now. Guaranteed job, no interview. Contact on WhatsApp urgent."
        a, b = analyzer.analyze(t), analyzer.analyze(t)
        self.assertEqual(a["score"], b["score"])
        self.assertTrue(0 <= a["score"] <= 100)

    def test_rules_only_fallback(self):
        saved = ml._model
        ml._model = None
        try:
            r = analyzer.analyze("Pay Rs 2500 registration fee within 24 hours to get your offer letter. WhatsApp us.")
            self.assertFalse(r["ml"]["available"])
            self.assertEqual(r["score"], r["rule_score"])
            self.assertEqual(r["level"], "High")
        finally:
            ml._model = saved


class CompanyTests(unittest.TestCase):
    def test_lookup_and_domains(self):
        c, t = kb.find_company("Tata Consultancy Services")
        self.assertEqual(t, "exact")
        self.assertEqual(kb.classify_domain("careers.tcs.com")["relation"], "official")
        self.assertEqual(kb.classify_domain("tcs-careers.in")["relation"], "lookalike")
        self.assertEqual(kb.classify_domain("micros0ft.com")["relation"], "lookalike")
        self.assertEqual(kb.classify_domain("intelligent-systems.com")["relation"], "unrelated")
        self.assertEqual(kb.classify_domain("forms.gle")["relation"], "hosting_platform")

    def test_verify_company_wording(self):
        r = kb.verify_company("Infosys", email="hr@infosys-careers.xyz")
        self.assertTrue(r["found_in_database"])
        self.assertEqual(r["email_check"]["relation"], "lookalike")
        self.assertIn("does not guarantee", r["caution"])
        self.assertFalse(kb.verify_company("Zorblax Labs")["found_in_database"])


class ExtractionTests(unittest.TestCase):
    def test_rejects_bad_files(self):
        for name, data in [("x.exe", b"MZ"), ("x.pdf", b"not a pdf"), ("x.png", b"nope"), ("x.txt", b""),
                           ("x.docx", b"PKnotzip"), ("noext", b"hello world text here")]:
            with self.assertRaises(extraction.ExtractionError, msg=name):
                extraction.extract(name, data)

    def test_too_short_text(self):
        with self.assertRaises(extraction.ExtractionError):
            extraction.extract("a.txt", b"hi")


class SecurityDbTests(unittest.TestCase):
    def test_password_and_token(self):
        h = security.hash_password("s3cretpass")
        self.assertTrue(security.verify_password("s3cretpass", h))
        self.assertFalse(security.verify_password("wrong", h))
        t = security.make_token(7)
        self.assertEqual(security.verify_token(t), 7)
        self.assertIsNone(security.verify_token(t[:-2] + "xx"))
        self.assertIsNone(security.verify_token("garbage"))

    def test_db_flow_and_stats(self):
        db.init_db()
        u = db.create_user("Test User", "t@example.com", security.hash_password("password1"))
        r = analyzer.analyze("Pay Rs 999 registration fee to confirm your job. Urgent!")
        sid = db.insert_scan(u["id"], "Pasted text", "text", None, r)
        self.assertEqual(len(db.list_scans(u["id"])), 1)
        st = db.get_stats(u["id"])
        self.assertEqual(st["total"], 1)
        self.assertEqual(len(st["timeline"]), 14)
        self.assertTrue(st["top_categories"])
        self.assertIsNone(db.get_scan(u["id"] + 99, sid))      # isolation between users
        self.assertTrue(db.delete_scan(u["id"], sid))
        self.assertEqual(db.get_stats(u["id"])["total"], 0)


if __name__ == "__main__":
    unittest.main()
