"""Regenerates the sample test documents in /samples.  Usage: python scripts/make_samples.py
All samples are FICTIONAL and exist only to exercise TrustHire AI. Phone numbers/IDs are fake."""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent.parent / "samples"
OUT.mkdir(exist_ok=True)
BANNER = "SAMPLE TEST DOCUMENT - FICTIONAL - created only to test TrustHire AI"

SCAM_TCS = f"""{BANNER}

TATA CONSULTANCY SERVICES - HR DEPARTMENT
Ref: TCS/HR/2026/88231          Date: 12/08/2026

Dear Candidate,

CONGRATULATIONS!! You are selected for the post of Software Trainee at TCS with a salary of Rs 55,000 per month, work from home. No interview, direct joining.

To confirm your offer letter you must pay Rs 2,500 as refundable security deposit and registration fee within 24 hours. Pay on UPI: tcs.hrdesk@okaxis

Send your Aadhaar card and bank account number to hr.tcs.recruitment2026@gmail.com and message our officer on WhatsApp +91 90000 00000.
Apply here: http://tcs-careers-india.xyz/apply

Regards,
HR Manager
"""
LEGIT = f"""{BANNER}

Acme Data Labs Pvt. Ltd., 4th Floor, Tidel Park, Chennai 600113
Date: 05 June 2026

Dear Ananya Raman,

We are pleased to offer you the position of Data Science Intern, starting 7 July 2026 for a duration of 8 weeks. Stipend: Rs 15,000 per month. Your reporting manager will be Karthik S. The internship is hybrid, three days a week at our Chennai office.

Please confirm your acceptance by replying to this email on or before 20 June 2026. Acme Data Labs does not charge any fee at any stage of recruitment. Identity and education documents will be collected on your first day at the office.

Queries: recruitment@acmedatalabs.in

Sincerely,
Meera Nair
Authorised Signatory, Human Resources
"""
SUSPICIOUS = f"""{BANNER}

From: talent.team.global@gmail.com
Subject: Opportunity at Infosys - urgent response needed

Hi,

We came across your profile. We have an opening for Associate Analyst at Infosys (Chennai), salary 6 LPA. Please share your Aadhaar and PAN card scan and reply immediately so we can process your profile. The interview will be a video call next week.

Regards,
Talent Acquisition
"""
OFFICIAL = f"""{BANNER}

From: recruitment.sample@wipro.com
Subject: Online assessment invitation - Project Engineer (Campus 2026)
Date: 14 September 2026

Dear Rohan Mehta,

Thank you for registering through your college placement cell. You are invited to an online assessment on 21 September 2026. The assessment link will be shared on the official careers portal after you log in with your registered email. There is no fee for any stage of the selection process.

Regards,
Campus Recruitment Team
"""
TASK = f"""{BANNER}

PART TIME JOB!!! Earn Rs 4000 per day by liking YouTube videos at home.
No experience required, work from home. 100% guaranteed income.
Join our Telegram group: t.me/earnbig_jobs_sample
Registration fee Rs 499 only. Limited slots, hurry!!!
"""
DOCX = f"""{BANNER}

INFOSYS - INTERNSHIP CONFIRMATION LETTER
Date: 03/09/2026

Dear Student,

You are selected as Summer Intern at Infosys with a stipend of Rs 70,000 per month. To receive your joining kit, pay background verification charges of Rs 1,800 using the portal below within 24 hours:
https://infosys-internship.top/pay
Questions: hr@infosys-careers.xyz

Regards,
HR
"""
IMG_SCAM = ["AMAZON HIRING - WORK FROM HOME", "Data entry typing job. Earn Rs 3000 per day.", "No experience required, no interview.",
            "Pay Rs 999 registration fee to confirm your offer.", "Contact on WhatsApp now. Limited slots, urgent!"]
IMG_LEGIT = ["Acme Data Labs Pvt. Ltd. - Internship Confirmation", "Date: 05 June 2026", "Dear Ananya Raman,",
             "We are pleased to confirm your internship starting 7 July 2026.", "Stipend: Rs 15,000 per month. Reporting manager: Karthik S.",
             "Please reply by 20 June 2026 to accept. No fee is charged.", "Sincerely, Meera Nair, Authorised Signatory, HR"]

(OUT / "01_scam_offer_letter_tcs_impersonation.txt").write_text(SCAM_TCS, encoding="utf-8")
(OUT / "02_legit_style_internship_offer.txt").write_text(LEGIT, encoding="utf-8")
(OUT / "03_suspicious_recruiter_email.txt").write_text(SUSPICIOUS, encoding="utf-8")
(OUT / "04_official_domain_assessment_invite.txt").write_text(OFFICIAL, encoding="utf-8")

# PDF
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
c = canvas.Canvas(str(OUT / "05_work_from_home_task_scam.pdf"), pagesize=A4)
y = 800
for line in TASK.splitlines():
    c.setFont("Helvetica", 11); c.drawString(50, y, line); y -= 18
c.save()

# DOCX
import docx
d = docx.Document()
for line in DOCX.split("\n"):
    d.add_paragraph(line)
d.save(str(OUT / "06_fake_internship_confirmation.docx"))

# Images (rendered large so OCR works)
from PIL import Image, ImageDraw, ImageFont
def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()
def render(lines, path, fmt):
    img = Image.new("RGB", (1400, 120 + 70 * len(lines)), "white")
    dr = ImageDraw.Draw(img)
    dr.text((40, 30), "SAMPLE TEST IMAGE - FICTIONAL", fill=(150, 0, 0), font=font(26))
    for i, l in enumerate(lines):
        dr.text((40, 100 + i * 70), l, fill="black", font=font(34))
    img.save(path, fmt)
render(IMG_SCAM, OUT / "07_scam_offer_screenshot.png", "PNG")
render(IMG_LEGIT, OUT / "08_legit_style_letter_scan.jpg", "JPEG")
print("Samples written to", OUT)
