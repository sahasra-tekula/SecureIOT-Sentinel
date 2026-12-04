"""Controlled traffic always POSTs the real heartbeat API; never insert event/alert rows."""
import asyncio
import hashlib
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import httpx
from fastapi import HTTPException
from ..database import utcnow


def create_simulation(db, settings, device_id, device_name, simulator_type, browser=False):
    if device_id.casefold() == settings.physical_device_id.casefold():
        raise HTTPException(409, "The physical ESP32 identity is reserved and cannot be a simulator.")
    token = secrets.token_urlsafe(32) if browser else None
    with db.connect(write=True) as conn:
        if conn.execute("SELECT 1 FROM simulation_devices WHERE device_id=?", (device_id,)).fetchone():
            raise HTTPException(409, "This simulated identity already exists. Use its existing controls.")
        count = conn.execute("SELECT COUNT(*) FROM simulation_devices").fetchone()[0]
        if count >= settings.max_simulated_devices:
            raise HTTPException(409, "Simulation capacity reached. Use an existing simulated identity.")
        existing = conn.execute("SELECT * FROM devices WHERE device_id=?", (device_id,)).fetchone()
        if existing:
            real = conn.execute("SELECT 1 FROM communication_events WHERE device_id=? AND source='DEVICE' LIMIT 1", (device_id,)).fetchone()
            if real:
                raise HTTPException(409, "This identity has device-reported history and cannot be adopted by the simulation lab.")
            mac, ip = existing["mac_address"], existing["ip_address"]
        else:
            while True:
                mac = "02:" + ":".join(f"{byte:02X}" for byte in secrets.token_bytes(5))
                if not conn.execute("SELECT 1 FROM devices WHERE mac_address=?", (mac,)).fetchone():
                    break
            ip = f"192.0.2.{10 + count}"
            conn.execute("INSERT INTO devices(device_id,device_name,mac_address,ip_address) VALUES (?,?,?,?)", (device_id, device_name, mac, ip))
        now = utcnow()
        conn.execute("UPDATE devices SET device_name=? WHERE device_id=?", (device_name, device_id))
        conn.execute("""INSERT INTO device_metadata(device_id,device_kind,device_type,created_at) VALUES (?,'SIMULATED',?,?)
          ON CONFLICT(device_id) DO UPDATE SET device_kind='SIMULATED',device_type=excluded.device_type""", (device_id, simulator_type, now))
        expires = (datetime.now(timezone.utc)+timedelta(hours=2)).isoformat(timespec="milliseconds") if token else None
        conn.execute("INSERT INTO simulation_devices(device_id,simulator_type,created_at,client_token_hash,token_expires_at) VALUES (?,?,?,?,?)",
                     (device_id, simulator_type, now, hashlib.sha256(token.encode()).hexdigest() if token else None, expires))
    result = {"device_id": device_id, "device_name": device_name, "mac_address": mac,
              "ip_address": ip, "simulator_type": simulator_type, "source": "CONTROLLED_TEST"}
    if token:
        result.update(client_token=token, token_expires_at=expires)
    return result


