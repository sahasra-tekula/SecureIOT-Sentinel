"""Environment-only credentials; fail closed for administrative operations."""
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


@dataclass
class Settings:
    database_path: str = os.getenv("DATABASE_PATH", "data/sentinel.db")
    admin_username: str = os.getenv("ADMIN_USERNAME", "admin")
    admin_password: str = os.getenv("ADMIN_PASSWORD", "")
    cors_origins: tuple = tuple(x.strip() for x in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if x.strip())
    rate_window: int = int(os.getenv("RATE_WINDOW_SECONDS", "10"))
    rate_threshold: int = int(os.getenv("RATE_MESSAGE_THRESHOLD", "20"))
    heartbeat_timeout: int = int(os.getenv("HEARTBEAT_TIMEOUT_SECONDS", "20"))
    alert_cooldown: int = int(os.getenv("ALERT_COOLDOWN_SECONDS", "60"))
    device_api_token: str = os.getenv("DEVICE_API_TOKEN", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    command_token: str = os.getenv("DEVICE_COMMAND_TOKEN", "")
    physical_device_id: str = os.getenv("PHYSICAL_DEVICE_ID", "CCTV-ESP32-01")
    physical_device_mac: str = os.getenv("PHYSICAL_DEVICE_MAC", "1C:C3:AB:3C:9B:D4").upper()
    command_timeout: int = int(os.getenv("COMMAND_TIMEOUT_SECONDS", "60"))
    max_simulated_devices: int = int(os.getenv("MAX_SIMULATED_DEVICES", "32"))
    lan_host: str = os.getenv("SENTINEL_LAN_HOST", "192.168.29.38")
    environment_label: str = os.getenv("ENVIRONMENT_LABEL", "Local environment")

    def __post_init__(self):
        if min(self.rate_window, self.rate_threshold, self.heartbeat_timeout, self.alert_cooldown, self.command_timeout, self.max_simulated_devices) < 1:
            raise ValueError("Detection windows and thresholds must be positive")
        path = Path(self.database_path)
        self.database_path = str(path if path.is_absolute() else BASE_DIR / path)

