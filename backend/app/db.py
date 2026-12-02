"""SQLite persistence: users and scan history."""
import json
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS scans (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  source_name TEXT NOT NULL,
  source_type TEXT NOT NULL,
  company TEXT,
  score INTEGER NOT NULL,
  level TEXT NOT NULL,
  status TEXT NOT NULL,
  result_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_scans_user ON scans(user_id, id DESC);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect():
    config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(config.DATABASE_PATH), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as c:
        c.executescript(SCHEMA)


# ---------- users ----------
def _user(row):
    return None if row is None else {k: row[k] for k in ("id", "name", "email", "created_at")}


def create_user(name: str, email: str, password_hash: str):
    with connect() as c:
        cur = c.execute("INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",
                        (name.strip(), email.strip().lower(), password_hash, _now()))
        uid = cur.lastrowid
    return get_user(uid)


def get_user(user_id: int):
    with connect() as c:
        return _user(c.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone())


def get_user_with_hash(email: str):
    with connect() as c:
        return c.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()


def get_password_hash(user_id: int) -> str:
    with connect() as c:
        return c.execute("SELECT password_hash FROM users WHERE id=?", (user_id,)).fetchone()[0]


def update_name(user_id: int, name: str):
    with connect() as c:
        c.execute("UPDATE users SET name=? WHERE id=?", (name.strip(), user_id))
    return get_user(user_id)


def update_password(user_id: int, password_hash: str) -> None:
    with connect() as c:
        c.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash, user_id))


def delete_user(user_id: int) -> None:
    with connect() as c:
        c.execute("DELETE FROM users WHERE id=?", (user_id,))


# ---------- scans ----------
def insert_scan(user_id: int, source_name: str, source_type: str, company, result: dict) -> int:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO scans(user_id,source_name,source_type,company,score,level,status,result_json,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (user_id, source_name, source_type, company, result["score"], result["level"], result["status"],
             json.dumps(result), _now()))
        return cur.lastrowid


def _scan_summary(r):
    return {"id": r["id"], "source_name": r["source_name"], "source_type": r["source_type"], "company": r["company"],
            "score": r["score"], "level": r["level"], "status": r["status"], "created_at": r["created_at"]}


def list_scans(user_id: int):
    with connect() as c:
        rows = c.execute("SELECT * FROM scans WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall()
    return [_scan_summary(r) for r in rows]


def get_scan(user_id: int, scan_id: int):
    with connect() as c:
        r = c.execute("SELECT * FROM scans WHERE id=? AND user_id=?", (scan_id, user_id)).fetchone()
    if not r:
        return None
    out = _scan_summary(r)
    out["result"] = json.loads(r["result_json"])
    return out


def delete_scan(user_id: int, scan_id: int) -> bool:
    with connect() as c:
        return c.execute("DELETE FROM scans WHERE id=? AND user_id=?", (scan_id, user_id)).rowcount > 0


def clear_scans(user_id: int) -> int:
    with connect() as c:
        return c.execute("DELETE FROM scans WHERE user_id=?", (user_id,)).rowcount


def get_stats(user_id: int) -> dict:
    with connect() as c:
        rows = c.execute("SELECT id,source_name,source_type,company,score,level,status,created_at,result_json FROM scans "
                         "WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall()
    levels = Counter(r["level"] for r in rows)
    cats = Counter()
    for r in rows:
        try:
            for cat in {i["category"] for i in json.loads(r["result_json"]).get("indicators", [])}:
                cats[cat] += 1
        except Exception:
            pass
    today = datetime.now(timezone.utc).date()
    per_day = Counter(r["created_at"][:10] for r in rows)
    timeline = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        timeline.append({"date": d.isoformat(), "label": d.strftime("%d %b"), "scans": per_day.get(d.isoformat(), 0)})
    return {
        "total": len(rows),
        "levels": {"Low": levels.get("Low", 0), "Medium": levels.get("Medium", 0), "High": levels.get("High", 0)},
        "average_score": round(sum(r["score"] for r in rows) / len(rows)) if rows else 0,
        "timeline": timeline,
        "top_categories": [{"category": k, "count": v} for k, v in cats.most_common(6)],
        "recent": [_scan_summary(r) for r in rows[:5]],
    }
