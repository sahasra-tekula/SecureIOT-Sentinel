def test_empty_stats_and_analytics(client):
    stats = client.get("/api/dashboard/stats").json()
    assert stats["total_events"] == 0 and stats["network_status"] == "AWAITING_TELEMETRY"
    data = client.get("/api/analytics").json()
    assert len(data["timeline"]) == 24 and sum(data["activity"].values()) == 0
    assert client.get("/api/analytics?hours=0").status_code == 422


def test_stats_analytics_and_pagination(client, heartbeat, auth, device):
    client.post("/api/devices/register", json=device, auth=auth)
    client.post("/api/device/heartbeat", json=heartbeat)
    client.post("/api/device/heartbeat", json=heartbeat | {"device_id": "UNKNOWN"})
    stats = client.get("/api/dashboard/stats").json()
    assert stats["total_devices"] == stats["active_devices"] == stats["unauthorized_devices"] == 1
    assert stats["high_alerts"] == stats["total_incidents"] == 1
    assert stats["controlled_test_events"] == 2
    data = client.get("/api/analytics?hours=1").json()
    assert data["activity"]["AUTHORIZED"] == data["activity"]["UNAUTHORIZED"] == 1
    assert sum(row["incidents"] for row in data["timeline"]) == 1
    assert client.get("/api/monitoring/events?classification=AUTHORIZED").json()["total"] == 1
    assert client.get("/api/monitoring/events?q=UNKNOWN").json()["total"] == 1
    assert len(client.get("/api/monitoring/events?limit=1&offset=1").json()["items"]) == 1


def test_realtime_and_origin_validation(client, heartbeat):
    with client.websocket_connect("/ws/alerts", headers={"origin": "http://localhost:5173"}) as ws:
        assert ws.receive_json()["type"] == "connected"
        client.post("/api/device/heartbeat", json=heartbeat)
        event = ws.receive_json()
        assert event["type"] == "heartbeat" and event["new_alert"] is True
        ws.send_text("ping")
        assert ws.receive_json()["type"] == "pong"
    from starlette.websockets import WebSocketDisconnect
    import pytest
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/alerts", headers={"origin": "https://untrusted.example"}):
            pass

