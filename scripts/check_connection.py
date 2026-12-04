"""Read-only diagnosis of the standard local servers; never displays passwords."""
import asyncio
import json
from pathlib import Path
import httpx
from dotenv import dotenv_values
from websockets.asyncio.client import connect

ROOT = Path(__file__).resolve().parents[1]


async def main():
    config = dotenv_values(ROOT / "backend" / ".env")
    credentials = (config.get("ADMIN_USERNAME", "admin"), config.get("ADMIN_PASSWORD", ""))
    report = {"username": credentials[0], "password_configured": bool(credentials[1])}
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        for name, url, auth in (
            ("backend_health", "http://127.0.0.1:8000/api/health", None),
            ("backend_sign_in", "http://127.0.0.1:8000/api/auth/me", credentials),
            ("frontend_sign_in", "http://127.0.0.1:5173/api/auth/me", credentials),
        ):
            try:
                report[name] = (await client.get(url, auth=auth)).status_code
            except httpx.HTTPError as exc:
                report[name] = type(exc).__name__
        try:
            module = await client.get("http://127.0.0.1:5173/src/services/websocket.js")
            # Vite injects custom define values in /@vite/env during development;
            # the served module can intentionally retain the global identifier.
            globals_response = await client.get("http://127.0.0.1:5173/@vite/env")
            report["frontend_direct_socket_configured"] = (
                module.status_code == 200 and globals_response.status_code == 200 and
                '__SENTINEL_DEV_WS_URL__' in globals_response.text and
                'ws://127.0.0.1:8000/ws/alerts' in globals_response.text)
        except httpx.HTTPError:
            report["frontend_direct_socket_configured"] = False
    try:
        async with connect("ws://127.0.0.1:8000/ws/alerts", origin="http://127.0.0.1:5173", open_timeout=5) as ws:
            initial = json.loads(await asyncio.wait_for(ws.recv(), 5))
            report["websocket_connected"] = initial.get("type") == "connected"
            await ws.send("ping")
            while True:
                event = json.loads(await asyncio.wait_for(ws.recv(), 5))
                if event.get("type") == "pong":
                    report["websocket_ping_pong"] = True
                    break
    except Exception as exc:
        report["websocket_error"] = type(exc).__name__
    print(json.dumps(report, indent=2))
    if report.get("backend_sign_in") == report.get("frontend_sign_in") == 200:
        print("The credentials in backend/.env work. Copy only the ADMIN_PASSWORD value into the login form.")
    else:
        print("Check the running servers. Restart the backend after editing backend/.env.")
    passed = all(report.get(name) == 200 for name in ("backend_health", "backend_sign_in", "frontend_sign_in"))
    return 0 if passed and report.get("websocket_ping_pong") else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
