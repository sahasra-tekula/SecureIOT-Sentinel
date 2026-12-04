# Verification record

## Registration-conflict follow-up — 14 November 2026

The actual database had trusted alias `cctv-01` with MAC `1C:C3:AB:3C:9B:D4` and the PC's `.38` IP, while actual heartbeats used untrusted `CCTV-ESP32-01` and board IP `.50`. Local command credentials matched; live polling with the configured credential returned 409 and an incorrect credential returned 401. Exact-ID whitelist lookup, not token failure or HTTP transport, caused the conflict and offline alias.

Added `backend/services/registration_service.py`, an optional explicit `replaces_device_id` field in registration only, transactional correction in `routes/devices.py`, and actionable alias diagnostics in `services/command_service.py`. The configured physical ID/MAC cannot be registered inconsistently. Administrator dependency, board token, exact physical identity, whitelist checks, detection, simulations, and heartbeat JSON remain enforced. `RegisterDevice.jsx` clarifies the identity/IP distinction and preserves detected ID/MAC as read-only form values. No firmware/configuration credential change was made.

A consistent backup is `artifacts/registration-before-correction.db`. The new route, with administrator authentication, corrected the operational whitelist in one transaction, kept the display name, used the actual heartbeat's IP, and removed only the unused alias with no history. Existing telemetry/incident/analysis/simulation rows were compared to the backup and preserved; foreign keys passed. The live server then returned polling **200** and rejected a wrong credential with **401**. Subsequent incoming DEVICE heartbeats became **AUTHORIZED**, and exact device details reported **TRUSTED / ONLINE**. No heartbeat was synthesized and no physical mode command or ACK was sent. Restart backend to activate the new prevention/diagnostic code; the database correction is already live.

Seven new registration-flow cases plus all earlier tests pass: **48 backend tests**, one existing upstream warning, 8.12s; **11 frontend tests**; production build passes in 7.36s. Test fixtures explicitly configure illustrative physical identity values for their own scenario. New coverage includes mismatched ID/MAC prevention, original alias reproduction, authentication, exact owner checks, history retention, online status after a real endpoint heartbeat, poll/ACK after correction, and transactional rollback. Firmware and physical mode-switching verification remain at the boundary stated below.

See [the full diagnosis and repair record](docs/REGISTRATION_REPAIR.md) and local `artifacts/registration-correction.json` / `artifacts/registration-fix-pytest.xml` for evidence. No new LLM work was performed.

## Multi-device expansion — 14 November 2026

Current result: **41 backend tests passed**, **11 frontend tests passed**, production frontend build succeeded, and the actual updated ESP32 firmware compiled. Original tests remain included. The physical board was not uploaded or commanded by this implementation. The user's reported original HTTP 200 heartbeats are the physical baseline; new dashboard switching remains unverified on hardware.

### Milestone changes, decisions, and verification

Paths in this table are relative to the project root. Existing implementations were extended rather than rebuilt.

