from backend.database import Database


def test_dedup_retains_every_event(client, heartbeat):
    for _ in range(5):
        client.post("/api/device/heartbeat", json=heartbeat)
    assert client.get("/api/monitoring/events").json()["total"] == 5
    alerts = client.get("/api/alerts").json()
    assert alerts["total"] == 1 and alerts["items"][0]["occurrences"] == 5
    assert client.get("/api/incidents/1").json()["analysis"]["provenance"] == "FALLBACK"


def test_status_auth_filters_and_recurrence(client, heartbeat, auth):
    client.post("/api/device/heartbeat", json=heartbeat)
    assert client.get("/api/alerts?severity=CRITICAL").json()["total"] == 0
    assert client.get("/api/alerts?category=UNAUTHORIZED_DEVICE").json()["total"] == 1
    assert client.patch("/api/alerts/1/status", json={"status": "RESOLVED"}).status_code == 401
    assert client.patch("/api/alerts/1/status", json={"status": "INVALID"}, auth=auth).status_code == 422
    assert client.patch("/api/alerts/1/status", json={"status": "INVESTIGATING"}, auth=auth).status_code == 200
    assert client.get("/api/alerts?status=INVESTIGATING").json()["total"] == 1
    client.patch("/api/alerts/1/status", json={"status": "RESOLVED"}, auth=auth)
    assert client.post("/api/device/heartbeat", json=heartbeat).json()["new_alert"] is True
    assert client.get("/api/alerts").json()["total"] == 2


def test_persistence_and_relations(client, app, heartbeat):
    client.post("/api/device/heartbeat", json=heartbeat)
    reopened = Database(app.state.settings.database_path)
    with reopened.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM security_incidents").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM security_recommendations").fetchone()[0] >= 3
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_missing_and_bad_filters(client, auth):
    assert client.get("/api/alerts/900").status_code == 404
    assert client.get("/api/incidents/900").status_code == 404
    assert client.post("/api/incidents/900/analyze", auth=auth).status_code == 404
    assert client.patch("/api/alerts/900/status", json={"status": "RESOLVED"}, auth=auth).status_code == 404
    assert client.get("/api/alerts?severity=FATAL").status_code == 422
    assert client.get("/api/monitoring/events?limit=0").status_code == 422

