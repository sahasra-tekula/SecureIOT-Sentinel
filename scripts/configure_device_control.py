"""Provision a local command credential without printing it or changing Wi-Fi settings."""
import re
import secrets
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def configure(root=ROOT):
    env_path = root / "backend" / ".env"
    header_path = root / "esp32_firmware" / "secureiot_sentinel" / "config.h"
    if not env_path.exists() or not header_path.exists():
        raise SystemExit("Create backend/.env and copy firmware config.example.h to config.h first.")
    env_text, header = env_path.read_text(encoding="utf-8"), header_path.read_text(encoding="utf-8-sig")
    env_token = dotenv_values(env_path).get("DEVICE_COMMAND_TOKEN", "") or ""
    pattern = r'constexpr char DEVICE_COMMAND_TOKEN\[\]\s*=\s*"([^"]*)"\s*;'
    existing = re.search(pattern, header)
    header_token = existing.group(1) if existing else ""
    if env_token and header_token and env_token != header_token:
        raise SystemExit("Existing command credentials differ; reconcile the two local files manually. Neither was changed.")
    token = env_token or header_token or secrets.token_urlsafe(32)
    if not env_token:
        line = f"DEVICE_COMMAND_TOKEN={token}"
        env_text = re.sub(r'^DEVICE_COMMAND_TOKEN=.*$', line, env_text, flags=re.M) if re.search(r'^DEVICE_COMMAND_TOKEN=', env_text, re.M) else env_text.rstrip() + "\n" + line + "\n"
        env_path.write_text(env_text, encoding="utf-8")
    declaration = f'constexpr char DEVICE_COMMAND_TOKEN[] = "{token}";'
    if existing:
        header = re.sub(pattern, lambda _: declaration, header)
    else:
        header = header.rstrip() + "\n\n// Local-only command polling credential. Never commit config.h.\n" + declaration + "\n"
    header_path.write_text(header, encoding="utf-8")
    return True


if __name__ == "__main__":
    configure()
    print("Configured matching local command credentials; their value was not displayed.")
    print("Existing Wi-Fi credentials and heartbeat URL were preserved. Restart the backend and upload the updated firmware.")
