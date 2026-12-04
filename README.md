# SecureIoT Sentinel

A local IoT security monitoring application with a FastAPI detection service, persistent SQLite records, live React console, one physical ESP32, controlled multi-device simulators, and advisory incident intelligence.

**Fresh installations start empty.** Existing installations retain their records; no devices, heartbeats, incidents, or charts are seeded. Controlled software requests are labeled `CONTROLLED_TEST` in the event log, incident evidence, and analysis. They do not prove physical ESP32 communication or physical MAC spoofing.

The eight main pages are Dashboard, Devices, Monitoring, Alerts, AI Intelligence, Analytics, **Multi-Device Simulation Lab**, and **Network Topology**. The [multi-device guide](docs/MULTI_DEVICE_GUIDE.md) covers dashboard command polling, firmware upload, mobile browser and laptop clients, new APIs, database changes, demonstration steps, and verification boundaries. Existing incident intelligence is unchanged; this expansion does not add LLM integration.

## Quick start on Windows

Prerequisites: Python 3.11+ (verified with 3.13), Node.js 22.12+ (verified with 24), and npm. Run these commands in PowerShell from the project folder:

```powershell
cd C:\Users\Sahasra\OneDrive\Desktop\sentinel\SecureIoT-Sentinel
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe scripts/setup.py
cd frontend
npm install
```

`setup.py` creates `backend/.env` once with a randomly generated administrator password. It preserves existing configuration. During this build, configuration has already been created; open **your local** `backend/.env` to retrieve the password. Username is `admin`. Do not share or commit that file. The development environment created here inherits installed system packages; a fresh `python -m venv .venv` and requirements installation also works.

Start the backend in terminal 1, from the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Start the frontend in terminal 2:

```powershell
cd C:\Users\Sahasra\OneDrive\Desktop\sentinel\SecureIoT-Sentinel\frontend
npm run dev -- --host 0.0.0.0
```

