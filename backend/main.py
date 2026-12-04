import asyncio
import logging
import sqlite3
from contextlib import asynccontextmanager, suppress
from logging.handlers import RotatingFileHandler
from pathlib import Path
from fastapi import FastAPI, Depends, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .config import Settings
from .database import Database, utcnow
from .realtime import ConnectionManager
from .security import require_admin
from .routes import devices, monitoring, alerts, incidents, dashboard, commands, simulations, topology
from .services.simulation_service import SimulationManager


def create_app(settings=None):
    settings = settings or Settings()
    db = Database(settings.database_path)
    logger = logging.getLogger("sentinel")
    if not logger.handlers:
        log_path = Path(settings.database_path).parent / "sentinel.log"
        handler = RotatingFileHandler(log_path, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)sZ %(levelname)s %(message)s"))
        import time
        handler.formatter.converter = time.gmtime
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

    @asynccontextmanager
    async def lifespan(app):
        async def status_monitor():
            while True:
                await asyncio.sleep(5)
                from .services.command_service import expire_commands
                def expire():
                    with db.connect(write=True) as conn:
                        return expire_commands(conn)
                await run_in_threadpool(expire)
                await app.state.hub.broadcast({"type": "status_tick", "server_time": utcnow()})
        task = asyncio.create_task(status_monitor())
        logger.info("Monitoring service started")
        yield
        await app.state.simulations.close()
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

    app = FastAPI(title="SecureIoT Sentinel", version="1.0.0", lifespan=lifespan)
    app.state.settings, app.state.db = settings, db
    app.state.hub = ConnectionManager()
    app.state.analysis_semaphore = asyncio.Semaphore(3)
    app.state.simulations = SimulationManager(app)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE"],
                       allow_headers=["Authorization", "Content-Type", "X-Device-Token", "X-Device-Command-Token", "X-Simulation-Token"])

    @app.exception_handler(sqlite3.Error)
    async def database_error(request: Request, exc):
        logger.error("Database operation failed (%s) on %s", type(exc).__name__, request.url.path)
        return JSONResponse(status_code=503, content={"detail": "Storage is temporarily unavailable. Retry shortly."})

    @app.get("/api/health", tags=["system"])
    def health():
        with db.connect() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok", "service": "SecureIoT Sentinel", "server_time": utcnow()}

    @app.get("/api/auth/me", tags=["system"])
    def auth_me(username: str = Depends(require_admin)):
        return {"username": username, "role": "administrator"}

    @app.websocket("/ws/alerts")
    async def websocket_endpoint(ws: WebSocket):
        origin = ws.headers.get("origin")
        if origin and origin not in settings.cors_origins:
            await ws.close(code=1008)
            return
        await ws.accept()
        app.state.hub.connections.add(ws)
        try:
            await ws.send_json({"type": "connected", "server_time": utcnow()})
            while True:
                message = await ws.receive_text()
                if message == "ping":
                    await ws.send_json({"type": "pong"})
        except WebSocketDisconnect:
            pass
        finally:
            app.state.hub.connections.discard(ws)

    for route in (devices, monitoring, alerts, incidents, dashboard, commands, simulations, topology):
        app.include_router(route.router)
    return app


app = create_app()

