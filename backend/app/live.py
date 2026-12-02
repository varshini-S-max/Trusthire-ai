"""Optional live domain checks (DNS + RDAP registration date). Fails gracefully offline."""
import json
import socket
import urllib.error
import urllib.request
from datetime import datetime, timezone


def check_domain(domain: str, timeout: int = 5) -> dict:
    out = {"domain": domain, "resolves": None, "registered_on": None, "age_days": None,
           "registered": None, "source": "DNS + public RDAP (rdap.org)", "error": None}
    try:
        socket.setdefaulttimeout(timeout)
        socket.getaddrinfo(domain, None)
        out["resolves"] = True
    except socket.gaierror:
        out["resolves"] = False
    except Exception as e:  # offline / blocked
        out["error"] = f"DNS lookup unavailable ({type(e).__name__})"
    try:
        req = urllib.request.Request(f"https://rdap.org/domain/{domain}", headers={"Accept": "application/rdap+json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode())
        for ev in data.get("events", []):
            if ev.get("eventAction") == "registration":
                out["registered"] = True
                dt = datetime.fromisoformat(ev["eventDate"].replace("Z", "+00:00"))
                out["registered_on"] = dt.date().isoformat()
                out["age_days"] = (datetime.now(timezone.utc) - dt).days
    except urllib.error.HTTPError as e:
        if e.code == 404:  # the registry answered: no such registration
            out["registered"] = False
        else:
            out["error"] = (out["error"] + "; " if out["error"] else "") + f"Registration lookup failed (HTTP {e.code})"
    except Exception as e:
        out["error"] = (out["error"] + "; " if out["error"] else "") + f"Registration date unavailable ({type(e).__name__})"
    if out["error"] and out.get("registered") is None:
        out["resolves"] = None  # network problem: do not claim the domain is missing
    return out