Open [the console](http://127.0.0.1:5173). API documentation is at [FastAPI docs](http://127.0.0.1:8000/docs), and health is at [the health endpoint](http://127.0.0.1:8000/api/health). Both processes remain separate. Stop them with Ctrl+C. Convenience scripts are `scripts/run_backend.ps1` and `scripts/run_frontend.ps1`.

These commands enable the requested trusted LAN prototype. From Android, open [the browser heartbeat client](http://192.168.29.38:5173/browser-client). Check private-network firewall access for TCP 8000/5173 and the exact frontend origin in backend `CORS_ORIGINS`. For local-only use, bind the backend to `127.0.0.1` and omit the frontend host flag. The backend convenience script defaults to loopback; pass `-BindAddress 0.0.0.0` for hardware access.

Linux/macOS equivalents: use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows Python executable. Run all backend commands from this project root.

## Hardware setup: one ESP32 DevKit V1

The dedicated [firmware guide](esp32_firmware/README.md) includes the exact API contract, your configured computer address **192.168.29.38**, upload steps, mode tests, and troubleshooting. [Compile results](esp32_firmware/BUILD_VALIDATION.md) are recorded separately from physical verification.

1. Install Arduino IDE and the official **esp32 by Espressif Systems** board package. Select **DOIT ESP32 DEVKIT V1** (the compiled target) and the board’s USB port. **ESP32 Dev Module** is the generic classic-ESP32 alternative. Some boards require a CP210x/CH340 USB driver or holding BOOT during upload.
2. Open `esp32_firmware/secureiot_sentinel/secureiot_sentinel.ino`. The sketch is in a same-name folder as Arduino requires; `config.h` is beside it. It uses bundled WiFi, HTTPClient, time, FreeRTOS, and cJSON support, with no external Arduino library dependency.
3. Set `WIFI_SSID`, `WIFI_PASSWORD`, and `BACKEND_URL` in `config.h`. A placeholder copy is included locally and ignored by Git; after cloning, copy `config.example.h` to `config.h` first. Use a **2.4 GHz** access point. The configured URL is `http://192.168.29.38:8000/api/device/heartbeat`; update it if your PC’s LAN IPv4 changes. `127.0.0.1` on the board refers to the board itself.
4. Start the backend so the board can reach it:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```

   Allow Python TCP 8000 on the Windows **private network** firewall if prompted. Use a trusted local lab network. The frontend can remain on loopback. The PC and ESP32 must be on the same reachable network; guest Wi-Fi client isolation can prevent communication.
5. Before uploading the updated sketch, run `.\.venv\Scripts\python.exe scripts/configure_device_control.py` to synchronize the separate command credential in the two ignored local configuration files. This has already been done in this workspace, preserving Wi-Fi settings. Restart the backend, then upload once. Open Serial Monitor at **115200 baud**, with newline enabled. Enter `STATUS` to see the actual station MAC and local IP. The device ID is `CCTV-ESP32-01`.
6. Sign into the console using the administrator button. Register the actual device ID, MAC, name, and current IP on **Devices**.
7. Send `NORMAL`. A heartbeat is sent every 5 seconds. Serial Monitor prints HTTP status and the backend’s response. A matching identity becomes `AUTHORIZED` and `ONLINE`. Once the updated firmware is uploaded, Devices → physical device details also provides NORMAL, BURST, and STATUS controls with pending/delivered/acknowledged/failed/timed-out states. The confirmed mode changes only on device evidence, never optimistically on a click.
8. Send `BURST`. The target send interval becomes 200 ms. More than 20 messages received within 10 seconds creates `ABNORMAL`, severity `HIGH`. Send `NORMAL` to end the burst. Slow HTTP responses reduce the achievable rate because this single-board firmware sends sequentially; use the software test client if the network is too slow to demonstrate the threshold.
9. Disconnect the board. After the configured 20-second heartbeat timeout, the device becomes `OFFLINE`. The dashboard refreshes status within another 5 seconds.

The firmware waits for NTP synchronization before sending UTC timestamps; ensure DNS/NTP access, or configure an accessible NTP server in `config.h`. Wi-Fi retry uses no blocking wait loop; a current heartbeat request can delay main-loop command execution until its bounded timeout. Command polling uses a separate FreeRTOS worker and retryable acknowledgements. On HTTP failure the board logs useful errors and continues. The updated sketch compiled successfully with ESP32 core 3.3.12 for DOIT ESP32 DEVKIT V1. The user reports the original firmware's physical HTTP 200 heartbeats with MAC `1C:C3:AB:3C:9B:D4` and IP `192.168.29.50`. **The new sketch was not uploaded here; physical dashboard-to-ESP32 switching remains unverified.**

## Detection and persistence

```mermaid
flowchart LR
    E[ESP32: Wi-Fi HTTP JSON] --> API[FastAPI heartbeat]
    API --> W[Whitelist identity check]
    W --> D[Deterministic detection]
    D --> DB[(SQLite events and incidents)]
    DB --> A[Advisory AI or fallback]
    A --> DB
    DB --> WS[WebSocket invalidation]
    WS --> UI[React console]
    UI -->|Axios REST queries| API
```

Exactly one classification is assigned in this order:

| Priority | Condition | Classification | Severity |
|---|---|---|---|
| 1 | Device ID absent from whitelist | `UNAUTHORIZED` | `HIGH` |
| 2 | Registered ID with a different reported MAC | `SUSPICIOUS` | `CRITICAL` |
| 3 | Matching identity exceeds server-side rate threshold | `ABNORMAL` | `HIGH` |
| 4 | Matching identity and normal rate | `AUTHORIZED` | No alert |

MAC addresses are normalized. IPs are validated but DHCP changes do not trigger an incident. Unknown IDs claiming a known MAC remain unauthorized. An identity mismatch cannot update the registered identity or make the trusted device online. “Online” means a recent heartbeat matched the registered fields; it is still not cryptographic authentication.

Rate counts use **server receipt time**, including the current message, against persisted communication events. Manipulating the client timestamp or restarting the backend does not erase the window. A SQLite `BEGIN IMMEDIATE` transaction serializes detection, event recording, and incident grouping. Use **one Uvicorn worker**: SQLite is the persistent source of truth, while WebSocket clients are local to the worker.

Every heartbeat is retained. Repeated detections with the same device, category, reported MAC, and source are grouped while the incident is unresolved and the previous occurrence was within `ALERT_COOLDOWN_SECONDS`. Grouped incidents retain occurrence counts and last detection time. A resolved incident or a gap beyond that cooldown produces a new incident. Initial analysis is an evidence snapshot; regenerate it to include updated counts.

Database location defaults to `backend/data/sentinel.db`. The original seven tables cover devices, whitelist records, communication events, alerts, incidents, summaries, and recommendations. Four additive tables hold metadata, confirmed runtime, persistent commands, and simulation profiles; existing records are preserved. Foreign keys, indexes, write transactions, WAL mode, and parameterized statements are enabled. Removing a device revokes its whitelist record and retains its history. Persistent, rotating application logs are in `backend/data/sentinel.log`; they do not record API keys or heartbeat bodies.

## Incident intelligence

All new incidents immediately receive deterministic, evidence-specific summaries and recommended human actions. **AI intelligence** shows provenance (`Deterministic fallback` or `LLM-generated`), timestamps, evidence, severity, status, and the actions. Administrators can regenerate analysis and update incident status. Each analysis revision is stored.

To enable the optional LLM, edit **only** `backend/.env` and restart the backend:

```dotenv
OPENAI_API_KEY=your_private_key
OPENAI_MODEL=gpt-4.1-mini
```

The service uses the backend-only [OpenAI Responses API with Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses). Requests use a strict JSON schema, a 15-second timeout, and `store: false`. An explicit analysis request sends structured incident identity, reported MAC/IP, category, reason, timestamps, counts, and recent communication context to that provider. With a configured key, new incidents also receive asynchronous LLM analysis. Leave the key blank to keep all analysis local. Provider access and billing are the account owner’s responsibility.

Missing credentials, network errors, refusal, malformed output, and validation failures produce a clearly labeled deterministic fallback. The live provider path was not called during verification: it was tested with controlled valid, invalid, and failing HTTP responses. Detection does not depend on LLM success. The analysis service has no authorization or network-control code path and never changes classification.

## Configuration

Set backend options in `backend/.env`. Relative database paths resolve from the backend folder.

| Variable | Default | Meaning |
|---|---|---|
| `ADMIN_USERNAME` | `admin` | Basic authentication username |
| `ADMIN_PASSWORD` | Empty until setup | Empty disables administrative mutations with 503 |
| `DATABASE_PATH` | `data/sentinel.db` | Persistent database location |
| `CORS_ORIGINS` | localhost and 127.0.0.1 on port 5173 | Exact allowed browser origins |
| `RATE_WINDOW_SECONDS` | `10` | Sliding receipt-time window |
| `RATE_MESSAGE_THRESHOLD` | `20` | Classification changes on message 21 |
| `HEARTBEAT_TIMEOUT_SECONDS` | `20` | Matching-heartbeat timeout |
| `ALERT_COOLDOWN_SECONDS` | `60` | Maximum gap for grouping unresolved repeated activity |
| `DEVICE_API_TOKEN` | Empty | Optional shared heartbeat token, sent as `X-Device-Token` |
| `DEVICE_COMMAND_TOKEN` | Empty until configured | Dedicated physical poll/ack credential; never sent to frontend |
| `PHYSICAL_DEVICE_ID` / `PHYSICAL_DEVICE_MAC` | `CCTV-ESP32-01` / `1C:C3:AB:3C:9B:D4` | The single controllable hardware identity |
| `COMMAND_TIMEOUT_SECONDS` | `60` | Pending/delivered command expiry |
| `MAX_SIMULATED_DEVICES` | `32` | Persistent simulation-profile cap |
| `SENTINEL_LAN_HOST` | `192.168.29.38` | Address used for the mobile-client link |
| `ENVIRONMENT_LABEL` | `Local environment` | Distinguishes isolated software QA instances |
| `OPENAI_API_KEY` | Empty | Enables external LLM interpretation |
| `OPENAI_MODEL` | `gpt-4.1-mini` | Configurable provider model |

The frontend bundle contains no administrator, ingest, command, or LLM secrets. Its optional `frontend/.env` accepts `VITE_API_URL` (including `/api`) and `VITE_WS_URL` (including `/ws/alerts`). In development, empty values use Vite's REST proxy and a direct backend WebSocket; when accessed from a phone, a loopback development socket target uses the page's LAN hostname instead. `BACKEND_PROXY_TARGET` changes development targets. Explicit `VITE_WS_URL` wins. Production builds use the page's own WebSocket host unless overridden. A separate frontend deployment needs the appropriate exact backend CORS origin and reverse-proxy routing; `vite preview` is only a build preview and does not provide the development proxy. Browser-simulation sessions keep only their own short-lived, identity-scoped credential in sessionStorage.

The console is read-only by default. Basic credentials are kept only in browser memory for the session and cleared on sign out or reload. Registration, whitelist removal, incident status changes, and analysis requests require authentication. Monitoring reads and WebSocket invalidations are intended for a private local lab and are not authenticated. For a shared deployment, put **all** routes behind an authenticated HTTPS gateway. Basic auth and a shared ingest token require TLS on untrusted networks. Client-reported identity and the optional token do not prove a physical MAC or protect a device against impersonation if secrets are compromised. No network enforcement, LAN packet capture, or automatic device discovery is implemented.

## Five demonstration scenarios

With the operational servers running and your actual ESP32 registered:

1. **Authorized hardware:** set the board to `NORMAL`. Verify `AUTHORIZED` in Live monitoring, `ONLINE` in Devices, and no alert for normal matching traffic.
2. **Unknown software identity:** run the command below. It creates `UNKNOWN-DEVICE-04` traffic, a `HIGH` alert, and an incident. It does not register the unknown identity.

   ```powershell
   .\.venv\Scripts\python.exe scripts/demo.py unknown
   ```

3. **Simulated identity mismatch:** the client loads the registered device and submits a different reported MAC with its ID. Verify `SUSPICIOUS`, `CRITICAL`, and the expected/observed MAC evidence. This is a **JSON identity simulation**, not physical spoofing.

   ```powershell
   .\.venv\Scripts\python.exe scripts/demo.py mismatch
   ```

4. **Abnormal communication:** use the board’s `BURST` command, or the controlled software client:

   ```powershell
   .\.venv\Scripts\python.exe scripts/demo.py burst
   ```

   Switch back to `NORMAL` and allow the 10-second window to expire. The incident remains open until an administrator resolves it.
5. **Incident intelligence:** open Security alerts, inspect an incident, and choose **Regenerate analysis**. Verify the saved summary, recommendations, provenance, and updated analysis timestamp. Test with the API key blank to confirm fallback. Set status to Investigating or Resolved and verify that the overview updates without reloading.

To use a registered ID other than `CCTV-ESP32-01`, add `--device-id YOUR-ID`. The script loads local admin credentials and the optional ingest token without printing them. After a burst, wait for the configured rate window to expire before expecting another normal classification.

For an explicitly software-only lab demonstration, run `scripts/demo.py all --software-only`. This registers a clearly named `LAB-ESP32-TEST` device and sends only `CONTROLLED_TEST` events. It **does write test records to the target database**; choose an isolated target when preserving a clean operational database. During this build all software integration data was written to `artifacts/integration.db` on an isolated port-8001 instance. The normal database was not seeded. `scripts/qa_server.py` is a loopback-only verification helper with an explicitly test-only login and must not be used as the operational server.

## Tests and build

```powershell
# From project root
.\.venv\Scripts\python.exe -m pytest -q

# From frontend
npm run build
npm test
```

The automated suite covers authorization, normalized registration, MAC uniqueness, DHCP, mismatch priority, unknown identities, threshold boundaries, window expiration, client-clock evasion, offline timeout, optional ingest authentication, duplicate grouping, status transitions, persistence, AI/fallback revisions, invalid provider responses, validation, filters, statistics, analytics, and WebSocket origin/update behavior. Frontend tests cover sign-in guidance and socket startup, cleanup, reconnect, and message handling. See `VERIFICATION.md` for actual build-session results and remaining hardware/provider limitations.

Current verification: **48 backend tests and 11 frontend tests pass; production build succeeds.** Added coverage includes persistent command delivery/acknowledgement/expiry/revocation, unchanged firmware heartbeat compatibility, simulation start/stop and real detection, scoped browser credentials, logical topology, idempotent database migration, and exact physical registration/alias correction. Browser layout checks covered ten routes at 320/768/1440 CSS pixels. Physical command switching and an actual Android browser remain acceptance checks.

## Sign-in and connection troubleshooting

- Command polling HTTP 409 with successful heartbeat HTTP 200: trust must match the **exact firmware device ID and station MAC**, not just a MAC under another ID. The `cctv-01` / `CCTV-ESP32-01` mismatch was diagnosed and corrected; the live backend then reported AUTHORIZED / ONLINE and polling 200. See the [repair record](docs/REGISTRATION_REPAIR.md) for evidence, authenticated transactional correction, and regression coverage. Restart the backend to load the new registration guards. Command-token failures return 401, not this registration conflict.
- `200 OK` dashboard and analytics logs are normal live updates. The server sends a status tick every five seconds so online/offline status stays current.
- `401` on `/api/auth/me` means the supplied administrator credentials were rejected. Open your local `backend/.env`, use its `ADMIN_USERNAME` (normally `admin`), and copy only the value after `ADMIN_PASSWORD=` into the password field. Restart the backend after changing environment values. Do not use the test-only credentials from `qa_server.py` for the operational server.
- Development WebSockets connect directly to FastAPI. Restart Vite and reload the browser after updating this configuration. React development remounts cancel deferred socket creation; cleanup of an in-flight handshake waits for it to open before a normal close. Actual failures still show a disconnected state and retry with backoff.
- `/api/v1/device-control/status` is not a Sentinel endpoint and is not requested by this project's frontend. A 404 for it does not indicate that the dashboard APIs failed. Check the browser Network panel's Initiator if an unrelated client keeps requesting it.

To check both running servers, file-based credentials, and the actual WebSocket handshake/ping without printing the password, run from the project root:

```powershell
.\.venv\Scripts\python.exe scripts/check_connection.py
```

## REST and WebSocket API

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/health` | Read |
| GET | `/api/auth/me` | Administrator |
| POST | `/api/devices/register` | Administrator |
| GET | `/api/devices` | Read |
| GET | `/api/devices/{device_id}` | Read, includes recent events |
| DELETE | `/api/devices/{device_id}` | Administrator, revokes whitelist only |
| POST | `/api/device/heartbeat` | Optional ingest token |
| GET | `/api/monitoring/events` | Read, classification/q/limit/offset |
| GET | `/api/alerts` | Read, severity/category/status/limit/offset |
| GET | `/api/alerts/{alert_id}` | Read |
| PATCH | `/api/alerts/{alert_id}/status` | Administrator |
| GET | `/api/incidents` | Read, limit/offset |
| GET | `/api/incidents/{incident_id}` | Read, evidence and latest analysis |
| POST | `/api/incidents/{incident_id}/analyze` | Administrator |
| GET | `/api/dashboard/stats` | Read |
| GET | `/api/analytics?hours=24` | Read, 1–168 hours |
| WS | `/ws/alerts` | Exact origin validation, invalidation events |

Command APIs, `/api/simulations` controls and scoped browser creation, and `/api/topology` are documented with exact payloads in the [multi-device API guide](docs/MULTI_DEVICE_GUIDE.md#new-and-extended-apis). They reuse existing administrator authentication, heartbeat processing, and live updates.

Heartbeat example (use actual board values for hardware):

```json
{
  "device_id": "CCTV-ESP32-01",
  "mac_address": "AA:BB:CC:DD:EE:FF",
  "ip_address": "192.168.1.40",
  "timestamp": "2026-11-13T06:00:00Z",
  "communication_mode": "NORMAL"
}
```

The example MAC and IP are illustrative and are never registered automatically. Software clients must add `"source": "CONTROLLED_TEST"`. Source labels are also client-reported; they are an aid to transparent demonstrations, not a trust boundary.

## Project layout

```text
SecureIoT-Sentinel/
  backend/                 # FastAPI app, schemas, SQLite, routes, services
  frontend/                # React/Vite, Tailwind, Axios, Recharts, Lucide
  esp32_firmware/
    secureiot_sentinel/    # Arduino sketch and configuration header
  scripts/                 # Setup, launchers, controlled client, isolated QA server
  tests/                   # Pytest API/detection/analysis/realtime coverage
  docs/                    # Multi-device architecture, operation and verification guide
  PRODUCT.md               # Confirmed product constraints
  DESIGN.md                # Interface visual system
  VERIFICATION.md           # Actual milestone and validation record
```

Implementation references: [FastAPI HTTP Basic authentication](https://fastapi.tiangolo.com/advanced/security/http-basic-auth/), [Vite](https://vite.dev/guide/), [Tailwind’s Vite integration](https://tailwindcss.com/docs/installation/using-vite), and [Espressif Wi-Fi APIs](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html).
