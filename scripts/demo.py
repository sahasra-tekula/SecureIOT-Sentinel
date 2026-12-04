"""Controlled software requests against your own Sentinel instance.

All traffic is labeled CONTROLLED_TEST. No packet spoofing, discovery, or attacks.
By default this script will NOT register a fictional device in your whitelist.
Use --software-only to explicitly create a test identity for an isolated lab DB.
"""
import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / "backend" / ".env")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("scenario", choices=["normal", "unknown", "mismatch", "burst", "all"])
parser.add_argument("--url", default="http://127.0.0.1:8000")
parser.add_argument("--device-id", default="CCTV-ESP32-01")
parser.add_argument("--software-only", action="store_true", help="Explicitly register LAB-ESP32-TEST, not a physical device")
args = parser.parse_args()
auth = (os.getenv("ADMIN_USERNAME", "admin"), os.getenv("ADMIN_PASSWORD", ""))
headers = {"X-Device-Token": os.getenv("DEVICE_API_TOKEN", "")}
client = httpx.Client(base_url=args.url.rstrip("/"), timeout=25, headers=headers)


def checked(response):
    response.raise_for_status()
    return response.json()


if args.software_only:
    device_id = "LAB-ESP32-TEST"
    payload = {"device_id": device_id, "device_name": "Controlled software test (no hardware)",
               "mac_address": "02:00:00:00:00:01", "ip_address": "192.0.2.10"}
    response = client.post("/api/devices/register", json=payload, auth=auth)
    if response.status_code != 409:
        checked(response)
    print("SOFTWARE-ONLY TEST: no physical ESP32 or MAC spoofing is being verified.")
else:
    device_id = args.device_id
    payload = checked(client.get(f"/api/devices/{device_id}"))
    if payload["authorization"] != "TRUSTED":
        raise SystemExit("Register your actual ESP32 identity first, or explicitly use --software-only on an isolated test database.")

base = {key: payload[key] for key in ("device_id", "mac_address", "ip_address")}


def send(identity, mode="NORMAL"):
    event = checked(client.post("/api/device/heartbeat", json=identity | {
        "timestamp": datetime.now(timezone.utc).isoformat(), "communication_mode": mode, "source": "CONTROLLED_TEST"}))
    print(json.dumps({key: event[key] for key in ("event_id", "classification", "message_count", "incident_id", "new_alert")}))
    return event


scenarios = ["normal", "unknown", "mismatch", "burst"] if args.scenario == "all" else [args.scenario]
incident_ids = set()
for scenario in scenarios:
    print("\nControlled scenario:", scenario)
    if scenario == "normal":
        event = send(base)
        assert event["classification"] == "AUTHORIZED", event
    elif scenario == "unknown":
        event = send(base | {"device_id": "UNKNOWN-DEVICE-04", "mac_address": "02:00:00:00:00:04"})
        assert event["classification"] == "UNAUTHORIZED", event
    elif scenario == "mismatch":
        alternate = "02:00:00:00:00:FE" if base["mac_address"] != "02:00:00:00:00:FE" else "02:00:00:00:00:FD"
        event = send(base | {"mac_address": alternate})
        assert event["classification"] == "SUSPICIOUS", event
    else:
        threshold = checked(client.get("/api/dashboard/stats"))["rate_message_threshold"]
        for _ in range(threshold + 3):
            event = send(base, "BURST")
            if event["incident_id"]:
                incident_ids.add(event["incident_id"])
            time.sleep(0.2)
        assert event["classification"] == "ABNORMAL", event
    if event["incident_id"]:
        incident_ids.add(event["incident_id"])

for incident_id in sorted(incident_ids):
    analysis = checked(client.post(f"/api/incidents/{incident_id}/analyze", auth=auth))
    print(f"Incident {incident_id}: {analysis['provenance']} analysis, {len(analysis['recommendations'])} recommendations saved.")
print("\nVerified requested software scenarios. These results are controlled test traffic.")
client.close()

