# Multi-device operation and dashboard control

Implemented 14 November 2026. This extends the existing application; the original heartbeat route, detection rules, six pages, and stored history remain in place. The sidebar now has eight main pages. Setup and the browser heartbeat client are auxiliary routes.

## Verification boundary

| Capability | Evidence |
|---|---|
| Original physical ESP32 communication | User reports successful real HTTP 200 heartbeats, MAC `1C:C3:AB:3C:9B:D4`, IP `192.168.29.50` |
| Updated firmware | Compiled for DOIT ESP32 DEVKIT V1, ESP32 Arduino core 3.3.12; not uploaded during this implementation |
| Dashboard → command → poll → acknowledgement → confirmed mode | Automated API tests and isolated browser test with a software protocol emulator; **not physically verified** |
| Simulated classifications and start/stop | Automated tests plus actual HTTP requests from the lab, browser client, and laptop CLI on an isolated QA database |
| Mobile layout | Browser checks at 320, 768, and 1440 CSS pixels; an actual Android phone has not been tested |
| Regression | 48 backend tests, 11 frontend tests, and production build pass, including the registration correction follow-up |

The operational database was not populated with demonstration traffic. A consistent pre-change backup is local at `artifacts/expansion-before.db`. The existing 43 heartbeat records were preserved; controlled software QA traffic lives in `artifacts/expansion-qa.db` instead.

## Architecture

```mermaid
sequenceDiagram
    participant UI as React Devices page
    participant API as FastAPI
    participant DB as SQLite
    participant ESP as Physical ESP32
    UI->>API: Admin POST command
    API->>DB: Store PENDING command, expiry
    ESP->>API: Poll with board credential, ID and actual MAC
    API-->>ESP: Pending command ID and expiry
    API->>DB: DELIVERED
    ESP->>ESP: Execute NORMAL / BURST / STATUS
    ESP->>API: Acknowledge ID and actual current mode
    API->>DB: ACKNOWLEDGED + confirmed runtime
    API-->>UI: Existing WebSocket invalidation
    UI->>API: Fetch confirmed status
```

Normal heartbeats remain `POST /api/device/heartbeat`. Polling is a separate exchange, not an assumption that an ordinary heartbeat response pushes a command. The board polls every two seconds in a FreeRTOS worker with separate HTTP clients and bounded timeouts. A queue passes commands to the existing main loop. Heartbeats, Serial commands, actual station MAC/IP, NTP UTC time, and the original heartbeat JSON remain intact.

Dashboard simulation generators issue HTTPX requests through the **actual FastAPI heartbeat route** using its ASGI transport, validation, ingest authorization, detection engine, transactions, and live updates. They never insert events or alerts directly. Browser and laptop clients send HTTP requests over the network to that same route. All simulated requests carry `source: CONTROLLED_TEST`.

## Start the upgraded application

From the project root, stop your old backend with Ctrl+C and start one worker:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

In another terminal:

```powershell
cd frontend
npm run dev -- --host 0.0.0.0
```

