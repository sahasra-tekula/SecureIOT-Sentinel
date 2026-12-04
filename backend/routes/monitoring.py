from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from starlette.concurrency import run_in_threadpool
from ..database import rows
from ..schemas import Heartbeat, Classification
from ..security import require_device_token
from ..services.detection_engine import process_heartbeat
from ..services.ai_analysis import analyze_incident

router = APIRouter(tags=["monitoring"])


@router.post("/api/device/heartbeat", dependencies=[Depends(require_device_token)])
async def heartbeat(payload: Heartbeat, request: Request, background: BackgroundTasks):
    state = request.app.state
    result = await run_in_threadpool(process_heartbeat, state.db, state.settings, payload)
    await state.hub.broadcast({"type": "heartbeat", "classification": result["classification"], "new_alert": result["new_alert"]})
    if result["new_alert"] and state.settings.openai_api_key:
        background.add_task(auto_analyze, state, result["incident_id"])
    return result


async def auto_analyze(state, incident_id):
    async with state.analysis_semaphore:
        await analyze_incident(state.db, state.settings, incident_id)
        await state.hub.broadcast({"type": "analysis_changed", "incident_id": incident_id})


@router.get("/api/monitoring/events")
def events(request: Request, classification: Classification | None = None,
           device_id: str = Query(default="", max_length=64),
           q: str = Query(default="", max_length=80), limit: int = Query(50, ge=1, le=200),
           offset: int = Query(0, ge=0)):
    conditions, args = ["1=1"], []
    if device_id:
        conditions.append("device_id=?")
        args.append(device_id)
    if classification:
        conditions.append("classification=?")
        args.append(classification)
    if q:
        conditions.append("(device_id LIKE ? OR ip_address LIKE ? OR mac_address LIKE ?)")
        args += [f"%{q}%"] * 3
    where = " AND ".join(conditions)
    with request.app.state.db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM communication_events WHERE {where}", args).fetchone()[0]
        items = rows(conn.execute(f"SELECT * FROM communication_events WHERE {where} ORDER BY id DESC LIMIT ? OFFSET ?", [*args, limit, offset]))
    return {"items": items, "total": total, "limit": limit, "offset": offset}

