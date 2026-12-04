import sqlite3
from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool
from ..database import utcnow, rows
from ..schemas import DeviceRegistration
from ..security import require_admin
from ..services.whitelist_service import list_devices
from ..services.registration_service import validate_physical_registration, revoke_registration_alias

router = APIRouter(prefix="/api/devices", tags=["devices"])


@router.get("")
def get_devices(request: Request):
    return list_devices(request.app.state.db, request.app.state.settings)


@router.post("/register", status_code=201, dependencies=[Depends(require_admin)])
async def register(payload: DeviceRegistration, request: Request):
    def save():
        validate_physical_registration(request.app.state.settings, payload)
        now = utcnow()
        try:
            with request.app.state.db.connect(write=True) as conn:
                if conn.execute("SELECT 1 FROM whitelist_records WHERE device_id=?", (payload.device_id,)).fetchone():
                    raise HTTPException(409, "This device ID is already trusted.")
                revoke_registration_alias(conn, request.app.state.settings, payload)
                conn.execute("""INSERT INTO devices(device_id,device_name,mac_address,ip_address,registered_at)
                  VALUES (?,?,?,?,?) ON CONFLICT(device_id) DO UPDATE SET device_name=excluded.device_name,
                  mac_address=excluded.mac_address,ip_address=excluded.ip_address,registered_at=excluded.registered_at,
                  last_verified_at=NULL""", (payload.device_id, payload.device_name, payload.mac_address, str(payload.ip_address), now))
                conn.execute("INSERT INTO whitelist_records(device_id,mac_address,registered_at) VALUES (?,?,?)",
                             (payload.device_id, payload.mac_address, now))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "This MAC address is already registered to another device.") from None
    await run_in_threadpool(save)
    await request.app.state.hub.broadcast({"type": "devices_changed"})
    return {"device_id": payload.device_id, "authorization": "TRUSTED"}


@router.get("/{device_id}")
def get_device(device_id: str, request: Request):
    device = next((d for d in list_devices(request.app.state.db, request.app.state.settings) if d["device_id"] == device_id), None)
    if not device:
        raise HTTPException(404, "Device not found.")
    with request.app.state.db.connect() as conn:
        device["recent_events"] = rows(conn.execute("SELECT * FROM communication_events WHERE device_id=? ORDER BY id DESC LIMIT 30", (device_id,)))
    return device


@router.delete("/{device_id}", dependencies=[Depends(require_admin)])
async def remove_device(device_id: str, request: Request):
    def remove():
        with request.app.state.db.connect(write=True) as conn:
            deleted = conn.execute("DELETE FROM whitelist_records WHERE device_id=?", (device_id,)).rowcount
            if not deleted:
                raise HTTPException(404, "Trusted device not found.")
            conn.execute("UPDATE devices SET last_verified_at=NULL WHERE device_id=?", (device_id,))
            conn.execute("UPDATE device_commands SET status='FAILED',error='Whitelist authorization revoked.' WHERE device_id=? AND status IN ('PENDING','DELIVERED')", (device_id,))
    await run_in_threadpool(remove)
    await request.app.state.hub.broadcast({"type": "devices_changed"})
    return {"device_id": device_id, "authorization": "UNTRUSTED", "history_retained": True}

