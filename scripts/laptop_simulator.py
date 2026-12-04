"""Laptop heartbeat client. Sends only CONTROLLED_TEST JSON to Sentinel's real API."""
import argparse
import time
from datetime import datetime, timezone
from pathlib import Path
import httpx
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--device-id", default="LAPTOP-IOT-01")
    parser.add_argument("--name", default="Laptop IoT software client")
    parser.add_argument("--mode", choices=["NORMAL","BURST"], default="NORMAL")
    parser.add_argument("--register", action="store_true", help="Explicitly register this simulated identity as trusted")
    parser.add_argument("--mismatch", action="store_true", help="Change the reported MAC field, not a network interface")
    parser.add_argument("--count", type=int, help="Stop after this many request attempts; otherwise use Ctrl+C")
    parser.add_argument("--config", type=Path, default=ROOT/"backend"/".env", help="Local admin/ingest configuration, never printed")
    args = parser.parse_args()
    if args.count is not None and args.count < 1:
        parser.error("--count must be positive")
    config = dotenv_values(args.config)
    auth = (config.get("ADMIN_USERNAME","admin"),config.get("ADMIN_PASSWORD","") or "")
    headers = {"X-Device-Token":config.get("DEVICE_API_TOKEN","") or ""}
    print("CONTROLLED SOFTWARE CLIENT - no real laptop MAC is retrieved or spoofed.")
    successful, attempts = 0, 0
    with httpx.Client(base_url=args.url.rstrip("/"), headers=headers, timeout=15, trust_env=False) as client:
        inventory = client.get("/api/simulations")
        inventory.raise_for_status()
        profile = next((p for p in inventory.json() if p["device_id"] == args.device_id), None)
        if profile and profile["running"]:
            raise SystemExit("Stop this identity's dashboard generator before running its laptop client.")
        if not profile:
            result = client.post("/api/simulations/devices", auth=auth, json={"device_id":args.device_id,"device_name":args.name,"simulator_type":"LAPTOP"})
            result.raise_for_status()
            profile = result.json()
        if args.register and profile.get("authorization") != "TRUSTED":
            result = client.post("/api/devices/register", auth=auth, json={key:profile[key] for key in ("device_id","device_name","mac_address","ip_address")})
            result.raise_for_status()
        mac = profile["mac_address"]
        if args.mismatch:
            parts = mac.split(":"); parts[-1] = f"{int(parts[-1],16)^0x80:02X}"; mac = ":".join(parts)
        print(f"Identity: {args.device_id} | Mode: {args.mode} | Endpoint: {args.url.rstrip('/')}/api/device/heartbeat")
        try:
            while args.count is None or attempts < args.count:
                began = time.monotonic()
                attempts += 1
                payload = {"device_id":args.device_id,"mac_address":mac,"ip_address":profile["ip_address"],
                           "timestamp":datetime.now(timezone.utc).isoformat(),"communication_mode":args.mode,"source":"CONTROLLED_TEST"}
                try:
                    response = client.post("/api/device/heartbeat", json=payload)
                    response.raise_for_status()
                    event = response.json(); successful += 1
                    print(f"#{event['event_id']} {event['classification']} | window count {event['message_count']} | {event['reason']}")
                except httpx.HTTPError as exc:
                    print(f"Delivery failed ({type(exc).__name__}); check the server and local ingest configuration.")
                if args.count is not None and attempts >= args.count:
                    break
                time.sleep(max(0, (0.2 if args.mode == "BURST" else 5.0) - (time.monotonic()-began)))
        except KeyboardInterrupt:
            print("\nGenerator stopped by user.")
    print(f"Completed {attempts} request attempts; {successful} backend responses confirmed.")


if __name__ == "__main__":
    try:
        main()
    except httpx.HTTPError as exc:
        raise SystemExit(f"Server request failed ({type(exc).__name__}). Check the URL, running backend, and local administrator/ingest configuration.") from None
