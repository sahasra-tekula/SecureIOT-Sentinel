from fastapi import APIRouter, Depends, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool
from ..database import rows
from ..schemas import Severity, Category, IncidentStatus, StatusUpdate
from ..security import require_admin
from ..services.ai_analysis import latest_analysis

router = APIRouter(prefix="/api/alerts", tags=["alerts"])
ALERT_SELECT = """SELECT a.id AS alert_id, a.created_at, i.*, i.id AS incident_id
 FROM security_alerts a JOIN security_incidents i ON a.incident_id=i.id"""


@router.get("")
def alerts(request: Request, severity: Severity | None = None, category: Category | None = None,
           status: IncidentStatus | None = None, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    conditions, args = ["1=1"], []
    for field, value in (("severity", severity), ("category", category), ("status", status)):
        if value:
            conditions.append(f"i.{field}=?")
            args.append(value)
    where = " AND ".join(conditions)
    with request.app.state.db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM security_incidents i WHERE {where}", args).fetchone()[0]
        items = rows(conn.execute(f"{ALERT_SELECT} WHERE {where} ORDER BY a.id DESC LIMIT ? OFFSET ?", [*args, limit, offset]))
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{alert_id}")
def alert_detail(alert_id: int, request: Request):
    with request.app.state.db.connect() as conn:
        row = conn.execute(f"{ALERT_SELECT} WHERE a.id=?", (alert_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Alert not found.")
        result = dict(row)
        result["analysis"] = latest_analysis(conn, row["incident_id"])
    return result


@router.patch("/{alert_id}/status", dependencies=[Depends(require_admin)])
async def update_status(alert_id: int, payload: StatusUpdate, request: Request):
    def save():
        with request.app.state.db.connect(write=True) as conn:
            row = conn.execute("SELECT incident_id FROM security_alerts WHERE id=?", (alert_id,)).fetchone()
            if not row:
                raise HTTPException(404, "Alert not found.")
            conn.execute("UPDATE security_incidents SET status=? WHERE id=?", (payload.status, row["incident_id"]))
            return row["incident_id"]
    incident_id = await run_in_threadpool(save)
    await request.app.state.hub.broadcast({"type": "incident_changed", "incident_id": incident_id})
    return {"alert_id": alert_id, "incident_id": incident_id, "status": payload.status}