| Milestone | Changed files / architecture | Verification and remaining physical work |
|---|---|---|
| Inspection | Reviewed backend routes, Pydantic schemas, authentication, seven-table schema, whitelist/detection/incident processing, WebSockets, all React pages/components/styles, firmware/config, and tests. Created consistent local SQLite backup `artifacts/expansion-before.db`. | Existing physical ID/MAC and 43 stored DEVICE heartbeats identified; no trust registration or test data was added to the operational DB. |
| 1. Dashboard command polling | `backend/services/command_service.py`, `routes/commands.py`, `models.py`, `schemas.py`, `config.py`, `main.py`, `routes/devices.py`, `services/detection_engine.py`; `frontend/src/components/DeviceModeControl.jsx`, extracted `DeviceDetails.jsx`; `esp32_firmware/secureiot_sentinel/{secureiot_sentinel.ino,remote_commands.h,config.example.h}`; `scripts/configure_device_control.py`. Persistent expiring command queue, dedicated board credential, physical identity/whitelist checks, poll/ack worker, evidence-only confirmed mode, existing live invalidations. | Five command tests plus four firmware contract tests passed. Queued/delivered mode does not optimistically become active; duplicate ACK, mode mismatch, expiry, restart, revocation, authentication and source restrictions tested. Real ESP32 compile passed. Physical upload, mode/ACK/timing, Serial regression, reconnect and concurrent heartbeat/poll behavior still require the board. |
| 2. Simulation Lab | `backend/services/simulation_service.py`, `routes/simulations.py`, `security.py`, `models.py`, `schemas.py`, `routes/monitoring.py`, `services/whitelist_service.py`; `frontend/src/pages/SimulationLab.jsx`. Unique profiles; explicit trust; actual HTTPX ASGI requests through unchanged heartbeat route/detection; start/stop, mode change, mismatch, persisted counts and recent actual results. | Four simulation tests passed, covering trusted, unauthorized, mismatch, burst, stop, scoped browser authorization and physical-ID reservation. Live UI/CLI produced actual detections and offline states on isolated QA. No additional physical boards are claimed or needed. |
| 2a. Mobile browser client | `frontend/src/pages/BrowserClient.jsx`, `services/browserClient.js`, `services/network.js`, existing `websocket.js`; browser creation/token validation in simulation service. Unique synthetic identity, two-hour scoped session token, sequential real requests, LAN-aware development WebSocket. | Browser UI created/stopped real heartbeat requests; payload/generator and LAN socket unit tests passed. Phone-sized layouts checked. Actual Android/LAN and background behavior still need a phone. |
| 2b. Laptop simulator | `scripts/laptop_simulator.py`. Local CLI reads ignored config, creates/reuses profile, explicitly registers only with flag, uses real TCP heartbeat API and CONTROLLED_TEST source. | Live CLI returned UNAUTHORIZED, AUTHORIZED after registration, SUSPICIOUS with changed MAC field, and ABNORMAL at count 21 in the window. This is software traffic, not laptop MAC capture/spoofing. |
| 3. Network Topology | `backend/routes/topology.py`, `frontend/src/pages/Topology.jsx`, `services/topology.js`, reused device details. Actual participants and recorded-traffic links; separate backend nodes; qualified LAN context; zoom, pan, list alternative, device selection, legend/loading/empty/error states. | Two backend topology tests and two frontend topology helpers pass. Browser selected actual recorded details. Isolated QA returned five unique device nodes/five recorded traffic links, with offline evidence retained. No LAN scan or discovery is claimed. |
| 4. Unified integration | `frontend/src/{App.jsx,expansion.css,index.css}`, `components/{Sidebar.jsx,Navbar.jsx,DeviceTable.jsx,RegisterDevice.jsx,SeverityBadge.jsx}`, `pages/{Devices.jsx,Dashboard.jsx}`, `backend/routes/dashboard.py`, `.env.example`, `.gitignore`. Original six pages retained; two main nav additions; origin/status/count distinctions; shared live updates. | Ten routes (eight main plus Setup/browser client) checked at 320/768/1440 CSS pixels: no page horizontal overflow or visible unnamed buttons. Mobile device details includes all mode/status controls. Browser error/warning log empty. Production build succeeds. |
| 5. Regression | `tests/{test_commands.py,test_simulations.py,test_topology.py,test_migration.py}` and frontend browser/network/topology tests; retained original suites; `scripts/{expansion_qa_server.py,expansion_live_check.py}`. | 41 backend + 11 frontend pass. Migration runs twice and preserves legacy identity/trust. Compiled firmware fits flash/RAM. Physical test boundary stated above. |
| 6. Documentation | `README.md`, `docs/MULTI_DEVICE_GUIDE.md`, `esp32_firmware/{README.md,BUILD_VALIDATION.md}`, `PRODUCT.md`, `DESIGN.md`, this record. | Exact APIs/payloads, additive tables, credentials, one-time upload, LAN/phone/CLI setup, demo sequence, limitations and physical acceptance checklist documented. |

### Final commands and results

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short --basetemp=artifacts/pytest-expansion-final-approved --junitxml=artifacts/expansion-pytest.xml
# 41 passed, 1 warning in 7.29s

