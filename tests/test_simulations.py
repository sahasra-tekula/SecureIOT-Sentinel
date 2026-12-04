import time
from datetime import datetime, timedelta, timezone


def create(client, auth, device_id="LAPTOP-IOT-01"):
    result = client.post("/api/simulations/devices", auth=auth, json={"device_id":device_id,"device_name":"Controlled laptop","simulator_type":"LAPTOP"})
    assert result.status_code == 201
    return result.json()


def trust(client, auth, profile):
    return client.post("/api/devices/register", auth=auth, json={k:profile[k] for k in ("device_id","device_name","mac_address","ip_address")})


def test_simulators_use_actual_detection_and_never_create_events_on_definition(client, auth, app):
    p = create(client, auth)
    assert client.get("/api/dashboard/stats").json()["total_events"] == 0
    assert client.post("/api/simulations/LAPTOP-IOT-01/heartbeat", auth=auth, json={}).json()["classification"] == "UNAUTHORIZED"
    assert trust(client, auth, p).status_code == 201
    assert client.post("/api/simulations/LAPTOP-IOT-01/heartbeat", auth=auth, json={}).json()["classification"] == "AUTHORIZED"
    assert client.post("/api/simulations/LAPTOP-IOT-01/mismatch", auth=auth).json()["classification"] == "SUSPICIOUS"
    for _ in range(19):
        result = client.post("/api/simulations/LAPTOP-IOT-01/heartbeat", auth=auth, json={"mode":"BURST"}).json()
    assert result["classification"] == "ABNORMAL"
    events = client.get("/api/monitoring/events").json()
    assert events["total"] == 22 and all(e["source"] == "CONTROLLED_TEST" for e in events["items"])
    client.delete("/api/devices/LAPTOP-IOT-01", auth=auth)
    assert client.post("/api/simulations/LAPTOP-IOT-01/heartbeat", auth=auth, json={}).json()["classification"] == "UNAUTHORIZED"
    with app.state.db.connect(write=True) as conn:
        old = (datetime.now(timezone.utc)-timedelta(seconds=30)).isoformat(timespec="milliseconds")
        conn.execute("UPDATE devices SET last_seen=?,last_verified_at=?", (old,old))
    assert client.get("/api/simulations").json()[0]["activity_status"] == "OFFLINE"


def test_simulation_start_stop_and_deduplicated_device_identity(client, auth):
    p = create(client, auth)
    assert trust(client, auth, p).status_code == 201
    assert client.post("/api/simulations/LAPTOP-IOT-01/start", auth=auth, json={"mode":"NORMAL"}).status_code == 202
    assert client.post("/api/simulations/LAPTOP-IOT-01/start", auth=auth, json={"mode":"BURST"}).status_code == 202
    deadline = time.monotonic()+3
    while client.get("/api/monitoring/events").json()["total"] < 2 and time.monotonic() < deadline:
        time.sleep(.03)
    assert client.post("/api/simulations/LAPTOP-IOT-01/stop", auth=auth).json()["running"] is False
    total = client.get("/api/monitoring/events").json()["total"]
    assert total >= 2
    time.sleep(.3)
    assert client.get("/api/monitoring/events").json()["total"] == total
    assert client.post("/api/simulations/devices", auth=auth, json={"device_id":"LAPTOP-IOT-01","device_name":"Duplicate"}).status_code == 409
    assert len(client.get("/api/devices").json()) == 1
    assert client.get("/api/devices").json()[0]["device_kind"] == "SIMULATED"


def test_simulation_controls_are_admin_only_and_physical_identity_is_reserved(client, auth):
    assert client.post("/api/simulations/devices", json={"device_id":"X","device_name":"X"}).status_code == 401
    assert client.post("/api/simulations/devices", auth=auth, json={"device_id":"CCTV-ESP32-01","device_name":"Fake board"}).status_code == 409
    create(client, auth)
    for action in ("start","stop","heartbeat","mismatch"):
        assert client.post(f"/api/simulations/LAPTOP-IOT-01/{action}", json={}).status_code == 401


def test_browser_token_is_scoped_and_works_when_global_ingest_auth_is_enabled(client, app):
    app.state.settings.device_api_token = "private-ingest-key"
    session = client.post("/api/simulations/browser-clients", json={"device_name":"My Android browser"}).json()
    payload = {k:session[k] for k in ("device_id","mac_address","ip_address","source")}
    payload["timestamp"] = datetime.now(timezone.utc).isoformat()
    headers = {"X-Simulation-Token":session["client_token"]}
    assert client.post("/api/device/heartbeat", json=payload).status_code == 401
    assert client.post("/api/device/heartbeat", json=payload, headers=headers).json()["classification"] == "UNAUTHORIZED"
    assert client.post("/api/device/heartbeat", json=payload|{"source":"DEVICE"}, headers=headers).status_code == 403
    assert client.post("/api/device/heartbeat", json=payload|{"device_id":"CCTV-ESP32-01"}, headers=headers).status_code == 401
    public = client.get("/api/simulations").json()[0]
    assert "client_token" not in public and "client_token_hash" not in public
    with app.state.db.connect(write=True) as conn:
        conn.execute("UPDATE simulation_devices SET token_expires_at='2000-01-01T00:00:00+00:00'")
    assert client.post("/api/device/heartbeat", json=payload, headers=headers).status_code == 401
