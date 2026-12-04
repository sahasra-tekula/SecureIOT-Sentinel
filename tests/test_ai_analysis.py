import httpx


def test_fallback_regeneration_persisted_and_clearly_labeled(client, heartbeat, auth, app):
    client.post("/api/device/heartbeat", json=heartbeat)
    assert client.post("/api/incidents/1/analyze").status_code == 401
    result = client.post("/api/incidents/1/analyze", auth=auth).json()
    assert result["provenance"] == "FALLBACK"
    assert "Controlled software test" in result["summary"]
    assert len(result["recommendations"]) >= 3
    with app.state.db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM ai_incident_summaries").fetchone()[0] == 2
    assert client.get("/api/incidents/1").json()["analysis"]["id"] == result["id"]


def test_llm_failure_does_not_interrupt_detection(client, app, heartbeat, auth, monkeypatch):
    client.post("/api/device/heartbeat", json=heartbeat)
    app.state.settings.openai_api_key = "test-not-a-real-key"
    async def failed(*args, **kwargs):
        raise httpx.ConnectError("offline")
    monkeypatch.setattr(httpx.AsyncClient, "post", failed)
    result = client.post("/api/incidents/1/analyze", auth=auth).json()
    assert result["provenance"] == "FALLBACK" and "failed" in result["fallback_reason"]
    assert client.post("/api/device/heartbeat", json=heartbeat).json()["classification"] == "UNAUTHORIZED"


def test_llm_structured_output_validated(client, app, heartbeat, auth, monkeypatch):
    client.post("/api/device/heartbeat", json=heartbeat)
    app.state.settings.openai_api_key = "test-not-a-real-key"
    async def response(*args, **kwargs):
        assert kwargs["json"]["store"] is False
        assert kwargs["json"]["text"]["format"]["strict"] is True
        return httpx.Response(200, request=httpx.Request("POST", "https://api.openai.com/v1/responses"),
          json={"output": [{"content": [{"type": "output_text", "text": '{"summary":"A controlled test identity was absent from the whitelist.","recommendations":["Review the registration record."]}'}]}]})
    monkeypatch.setattr(httpx.AsyncClient, "post", response)
    result = client.post("/api/incidents/1/analyze", auth=auth).json()
    assert result["provenance"] == "LLM" and result["model"] == app.state.settings.openai_model
    assert client.get("/api/incidents/1").json()["category"] == "UNAUTHORIZED_DEVICE"


def test_invalid_llm_output_falls_back(client, app, heartbeat, auth, monkeypatch):
    client.post("/api/device/heartbeat", json=heartbeat)
    app.state.settings.openai_api_key = "test-not-a-real-key"
    async def invalid(*args, **kwargs):
        return httpx.Response(200, request=httpx.Request("POST", "https://api.openai.com/v1/responses"), json={"output": []})
    monkeypatch.setattr(httpx.AsyncClient, "post", invalid)
    assert client.post("/api/incidents/1/analyze", auth=auth).json()["provenance"] == "FALLBACK"

