from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from backend.config import Settings
from backend.main import create_app


@pytest.fixture
def settings(tmp_path):
    return Settings(database_path=str(tmp_path / "test.db"), admin_username="operator",
                    admin_password="test-password", openai_api_key="", device_api_token="",
                    command_token="", physical_device_id="CCTV-ESP32-01", physical_device_mac="AA:BB:CC:DD:EE:01")


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client


@pytest.fixture
def auth():
    return ("operator", "test-password")


@pytest.fixture
def device():
    return {"device_id": "CCTV-ESP32-01", "device_name": "Entrance camera",
            "mac_address": "AA:BB:CC:DD:EE:01", "ip_address": "192.168.1.40"}


@pytest.fixture
def heartbeat(device):
    return {k: v for k, v in device.items() if k != "device_name"} | {
        "timestamp": datetime.now(timezone.utc).isoformat(), "communication_mode": "NORMAL", "source": "CONTROLLED_TEST"}

