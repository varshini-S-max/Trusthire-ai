"""Configuration loaded from environment variables / backend/.env (no secrets in code)."""
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file() -> None:
    p = BASE_DIR / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env_file()


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
SECRET_KEY_IS_EPHEMERAL = False
if not SECRET_KEY:
    # Safe fallback for local development: a random key per process.
    # Logins are invalidated whenever the server restarts.
    SECRET_KEY = secrets.token_urlsafe(48)
    SECRET_KEY_IS_EPHEMERAL = True

DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "").strip() or BASE_DIR / "data" / "trusthire.db")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "8"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
TOKEN_TTL_HOURS = int(os.getenv("TOKEN_TTL_HOURS", "72"))
ENABLE_LIVE_CHECKS = _bool("ENABLE_LIVE_CHECKS", False)
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()
MODEL_PATH = BASE_DIR / "models" / "scam_model.joblib"
