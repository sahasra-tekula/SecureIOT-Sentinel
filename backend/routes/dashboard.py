from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Query, Request
from ..database import rows, utcnow
from ..services.whitelist_service import list_devices

router = APIRouter(tags=["dashboard"])


@router.get("/api/dashboard/stats")
def stats(request: Request):
    state = request.app.state
    devices = list_devices(state.db, state.settings)
    with state.db.connect() as conn:
        scalar = lambda query: conn.execute(query).fetchone()[0]
        result = {
            "participants": len(devices),
            "physical_devices": sum(d["device_kind"] == "PHYSICAL" for d in devices),
            "simulated_devices": sum(d["device_kind"] == "SIMULATED" for d in devices),
            "unknown_origin_devices": sum(d["device_kind"] == "UNKNOWN" for d in devices),
            "active_participants": sum(d["activity_status"] == "ONLINE" for d in devices),
            "environment_label": state.settings.environment_label,
            "total_devices": sum(d["authorization"] == "TRUSTED" for d in devices),
            "active_devices": sum(d["status"] == "ONLINE" for d in devices),
            "unauthorized_devices": scalar("SELECT COUNT(DISTINCT device_id) FROM communication_events WHERE classification='UNAUTHORIZED'"),
            "total_incidents": scalar("SELECT COUNT(*) FROM security_incidents"),
            "open_incidents": scalar("SELECT COUNT(*) FROM security_incidents WHERE status!='RESOLVED'"),
            "critical_alerts": scalar("SELECT COUNT(*) FROM security_incidents WHERE severity='CRITICAL' AND status!='RESOLVED'"),
            "high_alerts": scalar("SELECT COUNT(*) FROM security_incidents WHERE severity='HIGH' AND status!='RESOLVED'"),
            "total_events": scalar("SELECT COUNT(*) FROM communication_events"),
            "controlled_test_events": scalar("SELECT COUNT(*) FROM communication_events WHERE source='CONTROLLED_TEST'"),
            "analysis_mode": "LLM_ENABLED" if state.settings.openai_api_key else "DETERMINISTIC",
            "rate_window_seconds": state.settings.rate_window,
            "rate_message_threshold": state.settings.rate_threshold,
            "heartbeat_timeout_seconds": state.settings.heartbeat_timeout,
            "server_time": utcnow(),
            "mobile_client_url": f"http://{state.settings.lan_host}:5173/browser-client",
        }
    result["network_status"] = "ATTENTION" if result["open_incidents"] else ("MONITORING" if result["total_events"] else "AWAITING_TELEMETRY")
    return result


@router.get("/api/analytics")
def analytics(request: Request, hours: int = Query(24, ge=1, le=168)):
    now = datetime.now(timezone.utc)
    step = hours * 3600 // 24
    end_bucket = int(now.timestamp()) // step
    start_bucket = end_bucket - 23
    cutoff = datetime.fromtimestamp(start_bucket * step, timezone.utc).isoformat(timespec="milliseconds")
    with request.app.state.db.connect() as conn:
        activity = {key: 0 for key in ("AUTHORIZED", "UNAUTHORIZED", "SUSPICIOUS", "ABNORMAL")}
        activity.update({r["classification"]: r["n"] for r in conn.execute("SELECT classification,COUNT(*) n FROM communication_events WHERE received_at>=? GROUP BY classification", (cutoff,))})
        categories = {key: 0 for key in ("UNAUTHORIZED_DEVICE", "MAC_MISMATCH", "ABNORMAL_COMMUNICATION")}
        categories.update({r["category"]: r["n"] for r in conn.execute("SELECT category,COUNT(*) n FROM security_incidents WHERE opened_at>=? GROUP BY category", (cutoff,))})
        severities = {key: 0 for key in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
        severities.update({r["severity"]: r["n"] for r in conn.execute("SELECT severity,COUNT(*) n FROM security_incidents WHERE opened_at>=? GROUP BY severity", (cutoff,))})
        timeline = {bucket: {"timestamp": datetime.fromtimestamp(bucket * step, timezone.utc).isoformat(),
                    "authorized": 0, "unauthorized": 0, "suspicious": 0, "abnormal": 0, "incidents": 0}
                    for bucket in range(start_bucket, end_bucket + 1)}
        event_rows = conn.execute("""SELECT CAST(strftime('%s',received_at) AS INTEGER)/? bucket,
          classification,COUNT(*) n FROM communication_events WHERE received_at>=? GROUP BY bucket,classification""", (step, cutoff))
        for row in event_rows:
            if row["bucket"] in timeline:
                timeline[row["bucket"]][row["classification"].lower()] = row["n"]
        incident_rows = conn.execute("""SELECT CAST(strftime('%s',opened_at) AS INTEGER)/? bucket,
          COUNT(*) n FROM security_incidents WHERE opened_at>=? GROUP BY bucket""", (step, cutoff))
        for row in incident_rows:
            if row["bucket"] in timeline:
                timeline[row["bucket"]]["incidents"] = row["n"]
        frequency = rows(conn.execute("""SELECT device_id,COUNT(*) messages FROM communication_events
          WHERE received_at>=? GROUP BY device_id ORDER BY messages DESC LIMIT 8""", (cutoff,)))
    return {"hours": hours, "bucket_seconds": step, "activity": activity, "categories": categories,
            "severities": severities, "timeline": list(timeline.values()), "device_frequency": frequency,
            "generated_at": utcnow()}

