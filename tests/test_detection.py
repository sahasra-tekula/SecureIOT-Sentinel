from datetime import datetime, timedelta, timezone


def test_authorized_and_dhcp_change(client, auth, device, heartbeat):
    client.post("/api/devices/register", json=device, auth=auth)
    result = client.post("/api/device/heartbeat", json=heartbeat | {"ip_address": "192.168.1.99"}).json()
    assert result["classification"] == "AUTHORIZED"
    assert result["incident_id"] is None
    assert client.get("/api/alerts").json()["total"] == 0
    row = client.get("/api/devices/CCTV-ESP32-01").json()
    assert row["status"] == "ONLINE" and row["ip_address"] == "192.168.1.99"


def test_unknown_high_alert(client, heartbeat):
    response = client.post("/api/device/heartbeat", json=heartbeat)
    assert response.status_code == 200
    assert response.json()["classification"] == "UNAUTHORIZED"
    alert = client.get("/api/alerts").json()["items"][0]
    assert alert["severity"] == "HIGH" and alert["category"] == "UNAUTHORIZED_DEVICE"


def test_mismatch_is_critical_and_cannot_mark_online(client, auth, device, heartbeat):
    client.post("/api/devices/register", json=device, auth=auth)
    result = client.post("/api/device/heartbeat", json=heartbeat | {"mac_address": "11:22:33:44:55:66"}).json()
    assert result["classification"] == "SUSPICIOUS"
    alert = client.get("/api/alerts").json()["items"][0]
    assert alert["severity"] == "CRITICAL" and alert["expected_mac"] == device["mac_address"]
    row = client.get("/api/devices/CCTV-ESP32-01").json()
    assert row["status"] == "OFFLINE" and row["mac_address"] == device["mac_address"]


def test_sliding_window_and_priority(client, auth, device, heartbeat, app):
    client.post("/api/devices/register", json=device, auth=auth)
    results = [client.post("/api/device/heartbeat", json=heartbeat).json() for _ in range(21)]
    assert all(r["classification"] == "AUTHORIZED" for r in results[:20])
    assert results[20]["classification"] == "ABNORMAL" and results[20]["message_count"] == 21
    assert client.post("/api/device/heartbeat", json=heartbeat | {"mac_address": "11:22:33:44:55:66"}).json()["classification"] == "SUSPICIOUS"
    assert client.post("/api/device/heartbeat", json=heartbeat | {"device_id": "UNKNOWN"}).json()["classification"] == "UNAUTHORIZED"
    old = (datetime.now(timezone.utc) - timedelta(seconds=11)).isoformat(timespec="milliseconds")
    with app.state.db.connect(write=True) as conn:
        conn.execute("UPDATE communication_events SET received_at=?", (old,))
    assert client.post("/api/device/heartbeat", json=heartbeat).json()["classification"] == "AUTHORIZED"


def test_client_clock_cannot_evade_rate_limit(client, auth, device, heartbeat):
    client.post("/api/devices/register", json=device, auth=auth)
    payload = heartbeat | {"timestamp": "2001-01-01T00:00:00Z"}
    for _ in range(21):
        result = client.post("/api/device/heartbeat", json=payload).json()
    assert result["classification"] == "ABNORMAL"


def test_configurable_threshold_and_timeout(client, app, auth, device, heartbeat):
    app.state.settings.rate_threshold = 2
    client.post("/api/devices/register", json=device, auth=auth)
    for _ in range(3):
        response = client.post("/api/device/heartbeat", json=heartbeat).json()
    assert response["classification"] == "ABNORMAL"
    old = (datetime.now(timezone.utc) - timedelta(seconds=30)).isoformat(timespec="milliseconds")
    with app.state.db.connect(write=True) as conn:
        conn.execute("UPDATE devices SET last_verified_at=?", (old,))
    assert client.get("/api/devices").json()[0]["status"] == "OFFLINE"


def test_optional_ingest_token(client, app, heartbeat):
    app.state.settings.device_api_token = "private-ingest"
    assert client.post("/api/device/heartbeat", json=heartbeat).status_code == 401
    assert client.post("/api/device/heartbeat", json=heartbeat, headers={"X-Device-Token": "private-ingest"}).status_code == 200