# From frontend:
npm test
# 11 tests passed, 0 failed
npm run build
# Success in 13.17s; largest chunk charts 415.40 kB (118.99 kB gzip)
```

The single backend warning is the existing upstream Starlette TestClient/HTTPX deprecation. A sandbox run first failed to create its default temp directories; a workspace-temp run stalled inside the Windows TestClient. The approved run outside the sandbox passed using isolated fixture databases. Infrastructure failures are not counted as passing checks. No test changed detection assertions to obtain this result.

Firmware compile: DOIT ESP32 DEVKIT V1, FQBN `esp32:esp32:esp32doit-devkit-v1`, Arduino CLI 1.5.1, ESP32 core 3.3.12, `--warnings all`, exit 0, no reported compiler warnings. **973,680 bytes (74%) flash, 48,856 bytes (14%) static RAM**. See the firmware build record for exact command. No upload was performed.

### Isolated live evidence

QA backend port 8001 and frontend port 5175 used `artifacts/expansion-qa.db`, test-only credentials, environment label **Isolated software QA**, and no LLM key. No operational heartbeat or command requests were made. `artifacts/expansion-live.json` records:

- Five participant identities: one explicitly named **Protocol emulator (not hardware)** plus four simulations, including the unique browser client. The protocol emulator used a test-only command secret and only the isolated database.
- 186 actual endpoint events: 185 CONTROLLED_TEST plus one DEVICE-labeled software protocol heartbeat; 38 AUTHORIZED, 4 UNAUTHORIZED, 2 SUSPICIOUS, 142 ABNORMAL. DEVICE labels alone cannot prove hardware origin.
- BURST, NORMAL, and STATUS commands acknowledged by the software emulator. UI inspection confirmed prior current mode remained visible while each mode request was pending, then changed after ACK. This is **not physical dashboard switching verification**.
- Five unique topology device nodes with five recorded traffic links; all simulation generators stopped and all four simulations became offline. Foreign-key checks passed.
- All 43 original operational heartbeat rows match the pre-change backup; operational CONTROLLED_TEST event count remains zero.

Responsive audit: `artifacts/expansion-responsive.json`. Browser screenshots: `artifacts/expansion-topology-first.jpg` and `artifacts/expansion-topology-final.jpg`; these depict isolated software QA, not operational physical verification. The Windows browser capture surface crops some scaled content; responsive overflow assertions use actual DOM viewport measurements. No browser console warnings/errors were recorded.

The local operational `backend/.env` and firmware `config.h` now share a generated command credential; the existing Wi-Fi/password/URL were preserved and no values printed. The LAN CORS origin was added. Both files, artifacts, and configured firmware build output are ignored by Git. Restart backend/Vite and upload once to activate the new system. The actual physical device remains subject to administrator whitelist registration. No new LLM integration or live provider test was performed.

## Historical initial implementation record — 13 November 2026

Verified locally on **13 November 2026**, Windows, Python 3.13.10 and Node 24.14.1. Software tests do not verify physical hardware. The project lives in this directory; the parent `sentinel` directory was initially empty.

## Milestones and delivered files

| Milestone | Implemented files and behavior | Dependencies | Actual verification / status |
|---|---|---|---|
| 1. Initialization | `backend/`, `frontend/`, `.venv`, `.env.example`, `.gitignore`, setup/launch scripts, product and design records | Python requirements satisfied; 150 npm packages installed with lockfile | Environment created; backend imports and Vite build passed. Initial sandbox ensurepip and npm networking restrictions were resolved using approved execution. |
| 2. Firmware | `esp32_firmware/secureiot_sentinel/secureiot_sentinel.ino`, `config.h`, `config.example.h`; actual MAC/IP, NTP, reconnect, HTTP responses, NORMAL/BURST/STATUS | Bundled Arduino ESP32 WiFi/HTTPClient/time | Source implemented. No USB ESP32 or Arduino CLI found. Hardware compile/upload, Serial Monitor, Wi-Fi and physical heartbeats **not verified**. Only COM4/COM5 Bluetooth ports were enumerated. |
| 3. Backend | `backend/main.py`, `config.py`, `database.py`, `models.py`, `schemas.py`, routes and whitelist service | FastAPI 0.141.1, Uvicorn 0.52.1, Pydantic 2.13.4 | Real HTTP service started; health, registration, validation and whitelist APIs passed. |
| 4. Detection | `services/detection_engine.py`, `alert_service.py`; unknown identity, mismatch, sliding receipt-time rate, deterministic priority | Standard SQLite and Python | Boundary, priority, client-clock evasion, window expiry and concurrent detection tests passed. |
| 5. Incidents | Alert/incident routes, seven SQLite tables, foreign keys/indexes, grouped occurrences, status changes, logging | Standard sqlite3, rotating logging | Persistence test passed; actual QA server restart retained 26 initial events and three incidents. Further live checking produced 27 events/four incidents. Foreign-key check passed. |
| 6. Intelligence | `services/ai_analysis.py`; immediate fallback, optional structured LLM, saved revisions and actions | HTTPX 0.28.1; optional backend API key | Fallback generation/regeneration, valid mocked LLM output, invalid output and network failure tests passed. No live paid provider request was made; no key configured. |
| 7. React console | Six required pages plus Setup; modular components, context/hooks, central Axios service, reconnecting WebSocket transport, responsive CSS | React 19, Vite 7, Tailwind 4, Axios, Recharts, React Router, Lucide, self-hosted IBM Plex fonts; exact versions in package-lock | Production build passed. Browser sign-in, register/remove, search/details, filters, pause/resume, analysis and status actions verified. Desktop and mobile inspected. |
| 8. Integration | `scripts/demo.py`, `qa_server.py`, `live_check.py`; isolated SQLite QA environment | Same backend dependencies | Four controlled software scenarios and saved fallback recommendations passed against the running server. A new event appeared in the open React page without refresh. Physical ESP32 integration remains pending. |
| 9. Final checks/docs | `tests/`, `pytest.ini`, `README.md`, this record | Pytest 8.4.2 | **25 passed**, 3.77 seconds on final run; one upstream Starlette deprecation warning. Final frontend build passed in 6.42 seconds. Hardware/provider limitations are explicitly documented. |

## Final automated result

```text
25 passed, 1 warning in 3.77s
```

The warning is from Starlette's TestClient deprecating its HTTPX test transport in favor of httpx2. It does not fail the tests. HTTPX is intentionally retained for the backend's actual LLM requests. Failed early sandbox runs were infrastructure errors and are not counted as passing results.

Coverage includes authentication/fail-closed behavior, identity validation and MAC normalization, registration uniqueness and transaction rollback, DHCP changes, authorized/unknown/mismatched/rate detection, timeout, optional ingest token, event retention, deduplication and recurrence after resolution, persistence/relationships, fallback summaries and actions, LLM validation and failure, endpoint validation, filters/pagination, aggregate charts/stats, WebSocket delivery/origin validation, and concurrent writes.

## Live software scenarios

The initial four-scenario run used `LAB-ESP32-TEST` at an illustrative RFC 5737 address, `192.0.2.10`, in **`artifacts/integration.db`**, served on loopback port 8001. It did not impersonate a physical MAC at the network layer.

| Scenario | Observed result |
|---|---|
| Matching registered test identity | `AUTHORIZED`, no alert |
| `UNKNOWN-DEVICE-04` | `UNAUTHORIZED`, HIGH, incident 1 |
| Same registered ID with a different reported MAC | `SUSPICIOUS`, CRITICAL, expected/observed addresses recorded, incident 2 |
| 200 ms software heartbeats | `ABNORMAL` when count reached 21 in 10 seconds, HIGH, incident 3; later repeated detections grouped |
| Analyze each incident, no LLM key | `FALLBACK`, four recommendations stored per incident |
| Browser regeneration / status change | Saved a new analysis revision; incident 1 became `INVESTIGATING` |
| UI registration / removal | Disposable UI test identity registered then revoked; history retained |
| Live invalidation | `UI-LIVE-CHECK` appeared in the already-open filtered monitoring page after its HTTP heartbeat; no manual refresh |

All **27 communication events** were labeled `CONTROLLED_TEST`. Four incidents existed after the extra live check. The operational `backend/data/sentinel.db` contained **zero events and zero whitelist records** at verification.

## Browser and responsive verification

All seven routes were checked at effective widths **320, 769, 1025, and 1440 CSS pixels**. All 28 final checks had `document.scrollWidth <= innerWidth`. Wider tables scroll inside their own regions. The first inspection found overflow from a visually hidden alert-table header; positioning its scroll container fixed the issue, confirmed in the final batched pass.

All routes had one H1. Inspected visible controls had no unnamed icon buttons or unlabeled inputs. The narrow layout uses a native navigation dialog. The sign-in dialog and native form controls are keyboard accessible. Visible text contrast sampled on the populated overview had a minimum **5.24:1**, above 4.5:1. This was a computed-style inspection, not an assertion of an exhaustive accessibility certification. No browser console errors or warnings were reported in the captured verification logs.

Saved local QA artifacts (ignored by Git) include JUnit output, live API/database results, breakpoint reports, contrast results, and desktop/mobile screenshots under `artifacts/`. The populated screenshots show controlled test data. The operational first-run screenshot shows the empty database.

## Remaining external verification

- Compile and upload on a physical ESP32 DevKit V1 with Arduino ESP32 core, configure actual Wi-Fi/backend settings, and verify actual MAC/IP/HTTP serial output, NORMAL and BURST modes, reconnection, and offline timeout.
- If wanted, configure an actual provider key and verify real provider access and analysis. Only mocked HTTP responses and real deterministic fallback were tested here.
- Deployment to a shared or untrusted network requires authenticated TLS access for monitoring reads and ingest, plus the network's operational controls. This local heartbeat monitor is not a LAN scanner or enforcement appliance.

Taste and Impeccable guided the interface. The user chose direct code implementation. The Impeccable binary launcher was unavailable because its engine was not installed and its default cache was outside the writable workspace; its Markdown guidance and the supplied brief were used directly. No visual-engine check is claimed.

## Follow-up: sign-in and WebSocket logs

The supplied log showed successful dashboard queries, rejected administrator sign-in attempts, an unsupported device-control URL, and aborted development WebSocket proxy connections. Read-only checks against the user's running servers confirmed that the existing `backend/.env` credentials returned **200** both directly and through Vite. No password was printed, reset, or changed. The unsupported `/api/v1/device-control/status` URL is not referenced by the project; its requesting client was not identified.

WebSocket startup now defers construction so a discarded React development effect cancels before opening. Cleanup waits for an in-flight handshake before closing normally, stale handlers cannot affect a new connection, and invalid messages are ignored. Development live traffic connects directly to the backend URL derived by Vite, preserving backend origin checks. Production builds retain the same-origin fallback or explicit `VITE_WS_URL` override. Sign-in errors now explain how to use the local environment credentials.

Verification: **five frontend regression tests passed**; final production build passed in **9.74 seconds**. Live backend health, backend authentication, frontend-proxied authentication, and direct WebSocket handshake/ping/pong all passed. Vite runtime globals on the running frontend and a temporary port-5174 instance both contained the direct backend socket URL. The temporary instance was stopped after verification. No backend source or operational monitoring records were changed for this follow-up. `scripts/check_connection.py` provides the same read-only diagnosis without revealing the password.

## Follow-up: dedicated ESP32 firmware implementation

After inspecting the actual registration, heartbeat, schema, ingest-authentication, and detection code, the firmware was updated for `192.168.29.38:8000`. No frontend or backend source changes were required. The local configuration remains ignored by Git, with Wi-Fi credential placeholders and no secrets.

Arduino CLI **1.5.1** was discovered inside the installed Arduino IDE (it was not on PATH). The actual sketch compiled against installed ESP32 core **3.3.12** for **DOIT ESP32 DEVKIT V1**: **948,912 bytes / 72% flash**, **48,816 bytes / 14% static RAM**, no compiler warnings reported. **Four additional firmware contract tests passed** against the existing schemas and isolated API endpoints. See `esp32_firmware/BUILD_VALIDATION.md` for commands and the complete record.

This supersedes the initial milestone's compiler-availability limitation. Physical upload, Wi-Fi communication, and real board NORMAL/BURST behavior remain unverified; no upload was attempted. The dedicated firmware README documents these user-performed checks and the exact payload/endpoint.
