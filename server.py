"""WebSocket echo server with an HTTP health endpoint, for DOKS hop drills.

- GET /healthz  -> 200 "ok" (HTTP prober target)
- GET /  (WS)   -> echoes every text/binary frame back to the sender
- On connect, sends a hello frame so connect-time is observable by clients.
"""
import time

from aiohttp import web, WSMsgType


async def healthz(request):
    return web.Response(text="ok")


async def ws_echo(request):
    ws = web.WebSocketResponse(heartbeat=30)
    await ws.prepare(request)
    await ws.send_str(f"hello {int(time.time())}")
    async for msg in ws:
        if msg.type == WSMsgType.TEXT:
            await ws.send_str(msg.data)
        elif msg.type == WSMsgType.BINARY:
            await ws.send_bytes(msg.data)
        elif msg.type in (WSMsgType.ERROR, WSMsgType.CLOSE):
            break
    return ws


app = web.Application()
app.router.add_get("/healthz", healthz)
app.router.add_get("/", ws_echo)

if __name__ == "__main__":
    web.run_app(app, host="0.0.0.0", port=8080, print=None)
