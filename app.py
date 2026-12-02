import urllib.request

def app(environ, start_response):
    try:
        ip = urllib.request.urlopen("https://api.ipify.org", timeout=10).read().decode().strip()
    except Exception as e:
        ip = "error: %s" % e
    body = ip.encode()
    hdrs = [("Content-Type", "text/plain"), ("Content-Length", str(len(body)))]
    start_response("200 OK", hdrs)
    return [body]
