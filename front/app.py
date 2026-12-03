"""Front service for the inter-service drill app.

GET / -> probes back-a and back-b over the internal network and returns:
  200 {"a_ok":true,"a_ms":3,"b_ok":true,"b_ms":2} when both backends answer
  503 with the same JSON shape when either fails
The external HTTP prober treats non-200 as downtime, and the JSON fields
attribute which backend/path failed.
"""
import json
import os
import time
import urllib.request

BACKENDS = {
    "a": os.environ.get("BACKEND_A_URL", "http://back-a:8080/"),
    "b": os.environ.get("BACKEND_B_URL", "http://back-b:8080/"),
}
TIMEOUT_S = float(os.environ.get("BACKEND_TIMEOUT_S", "2"))


def check(url):
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT_S) as r:
            ok = r.status == 200
            r.read()
        return ok, int((time.monotonic() - t0) * 1000)
    except Exception:
        return False, int((time.monotonic() - t0) * 1000)


def app(environ, start_response):
    a_ok, a_ms = check(BACKENDS["a"])
    b_ok, b_ms = check(BACKENDS["b"])
    payload = json.dumps({"a_ok": a_ok, "a_ms": a_ms, "b_ok": b_ok, "b_ms": b_ms}).encode()
    status = "200 OK" if (a_ok and b_ok) else "503 Service Unavailable"
    start_response(status, [("Content-Type", "application/json"), ("Content-Length", str(len(payload)))])
    return [payload]


if __name__ == "__main__":
    from wsgiref.simple_server import make_server

    port = int(os.environ.get("PORT", "8080"))
    make_server("0.0.0.0", port, app).serve_forever()