def simulation_identity(db, device_id):
    with db.connect() as conn:
        row = conn.execute("""SELECT d.device_id,d.device_name,d.mac_address,d.ip_address,s.simulator_type
          FROM simulation_devices s JOIN devices d USING(device_id) WHERE s.device_id=?""", (device_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Simulated identity not found.")
    return dict(row)


def verify_browser_token(db, payload, token):
    if not isinstance(payload, dict):
        raise HTTPException(422, "A browser heartbeat must be a JSON object.")
    device_id = payload.get("device_id")
    with db.connect() as conn:
        row = conn.execute("""SELECT d.mac_address,d.ip_address,s.client_token_hash,s.token_expires_at
          FROM simulation_devices s JOIN devices d USING(device_id) WHERE s.device_id=? AND s.simulator_type='BROWSER'""", (device_id,)).fetchone()
    if not row or not row["client_token_hash"] or not secrets.compare_digest(hashlib.sha256(token.encode()).hexdigest(), row["client_token_hash"]):
        raise HTTPException(401, "Invalid browser simulation session.")
    if row["token_expires_at"] <= utcnow():
        raise HTTPException(401, "Browser simulation session expired. Create a new browser identity.")
    mac = payload.get("mac_address")
    if payload.get("source") != "CONTROLLED_TEST" or not isinstance(mac, str) or mac.upper() != row["mac_address"] or payload.get("ip_address") != row["ip_address"]:
        raise HTTPException(403, "A browser token can send only its own controlled-test identity.")


@dataclass
class Session:
    mode: str
    stop: asyncio.Event
    wake: asyncio.Event
    task: asyncio.Task | None = None


class SimulationManager:
    def __init__(self, app):
        self.app = app
        self.sessions = {}

    async def send(self, device_id, mode="NORMAL", mismatch=False):
        state = self.app.state
        identity = simulation_identity(state.db, device_id)
        mac = identity["mac_address"]
        if mismatch:
            parts = mac.split(":")
            parts[-1] = f"{int(parts[-1],16) ^ 0x80:02X}"
            mac = ":".join(parts)
        payload = {"device_id": device_id, "mac_address": mac, "ip_address": identity["ip_address"],
                   "timestamp": utcnow(), "communication_mode": mode, "source": "CONTROLLED_TEST"}
        # In-process HTTP transport runs the actual route, request validation,
        # ingest authentication, detection, persistence, and WebSocket broadcast.
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://sentinel.internal", timeout=20) as client:
            response = await client.post("/api/device/heartbeat", json=payload, headers={"X-Device-Token": state.settings.device_api_token})
        response.raise_for_status()
        return response.json()

    async def start(self, device_id, mode):
        identity = simulation_identity(self.app.state.db, device_id)
        if identity["simulator_type"] == "BROWSER":
            raise HTTPException(409, "Start browser clients from the browser client page.")
        existing = self.sessions.get(device_id)
        if existing and not existing.task.done():
            if existing.stop.is_set():
                raise HTTPException(409, "Generator is stopping. Wait and retry.")
            existing.mode = mode
            existing.wake.set()
        else:
            session = Session(mode=mode, stop=asyncio.Event(), wake=asyncio.Event())
            self.sessions[device_id] = session
            session.task = asyncio.create_task(self._run(device_id, session))
        await self.app.state.hub.broadcast({"type": "simulation_changed", "device_id": device_id})
        return {"device_id": device_id, "running": True, "mode": mode}

    async def _run(self, device_id, session):
        while not session.stop.is_set():
            session.wake.clear()
            began = time.monotonic()
            try:
                await self.send(device_id, session.mode)
                error = None
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                error = f"Heartbeat delivery failed ({type(exc).__name__}); generator will retry."
            with self.app.state.db.connect(write=True) as conn:
                conn.execute("UPDATE simulation_devices SET last_error=? WHERE device_id=?", (error, device_id))
            interval = 0.2 if session.mode == "BURST" else 5.0
            try:
                await asyncio.wait_for(session.wake.wait(), max(0.01, interval - (time.monotonic()-began)))
            except asyncio.TimeoutError:
                pass

    async def stop(self, device_id):
        simulation_identity(self.app.state.db, device_id)
        session = self.sessions.get(device_id)
        if session:
            session.stop.set()
            session.wake.set()
            if session.task:
                await session.task  # Let an in-flight heartbeat finish before reporting stopped.
            self.sessions.pop(device_id, None)
        await self.app.state.hub.broadcast({"type": "simulation_changed", "device_id": device_id})
        return {"device_id": device_id, "running": False}

    def running(self, device_id):
        session = self.sessions.get(device_id)
        return bool(session and session.task and not session.task.done() and not session.stop.is_set())

    async def close(self):
        for session in self.sessions.values():
            session.stop.set()
            session.wake.set()
            if session.task:
                session.task.cancel()
        await asyncio.gather(*(s.task for s in self.sessions.values() if s.task), return_exceptions=True)
        self.sessions.clear()