Open [the dashboard](http://192.168.29.38:5173). For local-only frontend use, ordinary `npm run dev` still works. The board and phone need to reach the computer, not `localhost` on themselves. Check `ipconfig` if the PC address changes; update firmware `BACKEND_URL`, backend `SENTINEL_LAN_HOST`, and the exact LAN frontend origin in `CORS_ORIGINS`. Restart affected processes. The current local configuration includes `http://192.168.29.38:5173` for phone WebSocket access.

Allow TCP 8000 and 5173 on the Windows private network if necessary. No firewall rules were changed automatically. Guest Wi-Fi client isolation can block communication. Use a trusted local network; the prototype uses HTTP and must not be exposed through public port forwarding.

## One-time firmware update

The running old firmware cannot poll until this version has been uploaded once. Later NORMAL/BURST changes require no upload.

1. Keep the working `esp32_firmware/secureiot_sentinel/config.h`. Its Wi-Fi SSID/password and heartbeat destination were preserved.
2. The command credential has already been generated locally and synchronized between `backend/.env` and that ignored header. To prepare a fresh checkout, copy `config.example.h` to `config.h`, configure Wi-Fi, then run:

   ```powershell
   .\.venv\Scripts\python.exe scripts/configure_device_control.py
   ```

   This helper preserves Wi-Fi settings, never prints the secret, and refuses conflicting existing command credentials. `DEVICE_COMMAND_TOKEN` is separate from the optional heartbeat `DEVICE_API_TOKEN` and from administrator credentials. Restart the backend after configuration changes.
3. Open `esp32_firmware/secureiot_sentinel/secureiot_sentinel.ino` in Arduino IDE. Select **DOIT ESP32 DEVKIT V1**, the actual USB port, and Verify, then Upload. All libraries, including WiFi, HTTPClient, FreeRTOS, and cJSON, are supplied by the ESP32 core. No ArduinoJson installation is required.
4. Open Serial Monitor at **115200 baud**, Newline enabled. Verify Wi-Fi, actual MAC/IP, NTP synchronization, and successful heartbeats. `NORMAL`, `BURST`, and `STATUS` Serial commands remain available.
5. Sign into Devices with your administrator credentials from local `backend/.env`. Use **Register as trusted** on the detected physical identity, or Register device with:

   | Field | Value |
   |---|---|
   | ID | `CCTV-ESP32-01` |
   | Name | Your chosen CCTV name |
   | MAC | `1C:C3:AB:3C:9B:D4` — recheck actual `STATUS` output |
   | IP | `192.168.29.50` — use current DHCP IP if changed |

   The implementation did not automatically whitelist the physical board. An unregistered board's heartbeats still return HTTP 200 with `UNAUTHORIZED`; polling requires the correct trusted identity.

Use the **exact firmware ID**, not a display-name abbreviation such as `cctv-01`. The configured physical ID/MAC pair is now validated during registration. A previously misregistered alias was explicitly corrected after diagnosis; see the [registration repair record](REGISTRATION_REPAIR.md). The live board then returned AUTHORIZED heartbeats and ONLINE status. No firmware change was required for that correction.

## Dashboard mode control

Open the physical device details from Devices or Network Topology. The panel shows the device-reported mode, confirmation time/source, last physical heartbeat, last command/time, and delivery state.

| State | Meaning |
|---|---|
| `PENDING` | Saved; device has not polled it |
| `DELIVERED` | Returned by poll; acknowledgement still awaited |
| `ACKNOWLEDGED` | Device reported successful execution and actual mode |
| `FAILED` | Execution/mode mismatch or whitelist revoked |
| `TIMED_OUT` | No valid acknowledgement before expiry, default 60 seconds |

Click **BURST** and observe that the previously confirmed mode stays visible while the requested command is pending. After the device executes and acknowledges it, the mode becomes BURST. Click **NORMAL** to restore 5000 ms heartbeats. BURST targets 200 ms. **STATUS** requests fresh device status without changing the interval; the small refresh button only reloads stored backend state.

Only one command can be outstanding. Delivered commands are retried until acknowledged or expired. Duplicate acknowledgements are idempotent. Expired acknowledgements cannot change runtime state. Commands survive backend restarts; their expiry still applies. Revoking trust fails outstanding commands. Mode evidence may also arrive in a matching physical heartbeat, but that does **not** acknowledge a command. Confirmation is client-reported evidence, not cryptographic attestation. Check its age if the device is offline.

Polling/acknowledgement use a dedicated board credential and configured physical ID/MAC. The administrator password never goes to the ESP32. No LLM key belongs in firmware. See the [firmware guide](../esp32_firmware/README.md) for serial, upload, Wi-Fi, and HTTP troubleshooting.

## Multi-Device Simulation Lab

Open **Simulation Lab** (`/simulation-lab`) and sign in for controls. Create the three suggested identities:

- `MOBILE-ANDROID-01`
- `LAPTOP-IOT-01`
- `UNKNOWN-DEVICE-04`

Creating a profile creates no heartbeat or incident and does not trust it. MACs are synthetic locally administered identities; IPs use documentation-only `192.0.2.x` context. The physical ID is reserved and cannot be created as a simulation. Device IDs are unique across inventory and profiles.

For each simulated identity you can register/revoke trust, send one NORMAL heartbeat, start NORMAL or BURST, stop generation, or submit a controlled mismatched MAC. The table shows actual persisted heartbeat totals, running state, latest detection, and activity status. Selecting an identity shows actual recent events and reasons. Mismatch sends a different MAC **field** while preserving the registered ID; it does not modify a network adapter or establish physical spoofing.

Generators do not automatically resume after backend restart. Stop completes the current request and prevents further requests. A stopped identity's existing events and incidents remain, and its recent activity becomes OFFLINE after the configured timeout. A profile with no heartbeat is NEVER_SEEN.

## Android browser client

1. Keep backend and LAN frontend running as above. Connect the phone to the same reachable network.
2. Open [http://192.168.29.38:5173/browser-client](http://192.168.29.38:5173/browser-client).
3. Enter a name and create the browser identity. Its generated ID has a unique `MOBILE-ANDROID-01-...` suffix to prevent collisions between browser sessions. This is separate from the lab's preset mobile identity.
4. Choose NORMAL or BURST and Start heartbeats. The page shows actual backend classifications and confirmed response counts. Stop ends transmission. No app installation or phone MAC permission is required.
5. On the administrator's dashboard, find the new browser identity in Simulation Lab and register it if you want matching trusted traffic. It starts untrusted.

The server returns a random credential scoped to this simulated ID/MAC/IP and `CONTROLLED_TEST` traffic. Only its SHA-256 hash is stored server-side; the browser keeps the credential in sessionStorage. It expires after two hours; create a new identity if expired. Reload preserves the current identity but never automatically starts transmission. Closing the tab stops the browser generator. Keep the phone awake and the tab foregrounded: mobile background timer throttling can prevent BURST or cause OFFLINE status.

The phone's real MAC and LAN IP are **not** retrieved. The synthetic IP is identity context, not a measured network address. Do not share session credentials. Public browser creation is limited by `MAX_SIMULATED_DEVICES` (default 32); it never grants administrator access or trusts a device. The prototype has no simulation-profile deletion UI; use an isolated database for repeated disposable demonstrations.

## Laptop simulator

Run from the project root. It uses the installed backend dependencies and reads local administrator/ingest settings without printing them:

```powershell
# Create/reuse the laptop profile and send one initially untrusted heartbeat
.\.venv\Scripts\python.exe scripts/laptop_simulator.py --count 1

# Explicitly trust the profile, then run NORMAL until Ctrl+C
.\.venv\Scripts\python.exe scripts/laptop_simulator.py --register --mode NORMAL

# Stop the previous process, then demonstrate rate detection
.\.venv\Scripts\python.exe scripts/laptop_simulator.py --mode BURST --count 25

# Controlled identity-field mismatch on the registered profile
.\.venv\Scripts\python.exe scripts/laptop_simulator.py --mismatch --count 1
```

`--url http://192.168.29.38:8000` selects the LAN backend; the local default is `http://127.0.0.1:8000`. Other options: `--device-id`, `--name`, and `--config PATH`. Stop this identity's dashboard generator first; the CLI refuses a running dashboard producer to avoid duplicate sources for one demonstration identity. Multiple independent CLI/browser producers are not globally locked; use one producer per identity. This client does not read or spoof a laptop MAC.

## Detection scenarios

| Action | Actual backend result |
|---|---|
| Trust profile; send matching NORMAL heartbeat | `AUTHORIZED` (trusted/normal) |
| Send from unregistered identity | `UNAUTHORIZED`, HIGH |
| Trust profile; submit different reported MAC | `SUSPICIOUS`, CRITICAL |
| Matching trusted identity sends message 21 within 10 seconds | `ABNORMAL`, HIGH |
| Stop previously active identity; wait over 20 seconds by default | Activity becomes `OFFLINE` |

The existing priority remains unknown ID → MAC mismatch → rate → authorized. Register the burst identity first; an unknown identity stays UNAUTHORIZED even at a high rate. After BURST, restore NORMAL and wait at least the 10-second rate window before expecting AUTHORIZED. Requested intervals are targets; sequential requests and network latency determine the actual receipt rate. Offline is an activity status, not an inserted heartbeat classification or invented alert. Existing incidents require administrator resolution.

## Network Topology

Open `/topology`. The graph includes only identities actually registered, created as simulations, or observed by the application. Separate nodes explain FastAPI, deterministic detection, SQLite, and React. Click a device node to inspect real identity, counts, recent events, and physical mode controls where applicable. Use zoom, scroll to pan, or Device list on a small screen.

Green means trusted normal activity, red unauthorized, orange suspicious/abnormal, and grey offline. Offline nodes retain their last recorded classification as evidence. Traffic links exist only after recorded heartbeat activity; an offline link is historical, not a claim of an active connection. The router/LAN node is explicitly architectural context; dashed physical-device context is not discovered connectivity. Simulated IP contexts do not assert phone/laptop network addresses. This is **logical application topology**, not a Wi-Fi scan, network inventory, packet capture, or automatic discovery.

## New and extended APIs

Existing registration, heartbeat, monitoring, alert, incident, and analytics endpoints remain available. Admin means the existing HTTP Basic sign-in.

| Method and endpoint | Access / payload |
|---|---|
| GET `/api/devices/{device_id}/commands` | Read; confirmed runtime and recent command history |
| POST `/api/devices/{device_id}/commands` | Admin; `{"command":"NORMAL"}` (`BURST` or `STATUS` also accepted), 202 |
| GET `/api/device/commands/pending?device_id=CCTV-ESP32-01&mac_address=1C:C3:AB:3C:9B:D4` | `X-Device-Command-Token`; configured trusted board |
| POST `/api/device/commands/ack` | Same board credential; payload below |
| GET `/api/simulations` | Read; profiles, actual counts, running states; no credentials |
| POST `/api/simulations/devices` | Admin; `{"device_id":"LAPTOP-IOT-01","device_name":"Laptop","simulator_type":"LAPTOP"}`; type MOBILE/LAPTOP/UNKNOWN |
| POST `/api/simulations/browser-clients` | Public local lab; `{"device_name":"My Android browser"}`; returns scoped session once |
| POST `/api/simulations/{device_id}/start` | Admin; `{"mode":"NORMAL"}` or BURST |
| POST `/api/simulations/{device_id}/stop` | Admin; no JSON required |
| POST `/api/simulations/{device_id}/heartbeat` | Admin; one heartbeat, `{"mode":"NORMAL"}` |
| POST `/api/simulations/{device_id}/mismatch` | Admin; controlled mismatched identity heartbeat |
| GET `/api/topology` | Read; actual devices, recorded traffic edges, infrastructure |
| GET `/api/monitoring/events?device_id=LAPTOP-IOT-01` | Existing monitoring route adds exact ID filtering |
| GET `/api/dashboard/stats` | Adds physical/simulated/unknown participant counts, environment label, browser client URL |

The existing admin `POST /api/devices/register` additionally accepts optional `replaces_device_id` for an explicit transactional correction of the configured physical registration. The previous registration must own that exact MAC, and the new identity must match the configured board. Existing payloads are unchanged; this field does not belong in heartbeats. See the [correction example](REGISTRATION_REPAIR.md#implemented-correction).

Pending poll response is `{"command":null}` when no work exists, otherwise:

```json
{"command":{"id":1,"command":"BURST","expires_at":"2026-11-14T10:01:00+00:00","expires_at_unix":1794650460}}
```

Acknowledgement example (actual IP, mode, command ID, and UTC timestamp are generated at runtime):

```json
{
  "device_id": "CCTV-ESP32-01",
  "mac_address": "1C:C3:AB:3C:9B:D4",
  "ip_address": "192.168.29.50",
  "timestamp": "2026-11-14T10:00:05Z",
  "communication_mode": "BURST",
  "source": "DEVICE",
  "command_id": 1,
  "status": "EXECUTED"
}
```

`status: FAILED` with optional `error` is also accepted. These command-only fields must **not** be added to the unchanged heartbeat payload. Browser heartbeats use `X-Simulation-Token`; physical/laptop heartbeats retain optional `X-Device-Token`. New WebSocket invalidations reuse the existing connection, including `command_changed`, `devices_changed`, and simulation state updates; no second live transport was added.

## Database and configuration changes

Four additive `CREATE TABLE IF NOT EXISTS` tables are created on backend startup (11 tables total). No old table is dropped or rewritten:

| Table | Purpose |
|---|---|
| `device_metadata` | Unique device origin/type |
| `device_runtime` | Last device-evidenced physical operating mode |
| `device_commands` | Persistent commands, expiry, delivery attempts, acknowledgement, errors, requesting admin |
| `simulation_devices` | Simulator profiles, hashed browser credential/expiry, latest delivery error |

The existing `devices.device_id` remains the shared identity key; foreign keys prevent duplicate profile/device records. Whitelist revocation preserves history. The migration is idempotent and tested against an existing trusted identity. Back up the database before deploying changes; retain one backend worker because active simulation tasks and WebSocket subscribers are in memory.

New `backend/.env` settings:

```dotenv
DEVICE_COMMAND_TOKEN=generated_private_value
PHYSICAL_DEVICE_ID=CCTV-ESP32-01
PHYSICAL_DEVICE_MAC=1C:C3:AB:3C:9B:D4
COMMAND_TIMEOUT_SECONDS=60
MAX_SIMULATED_DEVICES=32
SENTINEL_LAN_HOST=192.168.29.38
ENVIRONMENT_LABEL=Local environment
```

`config.h`, `.env`, configured firmware build directories, and artifacts are ignored. Never commit passwords, board credentials, or configured binaries. Existing backend-only incident analysis is unchanged; no new LLM integration or live provider verification was performed.

## Complete demonstration sequence

1. Restart the upgraded servers, upload the new firmware once, and verify Serial NORMAL heartbeats.
2. Register the actual board. Inspect its real heartbeat events and current mode.
3. Request BURST on Devices; verify PENDING/DELIVERED first, then ACKNOWLEDGED and BURST only after board evidence. Observe rate detection. Return to NORMAL; run STATUS and retain Serial backward compatibility.
4. Create the three lab profiles. Send an unregistered UNKNOWN heartbeat to show UNAUTHORIZED.
5. Register MOBILE-ANDROID-01; send matching NORMAL, then controlled mismatch to show AUTHORIZED and SUSPICIOUS.
6. Register LAPTOP-IOT-01 and run BURST; inspect the actual >20/10s count, alert, and incident. Stop and wait for OFFLINE.
7. Open the browser client on the phone, create a unique identity, start NORMAL, optionally trust it from the administrator dashboard, then stop.
8. Run the laptop CLI while its dashboard generator is stopped. Inspect returned backend classifications.
9. Open Network Topology, inspect each actual participant, use the legend and details, and observe offline/history distinctions. Check overview totals and original Monitoring/Alerts/Analytics pages.
10. Stop all generators and return the board to NORMAL. Resolve demonstration incidents if desired; this does not erase event history.

## Remaining physical acceptance checks

Upload and test on the **one actual ESP32**: real dashboard BURST acknowledgement and interval, NORMAL acknowledgement and interval, STATUS, Serial commands, NTP after reboot, Wi-Fi disconnect/reconnect, backend outage recovery, late-command expiry, and heartbeat continuity during polling. Test the browser client on the actual Android phone over the LAN. Software protocol emulation and compiler success do not establish those results.

If commands time out, confirm that the updated sketch was uploaded, the backend was restarted after credential configuration, the ID/MAC are whitelisted, and both ignored files have matching command credentials. HTTP 401 means credential mismatch; 409 can mean unregistered physical identity or an outstanding command; 410 means expiry. A 404 on new APIs usually means an old backend process. If phone live updates disconnect, check the exact LAN `CORS_ORIGINS` value and port 8000 reachability. For HTTP 422 inspect the actual validation body and use the documented singular heartbeat path and UTC timestamp.
