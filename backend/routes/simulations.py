import secrets
from fastapi import APIRouter, Depends, Request
from ..schemas import SimulationCreate, SimulationMode, BrowserClientCreate
from ..security import require_admin
from ..services.simulation_service import create_simulation
from ..services.whitelist_service import list_devices

router = APIRouter(prefix="/api/simulations", tags=["controlled simulations"])


@router.get("")
def simulations(request: Request):
    state = request.app.state
    devices = {d["device_id"]: d for d in list_devices(state.db, state.settings)}
    with state.db.connect() as conn:
        profiles = [dict(row) for row in conn.execute("SELECT device_id,simulator_type,created_at,last_error FROM simulation_devices ORDER BY created_at")]
    for profile in profiles:
        profile.update(devices[profile["device_id"]])
        profile["running"] = state.simulations.running(profile["device_id"])
        session = state.simulations.sessions.get(profile["device_id"])
        profile["generator_mode"] = session.mode if session else None
    return profiles


@router.post("/devices", status_code=201, dependencies=[Depends(require_admin)])
async def create(payload: SimulationCreate, request: Request):
    state = request.app.state
    result = create_simulation(state.db, state.settings, payload.device_id, payload.device_name, payload.simulator_type)
    await state.hub.broadcast({"type": "devices_changed"})
    return result


@router.post("/browser-clients", status_code=201)
async def browser_client(payload: BrowserClientCreate, request: Request):
    state = request.app.state
    result = create_simulation(state.db, state.settings, "MOBILE-ANDROID-01-" + secrets.token_hex(4).upper(), payload.device_name, "BROWSER", browser=True)
    await state.hub.broadcast({"type": "devices_changed"})
    return result


@router.post("/{device_id}/start", status_code=202, dependencies=[Depends(require_admin)])
async def start(device_id: str, payload: SimulationMode, request: Request):
    return await request.app.state.simulations.start(device_id, payload.mode)


@router.post("/{device_id}/stop", dependencies=[Depends(require_admin)])
async def stop(device_id: str, request: Request):
    return await request.app.state.simulations.stop(device_id)


@router.post("/{device_id}/heartbeat", dependencies=[Depends(require_admin)])
async def heartbeat(device_id: str, payload: SimulationMode, request: Request):
    return await request.app.state.simulations.send(device_id, payload.mode)


@router.post("/{device_id}/mismatch", dependencies=[Depends(require_admin)])
async def mismatch(device_id: str, request: Request):
    return await request.app.state.simulations.send(device_id, mismatch=True)
