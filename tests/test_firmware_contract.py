"""Check the sketch's real JSON template against the existing API, without hardware."""
import json
import re
from pathlib import Path
from urllib.parse import urlparse
import pytest
from backend.schemas import Heartbeat

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "esp32_firmware" / "secureiot_sentinel"


def firmware_payload(mode):
    source = (SKETCH / "secureiot_sentinel.ino").read_text(encoding="utf-8-sig")
    literal = re.search(r'HEARTBEAT_JSON_FORMAT\[\]\s*=\s*("(?:[^"\\]|\\.)*")\s*;', source)
    assert literal, "The firmware JSON template must be available for contract validation"
    template = json.loads(literal.group(1))
    # Illustrative test identities only. These are not firmware MAC/IP constants.
    return json.loads(template % ("CCTV-ESP32-01", "02:00:00:00:00:01", "192.168.29.50",
                                 "2026-11-13T06:00:00Z", mode))


@pytest.mark.parametrize("mode", ["NORMAL", "BURST"])
def test_firmware_json_matches_actual_pydantic_contract(mode):
    validated = Heartbeat.model_validate(firmware_payload(mode))
    assert validated.communication_mode == mode
    assert validated.source == "DEVICE"
    assert validated.timestamp.utcoffset().total_seconds() == 0


def test_firmware_uses_actual_route_and_runtime_identity():
    config = (SKETCH / "config.example.h").read_text(encoding="utf-8")
    url = urlparse(re.search(r'BACKEND_URL\[\]\s*=\s*"([^"]+)"', config).group(1))
    assert url.path == "/api/device/heartbeat" and url.port == 8000 and url.hostname == "192.168.29.38"
    source = (SKETCH / "secureiot_sentinel.ino").read_text(encoding="utf-8-sig")
    assert "WiFi.macAddress()" in source and "WiFi.localIP()" in source
    assert "WiFi.mode(WIFI_STA)" in source


def test_firmware_payload_is_accepted_and_detected_by_existing_api(client, auth, app):
    payload = firmware_payload("NORMAL")
    app.state.settings.physical_device_mac = payload["mac_address"]
    registration = {key: payload[key] for key in ("device_id", "mac_address", "ip_address")}
    registration["device_name"] = "Firmware contract test (no hardware)"
    assert client.post("/api/devices/register", json=registration, auth=auth).status_code == 201
    response = client.post("/api/device/heartbeat", json=payload)
    assert response.status_code == 200 and response.json()["classification"] == "AUTHORIZED"
    for _ in range(20):
        response = client.post("/api/device/heartbeat", json=firmware_payload("BURST"))
    assert response.json()["classification"] == "ABNORMAL" and response.json()["message_count"] == 21
