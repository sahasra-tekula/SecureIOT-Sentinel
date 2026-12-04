from datetime import datetime, timedelta, timezone
from backend.database import Database

MAC = "1C:C3:AB:3C:9B:D4"


def board(client, app, auth):
    app.state.settings.command_token = "test-command-key"
    app.state.settings.physical_device_mac = MAC
    payload = {"device_id": "CCTV-ESP32-01", "mac_address": MAC, "ip_address": "192.168.29.50", "device_name": "Physical ESP32"}
    assert client.post("/api/devices/register", json=payload, auth=auth).status_code == 201
    return {k: v for k, v in payload.items() if k != "device_name"}


def test_requested_mode_waits_for_delivery_and_ack(client, app, auth):
    identity = board(client, app, auth)
    assert client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "BURST"}).status_code == 401
    created = client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "BURST"}, auth=auth)
    assert created.status_code == 202 and created.json()["status"] == "PENDING"
    assert client.get("/api/devices/CCTV-ESP32-01/commands").json()["current_mode"] is None
    headers = {"X-Device-Command-Token": "test-command-key"}
    params = {"device_id": identity["device_id"], "mac_address": MAC}
    assert client.get("/api/device/commands/pending", params=params).status_code == 401
    first = client.get("/api/device/commands/pending", params=params, headers=headers).json()["command"]
    second = client.get("/api/device/commands/pending", params=params, headers=headers).json()["command"]
    assert first["id"] == second["id"]
    ack = identity | {"timestamp": datetime.now(timezone.utc).isoformat(), "command_id": first["id"], "communication_mode": "BURST"}
    assert client.post("/api/device/commands/ack", json=ack, headers=headers).json()["status"] == "ACKNOWLEDGED"
    assert client.post("/api/device/commands/ack", json=ack, headers=headers).json()["status"] == "ACKNOWLEDGED"
    status = client.get("/api/devices/CCTV-ESP32-01/commands").json()
    assert status["current_mode"] == "BURST" and status["confirmation_source"] == "ACK"
    assert client.get("/api/device/commands/pending", params=params, headers=headers).json()["command"] is None
    with Database(app.state.settings.database_path).connect() as conn:
        assert conn.execute("SELECT status FROM device_commands").fetchone()[0] == "ACKNOWLEDGED"


def test_commands_require_real_whitelisted_identity_and_correct_ack(client, app, auth):
    app.state.settings.command_token = "test-command-key"
    assert client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "NORMAL"}, auth=auth).status_code == 409
    identity = board(client, app, auth)
    command = client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "BURST"}, auth=auth).json()
    assert client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "NORMAL"}, auth=auth).status_code == 409
    headers = {"X-Device-Command-Token": "test-command-key"}
    assert client.get("/api/device/commands/pending", params={"device_id": identity["device_id"], "mac_address": "02:00:00:00:00:01"}, headers=headers).status_code == 403
    client.get("/api/device/commands/pending", params={"device_id": identity["device_id"], "mac_address": MAC}, headers=headers)
    ack = identity | {"timestamp": datetime.now(timezone.utc).isoformat(), "command_id": command["id"], "communication_mode": "NORMAL"}
    assert client.post("/api/device/commands/ack", json=ack, headers=headers).json()["status"] == "FAILED"


def test_command_timeout_rejects_late_ack_and_allows_next_command(client, app, auth):
    identity = board(client, app, auth)
    command = client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "NORMAL"}, auth=auth).json()
    with app.state.db.connect(write=True) as conn:
        conn.execute("UPDATE device_commands SET expires_at=?", ((datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(),))
    status = client.get("/api/devices/CCTV-ESP32-01/commands").json()
    assert status["latest_command"]["status"] == "TIMED_OUT" and status["current_mode"] is None
    ack = identity | {"timestamp": datetime.now(timezone.utc).isoformat(), "command_id": command["id"], "communication_mode": "NORMAL"}
    assert client.post("/api/device/commands/ack", json=ack, headers={"X-Device-Command-Token": "test-command-key"}).status_code == 410
    assert client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "STATUS"}, auth=auth).status_code == 202


def test_heartbeat_report_is_evidence_but_does_not_ack_a_command(client, app, auth):
    identity = board(client, app, auth)
    client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "BURST"}, auth=auth)
    payload = identity | {"timestamp": datetime.now(timezone.utc).isoformat(), "communication_mode": "NORMAL"}
    client.post("/api/device/heartbeat", json=payload)
    state = client.get("/api/devices/CCTV-ESP32-01/commands").json()
    assert state["current_mode"] == "NORMAL" and state["latest_command"]["status"] == "PENDING"
    client.post("/api/device/heartbeat", json=payload | {"communication_mode": "BURST", "source": "CONTROLLED_TEST"})
    assert client.get("/api/devices/CCTV-ESP32-01/commands").json()["current_mode"] == "NORMAL"
    headers = {"X-Device-Command-Token": "test-command-key"}
    client.get("/api/device/commands/pending", params={"device_id": identity["device_id"], "mac_address": MAC}, headers=headers)
    fake_ack = payload | {"source": "CONTROLLED_TEST", "command_id": state["latest_command"]["id"]}
    assert client.post("/api/device/commands/ack", json=fake_ack, headers=headers).status_code == 403


def test_pending_command_survives_restart_and_revocation_cancels_it(client, app, auth):
    from fastapi.testclient import TestClient
    from backend.main import create_app
    identity = board(client, app, auth)
    created = client.post("/api/devices/CCTV-ESP32-01/commands", json={"command": "STATUS"}, auth=auth).json()
    with TestClient(create_app(app.state.settings)) as restarted:
        polled = restarted.get("/api/device/commands/pending", params={"device_id": identity["device_id"], "mac_address": MAC}, headers={"X-Device-Command-Token": "test-command-key"}).json()
        assert polled["command"]["id"] == created["id"]
        restarted.delete("/api/devices/CCTV-ESP32-01", auth=auth)
        assert restarted.get("/api/devices/CCTV-ESP32-01/commands").json()["latest_command"]["status"] == "FAILED"
