"""Clustral SentinelRT backend: FastAPI + TCP JSON-Lines ingest + SQLite."""
from __future__ import annotations
import asyncio, base64, hmac, json, os, time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi import Response
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from . import config as C, investigation, report_generator, risk_engine, telemetry as T
from .schemas import ReviewIn
from .storage import Storage
from .tcp_ingest import Ingestor


def _check_basic(header: str, token: str) -> bool:
    try:
        scheme, _, b64 = header.partition(" ")
        user, _, pw = base64.b64decode(b64).decode().partition(":")
        return scheme.lower() == "basic" and hmac.compare_digest(pw.encode(), token.encode())
    except Exception:
        return False


def create_app(db_path: str | None = None, start_tcp: bool = True, tcp_host: str | None = None, tcp_port: int | None = None) -> FastAPI:
    st = Storage(db_path or C.DB_PATH)
    sockets: set[WebSocket] = set()
    loop_ref: dict = {}

    def broadcast(msg: dict):
        if not sockets:
            return
        data = json.dumps(msg)
        async def _send():
            for ws in list(sockets):
                try:
                    await ws.send_text(data)
                except Exception:
                    sockets.discard(ws)
        loop = loop_ref.get("loop")
        if loop:
            loop.call_soon_threadsafe(lambda: asyncio.ensure_future(_send()))

    ing = Ingestor(st, on_telemetry=broadcast)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        loop_ref["loop"] = asyncio.get_running_loop()
        server = None
        if start_tcp:
            server = await ing.serve(tcp_host or C.TCP_HOST, tcp_port if tcp_port is not None else C.TCP_PORT)
            app.state.tcp_port = server.sockets[0].getsockname()[1]
        yield
        if server:
            server.close()
            await server.wait_closed()

    app = FastAPI(title="Clustral SentinelRT", lifespan=lifespan)

    token = os.environ.get("SENTINEL_API_TOKEN", "")
    if token:   # public deployments: HTTP Basic (user "sentinel", password = token) on everything, including WS upgrade
        @app.middleware("http")
        async def _auth(request, call_next):
            if request.url.path == "/healthz":
                return Response("ok")
            if not _check_basic(request.headers.get("authorization", ""), token):
                return Response("authentication required", status_code=401, headers={"WWW-Authenticate": 'Basic realm="SentinelRT"'})
            return await call_next(request)
    app.state.storage, app.state.ingestor = st, ing

    def device_view(d: dict) -> dict:
        age = time.time() - d["last_seen"] if d["last_seen"] else None
        d["connection"] = "connected" if (ing.connections.get(d["device_id"], 0) > 0 and age is not None and age < C.CONNECTED_WITHIN_S) else ("stale" if ing.connections.get(d["device_id"], 0) > 0 else "disconnected")
        d["seconds_since_last_telemetry"] = round(age, 1) if age is not None else None
        d["data_origin"] = "synthetic" if d.get("synthetic") else "physical-or-unknown"
        d["sequence_gaps"] = st.one("SELECT COUNT(*) c, COALESCE(SUM(missing),0) m FROM gaps WHERE device_id=?", (d["device_id"],))
        return d

    @app.get("/health")
    def health():
        devs = [device_view(d) for d in st.rows("SELECT * FROM devices")]
        return {"backend": "ok", "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "qnx_target": {"tcp_clients": ing.clients, "devices_connected": sum(1 for d in devs if d["connection"] == "connected"),
                               "note": "reflects the agent's TCP link, independent of backend health"},
                "ai_service": {"mode": "rule_based" if not C.LLM_PROVIDER else f"rule_based+{C.LLM_PROVIDER}", "status": "ok"},
                "counts": {t: st.count(t) for t in ("telemetry", "anomalies", "incidents", "events", "quarantine", "gaps")}}

    @app.get("/api/devices")
    def devices():
        return [device_view(d) for d in st.rows("SELECT * FROM devices ORDER BY device_id")]

    @app.get("/api/devices/{device_id}")
    def device(device_id: str, limit: int = Query(300, ge=1, le=5000)):
        d = st.one("SELECT * FROM devices WHERE device_id=?", (device_id,))
        if not d:
            raise HTTPException(404, "unknown device")
        win = T.window(st, device_id, limit)
        return {**device_view(d), "telemetry": win, "gaps": st.rows("SELECT * FROM gaps WHERE device_id=? ORDER BY id DESC LIMIT 50", (device_id,)),
                "events": st.rows("SELECT * FROM events WHERE device_id=? ORDER BY id DESC LIMIT 50", (device_id,)),
                "risk": risk_engine.assess(win)}

    @app.get("/api/telemetry/latest")
    def latest(device_id: str | None = None):
        r = T.latest(st, device_id)
        if device_id and r is None:
            raise HTTPException(404, "no telemetry")
        return r

    @app.get("/api/anomalies")
    def anomalies(device_id: str | None = None, limit: int = Query(200, ge=1, le=2000)):
        if device_id:
            return st.rows("SELECT * FROM anomalies WHERE device_id=? ORDER BY id DESC LIMIT ?", (device_id, limit))
        return st.rows("SELECT * FROM anomalies ORDER BY id DESC LIMIT ?", (limit,))

    @app.get("/api/incidents")
    def incidents():
        return st.rows("SELECT i.*, (SELECT COUNT(*) FROM anomalies a WHERE a.incident_id=i.id) anomaly_count FROM incidents i ORDER BY first_epoch DESC")

    def _incident(iid: str):
        inc = st.one("SELECT * FROM incidents WHERE id=?", (iid,))
        if not inc:
            raise HTTPException(404, "unknown incident")
        return inc

    @app.get("/api/incidents/{incident_id}")
    def incident(incident_id: str):
        inc = _incident(incident_id)
        inv = st.one("SELECT body FROM investigations WHERE incident_id=?", (incident_id,))
        return {**inc, "anomalies": st.rows("SELECT * FROM anomalies WHERE incident_id=? ORDER BY id", (incident_id,)),
                "investigation": json.loads(inv["body"]) if inv else None}

    @app.post("/api/investigations/{incident_id}")
    def investigate(incident_id: str):
        _incident(incident_id)
        return investigation.generate(st, incident_id)

    @app.post("/api/incidents/{incident_id}/review")
    def review(incident_id: str, body: ReviewIn):
        _incident(incident_id)
        st.exec("UPDATE incidents SET review_state=?, review_note=? WHERE id=?", (body.state, body.note, incident_id))
        return _incident(incident_id)

    @app.get("/api/reports/{incident_id}", response_class=PlainTextResponse)
    def report(incident_id: str):
        _incident(incident_id)
        return PlainTextResponse(report_generator.build(st, incident_id), media_type="text/markdown",
                                 headers={"Content-Disposition": f'attachment; filename="{incident_id}-report.md"'})

    @app.websocket("/ws/telemetry")
    async def ws(ws: WebSocket):
        await ws.accept(); sockets.add(ws)
        try:
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            pass
        finally:
            sockets.discard(ws)

    dash = Path(__file__).resolve().parents[2] / "dashboard" / "public"
    if dash.exists():
        app.mount("/", StaticFiles(directory=dash, html=True), name="dashboard")
    return app


app = None  # use: uvicorn backend.app.main:create_app --factory
