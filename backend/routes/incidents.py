from fastapi import APIRouter, Depends, HTTPException, Query, Request
from ..database import rows
from ..security import require_admin
from ..services.ai_analysis import latest_analysis, analyze_incident

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.get("")
def incidents(request: Request, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    with request.app.state.db.connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM security_incidents").fetchone()[0]
        items = rows(conn.execute("SELECT * FROM security_incidents ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)))
        for item in items:
            item["analysis"] = latest_analysis(conn, item["id"])
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{incident_id}")
def incident_detail(incident_id: int, request: Request):
    with request.app.state.db.connect() as conn:
        row = conn.execute("SELECT * FROM security_incidents WHERE id=?", (incident_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Incident not found.")
        result = dict(row)
        result["analysis"] = latest_analysis(conn, incident_id)
        result["events"] = rows(conn.execute("""SELECT * FROM communication_events WHERE device_id=?
          AND received_at>=? AND received_at<=? ORDER BY id DESC LIMIT 50""", (row["device_id"], row["opened_at"], row["last_seen"])))
        result["alert_id"] = conn.execute("SELECT id FROM security_alerts WHERE incident_id=?", (incident_id,)).fetchone()[0]
    return result


@router.post("/{incident_id}/analyze", dependencies=[Depends(require_admin)])
async def analyze(incident_id: int, request: Request):
    state = request.app.state
    async with state.analysis_semaphore:
        result = await analyze_incident(state.db, state.settings, incident_id)
    if result is None:
        raise HTTPException(404, "Incident not found.")
    await state.hub.broadcast({"type": "analysis_changed", "incident_id": incident_id})
    return result

