"""An integration check exclusively against the isolated loopback QA backend."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
auth = ("qa-operator", "local-verification-only")
with httpx.Client(base_url="http://127.0.0.1:8001", timeout=20) as client:
    before = client.get("/api/dashboard/stats").json()
    response = client.post("/api/device/heartbeat", json={
        "device_id": "UI-LIVE-CHECK", "mac_address": "02:00:00:00:00:33",
        "ip_address": "192.0.2.33", "timestamp": datetime.now(timezone.utc).isoformat(),
        "communication_mode": "NORMAL", "source": "CONTROLLED_TEST"})
    response.raise_for_status()
    event = response.json()
    assert event["classification"] == "UNAUTHORIZED"
    after = client.get("/api/dashboard/stats").json()
    assert after["total_events"] == before["total_events"] + 1
    assert after["controlled_test_events"] == after["total_events"]
    analysis = client.post(f"/api/incidents/{event['incident_id']}/analyze", auth=auth)
    analysis.raise_for_status()
    assert analysis.json()["provenance"] == "FALLBACK"
    assert client.get("/api/auth/me", auth=auth).status_code == 200
    assert client.get("/api/monitoring/events?q=UI-LIVE-CHECK").json()["total"] >= 1
with sqlite3.connect(ROOT / "artifacts" / "integration.db") as conn:
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert conn.execute("SELECT COUNT(*) FROM communication_events").fetchone()[0] == after["total_events"]
with sqlite3.connect(ROOT / "backend" / "data" / "sentinel.db") as conn:
    assert conn.execute("SELECT COUNT(*) FROM communication_events").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM whitelist_records").fetchone()[0] == 0
result = {"checked_at": datetime.now(timezone.utc).isoformat(), "isolated_test_database": True,
          "events": after["total_events"], "all_events_labeled_controlled_test": True,
          "incidents": after["total_incidents"], "new_event": event,
          "analysis_provenance": analysis.json()["provenance"], "foreign_keys_valid": True,
          "operational_database_empty": True}
(ROOT / "artifacts" / "live-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
print(json.dumps(result, indent=2))

