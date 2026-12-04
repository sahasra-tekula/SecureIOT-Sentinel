from fastapi import APIRouter, Depends, Header, Query, Request
from starlette.concurrency import run_in_threadpool
from ..schemas import CommandCreate, CommandAck, Identity
from ..security import require_admin
from ..services.command_service import create_command, command_status, poll_command, acknowledge

router = APIRouter(tags=["physical device commands"])


@router.get("/api/devices/{device_id}/commands")
def status(device_id: str, request: Request):
    return command_status(request.app.state.db, request.app.state.settings, device_id)


@router.post("/api/devices/{device_id}/commands", status_code=202)
async def create(device_id: str, payload: CommandCreate, request: Request, username: str = Depends(require_admin)):
    state = request.app.state
    result = await run_in_threadpool(create_command, state.db, state.settings, device_id, payload.command, username)
    await state.hub.broadcast({"type": "command_changed", "device_id": device_id})
    return result


@router.get("/api/device/commands/pending")
async def pending(request: Request, device_id: str = Query(max_length=64), mac_address: str = Query(max_length=17),
                  x_device_command_token: str = Header(default="")):
    # Use the existing identity validator rather than trusting query-string MAC spelling.
    from pydantic import ValidationError
    from fastapi import HTTPException
    try:
        identity = Identity(device_id=device_id, mac_address=mac_address, ip_address="127.0.0.1")
    except ValidationError:
        raise HTTPException(422, "Invalid device identity.") from None
    state = request.app.state
    result = await run_in_threadpool(poll_command, state.db, state.settings, identity.device_id, identity.mac_address, x_device_command_token)
    if result:
        await state.hub.broadcast({"type": "command_changed", "device_id": device_id})
    return {"command": result}


@router.post("/api/device/commands/ack")
async def ack(payload: CommandAck, request: Request, x_device_command_token: str = Header(default="")):
    state = request.app.state
    result = await run_in_threadpool(acknowledge, state.db, state.settings, payload, x_device_command_token)
    await state.hub.broadcast({"type": "command_changed", "device_id": payload.device_id})
    return result
