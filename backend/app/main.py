"""TrustHire AI - FastAPI application."""
import logging
import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import analyzer, company_kb, config, db, extraction, ml, security

log = logging.getLogger("trusthire")
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$"


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    ml.load()
    if config.SECRET_KEY_IS_EPHEMERAL:
        log.warning("SECRET_KEY not set - using a temporary key. Logins reset on restart. Set it in backend/.env")
    yield


app = FastAPI(title="TrustHire AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Something went wrong on the server. Please try again."})


# ---------- models ----------
class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(pattern=EMAIL_PATTERN, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=200)
    password: str = Field(min_length=1, max_length=128)


class ProfileIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class PasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class CompanyIn(BaseModel):
    company: str = Field(min_length=2, max_length=120)
    email: str = Field(default="", max_length=200)
    url: str = Field(default="", max_length=500)


# ---------- auth ----------
def current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Please sign in to continue.")
    uid = security.verify_token(authorization[7:].strip())
    user = db.get_user(uid) if uid else None
    if not user:
        raise HTTPException(401, "Your session has expired. Please sign in again.")
    return user


@app.get("/api/health")
def health():
    return {"status": "ok", "ml": ml.info(), "live_checks_enabled": config.ENABLE_LIVE_CHECKS,
            "max_upload_mb": config.MAX_UPLOAD_MB}


@app.post("/api/auth/register", status_code=201)
def register(body: RegisterIn):
    try:
        user = db.create_user(body.name, body.email, security.hash_password(body.password))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "An account with this email already exists.")
    return {"token": security.make_token(user["id"]), "user": user}


@app.post("/api/auth/login")
def login(body: LoginIn):
    row = db.get_user_with_hash(body.email)
    if not row or not security.verify_password(body.password, row["password_hash"]):
        raise HTTPException(401, "Incorrect email or password.")
    user = db.get_user(row["id"])
    return {"token": security.make_token(user["id"]), "user": user}


@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    return {"user": user}


@app.put("/api/auth/profile")
def update_profile(body: ProfileIn, user=Depends(current_user)):
    return {"user": db.update_name(user["id"], body.name)}


@app.put("/api/auth/password")
def change_password(body: PasswordIn, user=Depends(current_user)):
    if not security.verify_password(body.current_password, db.get_password_hash(user["id"])):
        raise HTTPException(400, "Current password is incorrect.")
    db.update_password(user["id"], security.hash_password(body.new_password))
    return {"ok": True}


@app.delete("/api/auth/account")
def delete_account(user=Depends(current_user)):
    db.delete_user(user["id"])
    return {"ok": True}


# ---------- companies ----------
@app.get("/api/companies")
def companies(user=Depends(current_user)):
    return {"companies": [company_kb.public_company(c) for c in company_kb.COMPANIES]}


@app.post("/api/company/verify")
def verify_company(body: CompanyIn, user=Depends(current_user)):
    return company_kb.verify_company(body.company, body.email, body.url, live=config.ENABLE_LIVE_CHECKS)


# ---------- analysis ----------
@app.post("/api/analyze")
def analyze_document(file: UploadFile | None = File(default=None), text: str = Form(default=""),
                     company: str = Form(default=""), user=Depends(current_user)):
    company = company.strip()[:120]
    warnings, links = [], []
    if file is not None and file.filename:
        data = file.file.read(config.MAX_UPLOAD_BYTES + 1)
        try:
            ex = extraction.extract(file.filename, data)
        except extraction.ExtractionError as e:
            raise HTTPException(422, str(e))
        content, links, warnings = ex.text, ex.links, ex.warnings
        source_name, source_type, method = file.filename[:200], file.filename.rsplit(".", 1)[-1].lower(), ex.method
    elif text.strip():
        content = text.strip()
        if len(content) < 20:
            raise HTTPException(422, "Please paste at least a few sentences so the text can be analysed.")
        if len(content) > extraction.MAX_TEXT_CHARS:
            raise HTTPException(413, f"Pasted text is too long (limit {extraction.MAX_TEXT_CHARS:,} characters).")
        source_name, source_type, method = "Pasted text", "text", "text"
    else:
        raise HTTPException(400, "Upload a file or paste the message text to analyse.")

    result = analyzer.analyze(content, links=links, claimed_company=company, live_checks=config.ENABLE_LIVE_CHECKS)
    result["input"] = {"name": source_name, "type": source_type, "method": method, "characters": len(content),
                       "warnings": warnings, "company_entered": company or None}
    result["extracted_text"] = content[:8000]
    scan_id = db.insert_scan(user["id"], source_name, source_type, (result["company"] or {}).get("name") or company or None, result)
    return db.get_scan(user["id"], scan_id)


# ---------- history & stats ----------
@app.get("/api/scans")
def scans(user=Depends(current_user)):
    return {"scans": db.list_scans(user["id"])}


@app.get("/api/scans/{scan_id}")
def scan_detail(scan_id: int, user=Depends(current_user)):
    s = db.get_scan(user["id"], scan_id)
    if not s:
        raise HTTPException(404, "Scan not found.")
    return s


@app.delete("/api/scans/{scan_id}")
def scan_delete(scan_id: int, user=Depends(current_user)):
    if not db.delete_scan(user["id"], scan_id):
        raise HTTPException(404, "Scan not found.")
    return {"ok": True}


@app.delete("/api/scans")
def scans_clear(user=Depends(current_user)):
    return {"deleted": db.clear_scans(user["id"])}


@app.get("/api/stats")
def stats(user=Depends(current_user)):
    return db.get_stats(user["id"])


# ---------- optional: serve the built frontend (single-process deployment) ----------
DIST = config.BASE_DIR.parent / "frontend" / "dist"
if (DIST / "index.html").exists():
    if (DIST / "assets").exists():
        app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found.")
        f = (DIST / path).resolve()
        if path and f.is_file() and DIST.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
