"""Reproduce the real alias/MAC collision without contacting a physical ESP32."""
from datetime import datetime, timezone
import pytest

MAC = "1C:C3:AB:3C:9B:D4"
ID = "CCTV-ESP32-01"
ALIAS = "cctv-01"
HEADERS = {"X-Device-Command-Token": "regression-command-key"}
IDENTITY = {"device_id": ID, "mac_address": MAC, "ip_address": "192.168.29.50"}
REGISTRATION = IDENTITY | {"device_name": "CCTV CAMERA entrance"}


@pytest.fixture
def physical(app):
    app.state.settings.physical_device_mac = MAC
    app.state.settings.command_token = HEADERS["X-Device-Command-Token"]


def heartbeat(identity=IDENTITY):
    return identity | {"timestamp": datetime.now(timezone.utc).isoformat(), "source": "DEVICE", "communication_mode": "NORMAL"}


def legacy_alias(app):
    # Only old database state can contain the typo; the corrected API rejects it.
    with app.state.db.connect(write=True) as conn:
        conn.execute("INSERT INTO devices(device_id,device_name,mac_address,ip_address,registered_at) VALUES (?,?,?,?,?)",
                     (ALIAS, "CCTV CAMERA entrance", MAC, "192.168.29.38", "2026-11-14T00:00:00+00:00"))
        conn.execute("INSERT INTO whitelist_records(device_id,mac_address,registered_at) VALUES (?,?,?)",
                     (ALIAS, MAC, "2026-11-14T00:00:00+00:00"))


@pytest.mark.parametrize("fields", [
    {"device_id": ALIAS}, {"device_id": ID.lower()}, {"mac_address": "02:00:00:00:00:01"},
])
def test_registration_rejects_inconsistent_configured_hardware_pair(client, auth, physical, fields):
    response = client.post("/api/devices/register", auth=auth, json=REGISTRATION | fields)
    assert response.status_code == 409 and ID in response.json()["detail"]
    assert client.get("/api/devices").json() == []


def test_alias_causes_registration_conflict_not_credential_failure(client, app, physical):
    legacy_alias(app)
    result = client.post("/api/device/heartbeat", json=heartbeat())
    assert result.status_code == 200 and result.json()["classification"] == "UNAUTHORIZED"
    params = {"device_id": ID, "mac_address": MAC.lower().replace(":", "-")}
    assert client.get("/api/device/commands/pending", params=params).status_code == 401
    response = client.get("/api/device/commands/pending", params=params, headers=HEADERS)
    assert response.status_code == 409 and ALIAS in response.json()["detail"] and ID in response.json()["detail"]
    assert client.get("/api/device/commands/pending", params=params | {"device_id": ALIAS}, headers=HEADERS).status_code == 403
    alias = client.get(f"/api/devices/{ALIAS}").json()
    actual = client.get(f"/api/devices/{ID}").json()
    assert alias["status"] == "OFFLINE" and alias["last_seen"] is None
    assert actual["status"] == "OFFLINE" and actual["activity_status"] == "ONLINE"
    assert actual["authorization"] == "UNTRUSTED"


def test_explicit_admin_correction_then_heartbeat_poll_and_ack(client, app, auth, physical):
    legacy_alias(app)
    old = client.post("/api/device/heartbeat", json=heartbeat()).json()
    correction = REGISTRATION | {"mac_address": MAC.lower().replace(":", "-"), "replaces_device_id": ALIAS}
    assert client.post("/api/devices/register", json=correction).status_code == 401
    assert client.post("/api/devices/register", auth=auth, json=REGISTRATION).status_code == 409
    assert client.post("/api/devices/register", auth=auth, json=correction).status_code == 201
    assert client.get(f"/api/devices/{ALIAS}").status_code == 404  # Unused typo only.
    actual = client.get(f"/api/devices/{ID}").json()
    assert actual["expected_mac"] == MAC and actual["ip_address"] == IDENTITY["ip_address"]
    assert actual["last_verified_at"] is None and actual["status"] == "OFFLINE"
    assert client.get("/api/monitoring/events").json()["items"][0]["id"] == old["event_id"]
    assert actual["recent_events"][0]["classification"] == "UNAUTHORIZED"  # No rewritten evidence.
    params = {"device_id": ID, "mac_address": MAC}
    assert client.get("/api/device/commands/pending", params=params).status_code == 401
    assert client.get("/api/device/commands/pending", params=params, headers=HEADERS).json() == {"command": None}
    assert client.post("/api/device/heartbeat", json=heartbeat()).json()["classification"] == "AUTHORIZED"
    assert client.get(f"/api/devices/{ID}").json()["status"] == "ONLINE"
    command = client.post(f"/api/devices/{ID}/commands", auth=auth, json={"command": "BURST"}).json()
    assert command["status"] == "PENDING"
    assert client.get(f"/api/devices/{ID}/commands").json()["current_mode"] == "NORMAL"
    assert client.get("/api/device/commands/pending", params=params, headers=HEADERS).json()["command"]["id"] == command["id"]
    ack = heartbeat() | {"communication_mode": "BURST", "command_id": command["id"], "status": "EXECUTED"}
    assert client.post("/api/device/commands/ack", headers=HEADERS, json=ack).json()["status"] == "ACKNOWLEDGED"
    assert client.get(f"/api/devices/{ID}/commands").json()["current_mode"] == "BURST"


def test_correction_retains_alias_history_and_requires_exact_previous_owner(client, app, auth, physical):
    legacy_alias(app)
    old = client.post("/api/device/heartbeat", json=heartbeat(IDENTITY | {"device_id": ALIAS})).json()
    correction = REGISTRATION | {"replaces_device_id": "not-the-owner"}
    assert client.post("/api/devices/register", auth=auth, json=correction).status_code == 409
    assert client.get(f"/api/devices/{ALIAS}").json()["authorization"] == "TRUSTED"
    assert client.post("/api/devices/register", auth=auth, json=correction | {"replaces_device_id": ALIAS}).status_code == 201
    previous = client.get(f"/api/devices/{ALIAS}").json()
    assert previous["authorization"] == "UNTRUSTED" and previous["last_verified_at"] is None
    assert previous["recent_events"][0]["id"] == old["event_id"]
    assert client.get("/api/monitoring/events").json()["total"] == 1


def test_correction_failure_rolls_back_old_registration(client, app, auth, physical):
    legacy_alias(app)
    with app.state.db.connect(write=True) as conn:
        conn.execute("CREATE TRIGGER fail_registration BEFORE INSERT ON devices WHEN NEW.device_id='CCTV-ESP32-01' BEGIN SELECT RAISE(ABORT,'storage failure'); END")
    response = client.post("/api/devices/register", auth=auth, json=REGISTRATION | {"replaces_device_id": ALIAS})
    assert response.status_code == 409
    assert client.get(f"/api/devices/{ALIAS}").json()["authorization"] == "TRUSTED"
    assert client.get(f"/api/devices/{ID}").status_code == 404
