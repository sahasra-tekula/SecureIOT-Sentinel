from fastapi import APIRouter, Request
from ..database import utcnow
from ..services.whitelist_service import list_devices

router = APIRouter(tags=["logical topology"])


@router.get("/api/topology")
def topology(request: Request):
    state = request.app.state
    devices = list_devices(state.db, state.settings)
    links = [{"source":d["device_id"], "target":"fastapi", "event_count":d["event_count"],
              "last_seen":d["last_seen"], "active":d["activity_status"] == "ONLINE",
              "meaning":"Recorded heartbeat requests for this reported identity"}
             for d in devices if d["event_count"] > 0]
    return {"devices":devices, "links":links, "generated_at":utcnow(),
            "network_context":f"Configured LAN at {state.settings.lan_host}; router links are not discovered",
            "components":[{"id":"fastapi","name":"FastAPI","role":"Heartbeat and command API"},
                          {"id":"detection","name":"Detection engine","role":"Deterministic identity and rate rules"},
                          {"id":"sqlite","name":"SQLite","role":"Persistent events, incidents and commands"},
                          {"id":"dashboard","name":"React dashboard","role":"REST queries and WebSocket invalidation"}],
            "architecture_links":[{"source":"fastapi","target":"detection"},
                                  {"source":"detection","target":"sqlite"},
                                  {"source":"fastapi","target":"dashboard"}],
            "scope":"Logical application participants and recorded API traffic. This is not a LAN scan or physical network discovery."}
