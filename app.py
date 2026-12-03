"""DB + internet egress probe for the DOKS hop drill.

GET / -> probes, in order:
  - the app's in-cluster dev database (DATABASE_URL, bound from the app's
    `databases` block) with SELECT 1;
  - optionally a managed database (MANAGED_DATABASE_URL), if set;
  - internet egress via https://api.ipify.org (also reports the egress IP).
Returns 200 when every configured check passes, else 503, with JSON:
  {"dev_ok":true,"dev_ms":3,"mgd_ok":null,"mgd_ms":null,
   "net_ok":true,"net_ms":120,"egress_ip":"1.2.3.4"}
Fields let the external prober attribute failures to the DB path vs egress.
"""
import json
import os
import time
import urllib.parse
import urllib.request

import pg8000.dbapi

DEV_URL = os.environ.get("DATABASE_URL", "")
MGD_URL = os.environ.get("MANAGED_DATABASE_URL", "")
NET_URL = os.environ.get("NET_PROBE_URL", "https://api.ipify.org")
TIMEOUT_S = float(os.environ.get("PROBE_TIMEOUT_S", "3"))


def parse_url(url):
    p = urllib.parse.urlparse(url)
    return {
        "host": p.hostname,
        "port": p.port or 5432,
        "user": p.username,
        "password": p.password,
        "database": (p.path or "/").lstrip("/"),
    }


def db_check(url):
    if not url:
        return None, None
    t0 = time.monotonic()
    try:
        cfg = parse_url(url)
        conn = pg8000.dbapi.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            database=cfg["database"] or "postgres",
            timeout=TIMEOUT_S,
        )
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
        finally:
            conn.close()
        return True, int((time.monotonic() - t0) * 1000)
    except Exception:
        return False, int((time.monotonic() - t0) * 1000)


def net_check():
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(NET_URL, timeout=TIMEOUT_S) as r:
            ip = r.read().decode().strip()
        return True, int((time.monotonic() - t0) * 1000), ip
    except Exception:
        return False, int((time.monotonic() - t0) * 1000), None


def app(environ, start_response):
    dev_ok, dev_ms = db_check(DEV_URL)
    mgd_ok, mgd_ms = db_check(MGD_URL)
    net_ok, net_ms, egress_ip = net_check()
    payload = json.dumps(
        {
            "dev_ok": dev_ok,
            "dev_ms": dev_ms,
            "mgd_ok": mgd_ok,
            "mgd_ms": mgd_ms,
            "net_ok": net_ok,
            "net_ms": net_ms,
            "egress_ip": egress_ip,
        }
    ).encode()
    checks = [c for c in (dev_ok, mgd_ok, net_ok) if c is not None]
    status = "200 OK" if all(checks) else "503 Service Unavailable"
    start_response(status, [("Content-Type", "application/json"), ("Content-Length", str(len(payload)))])
    return [payload]


if __name__ == "__main__":
    from wsgiref.simple_server import make_server

    port = int(os.environ.get("PORT", "8080"))
    make_server("0.0.0.0", port, app).serve_forever()
