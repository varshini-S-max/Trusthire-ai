"""End-to-end API tests. Skipped automatically if FastAPI/httpx are not installed.
Run:  python -m unittest discover -s tests -v"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_PATH"] = str(Path(tempfile.mkdtemp()) / "api_test.db")
SAMPLES = ROOT.parent / "samples"

try:
    from fastapi.testclient import TestClient
    from app.main import app
    HAVE = True
except Exception:  # pragma: no cover
    HAVE = False


@unittest.skipUnless(HAVE, "fastapi / httpx not installed")
class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cm = TestClient(app)
        cls.c = cls.cm.__enter__()  # runs lifespan (db + model)
        r = cls.c.post("/api/auth/register", json={"name": "Api Tester", "email": "api@example.com", "password": "password123"})
        assert r.status_code == 201, r.text
        cls.h = {"Authorization": "Bearer " + r.json()["token"]}

    @classmethod
    def tearDownClass(cls):
        cls.cm.__exit__(None, None, None)

    def test_auth_rules(self):
        self.assertEqual(self.c.get("/api/stats").status_code, 401)
        self.assertEqual(self.c.post("/api/auth/register", json={"name": "A B", "email": "api@example.com", "password": "password123"}).status_code, 409)
        self.assertEqual(self.c.post("/api/auth/login", json={"email": "api@example.com", "password": "bad-password"}).status_code, 401)
        self.assertEqual(self.c.post("/api/auth/register", json={"name": "A B", "email": "nope", "password": "password123"}).status_code, 422)
        self.assertEqual(self.c.post("/api/auth/login", json={"email": "api@example.com", "password": "password123"}).status_code, 200)

    def test_upload_flow_history_stats(self):
        p = SAMPLES / "01_scam_offer_letter_tcs_impersonation.txt"
        r = self.c.post("/api/analyze", headers=self.h, files={"file": (p.name, p.read_bytes(), "text/plain")}, data={"company": "TCS"})
        self.assertEqual(r.status_code, 200, r.text)
        scan = r.json()
        self.assertEqual(scan["level"], "High")
        sid = scan["id"]
        self.assertEqual(self.c.get(f"/api/scans/{sid}", headers=self.h).json()["result"]["level"], "High")
        self.assertGreaterEqual(len(self.c.get("/api/scans", headers=self.h).json()["scans"]), 1)
        self.assertGreaterEqual(self.c.get("/api/stats", headers=self.h).json()["total"], 1)
        self.assertEqual(self.c.delete(f"/api/scans/{sid}", headers=self.h).status_code, 200)
        self.assertEqual(self.c.get(f"/api/scans/{sid}", headers=self.h).status_code, 404)

    def test_paste_text_and_all_formats(self):
        r = self.c.post("/api/analyze", headers=self.h, data={"text": "Pay Rs 1500 registration fee within 24 hours to get your offer letter."})
        self.assertEqual(r.json()["source_type"], "text")
        for name in ["05_work_from_home_task_scam.pdf", "06_fake_internship_confirmation.docx", "07_scam_offer_screenshot.png", "08_legit_style_letter_scan.jpg"]:
            p = SAMPLES / name
            r = self.c.post("/api/analyze", headers=self.h, files={"file": (name, p.read_bytes(), "application/octet-stream")})
            self.assertEqual(r.status_code, 200, f"{name}: {r.text}")

    def test_validation_errors(self):
        self.assertEqual(self.c.post("/api/analyze", headers=self.h).status_code, 400)
        r = self.c.post("/api/analyze", headers=self.h, files={"file": ("virus.exe", b"MZ....", "application/octet-stream")})
        self.assertEqual(r.status_code, 422)
        r = self.c.post("/api/analyze", headers=self.h, files={"file": ("fake.pdf", b"this is not a pdf", "application/pdf")})
        self.assertEqual(r.status_code, 422)

    def test_company_verify(self):
        r = self.c.post("/api/company/verify", headers=self.h, json={"company": "Infosys", "email": "hr@infosys-careers.xyz"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["email_check"]["relation"], "lookalike")
        self.assertEqual(len(self.c.get("/api/companies", headers=self.h).json()["companies"]) >= 20, True)


if __name__ == "__main__":
    unittest.main()
