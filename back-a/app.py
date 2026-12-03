"""Internal backend 'a' for the inter-service drill app. Returns 200 ok."""
import os
import time


def app(environ, start_response):
    body = ('{"name":"back-a","ok":true,"time":%d}' % time.time()).encode()
    start_response("200 OK", [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
    return [body]


if __name__ == "__main__":
    from wsgiref.simple_server import make_server

    port = int(os.environ.get("PORT", "8080"))
    make_server("0.0.0.0", port, app).serve_forever()
