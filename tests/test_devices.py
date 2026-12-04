def test_registration_requires_admin(client, device):
    assert client.post("/api/devices/register", json=device).status_code == 401
    assert client.post("/api/devices/register", json=device, auth=("operator", "bad")).status_code == 401


def test_register_normalize_and_details(client, auth, device):
    device["mac_address"] = "aa-bb-cc-dd-ee-01"
    assert client.post("/api/devices/register", json=device, auth=auth).status_code == 201
    row = client.get("/api/devices/CCTV-ESP32-01").json()
    assert row["expected_mac"] == "AA:BB:CC:DD:EE:01"
    assert row["authorization"] == "TRUSTED" and row["status"] == "OFFLINE"
    assert row["recent_events"] == []


def test_duplicate_ids_and_macs_rejected(client, auth, device):
    client.post("/api/devices/register", json=device, auth=auth)
    assert client.post("/api/devices/register", json=device, auth=auth).status_code == 409
    other = device | {"device_id": "OTHER"}
    assert client.post("/api/devices/register", json=other, auth=auth).status_code == 409
    assert len(client.get("/api/devices").json()) == 1


def test_removal_preserves_history_and_revokes(client, auth, device, heartbeat):
    client.post("/api/devices/register", json=device, auth=auth)
    client.post("/api/device/heartbeat", json=heartbeat)
    assert client.delete("/api/devices/CCTV-ESP32-01").status_code == 401
    assert client.delete("/api/devices/CCTV-ESP32-01", auth=auth).status_code == 200
    assert client.get("/api/monitoring/events").json()["total"] == 1
    assert client.post("/api/device/heartbeat", json=heartbeat).json()["classification"] == "UNAUTHORIZED"


def test_validation(client, auth, device, heartbeat):
    for fields in ({"mac_address": "invalid"}, {"ip_address": "999.999.1.2"}, {"device_id": "<script>"}, {"device_name": "<b>camera</b>"}):
        assert client.post("/api/devices/register", json=device | fields, auth=auth).status_code == 422
    assert client.post("/api/device/heartbeat", json=heartbeat | {"timestamp": "2026-01-01T00:00:00"}).status_code == 422
    assert client.post("/api/device/heartbeat", json=heartbeat | {"extra": "field"}).status_code == 422
    assert client.get("/api/devices/ABSENT").status_code == 404


def test_unconfigured_admin_fails_closed(client, app, device):
    app.state.settings.admin_password = ""
    assert client.post("/api/devices/register", json=device).status_code == 503

