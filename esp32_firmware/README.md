# SecureIoT Sentinel — ESP32 firmware

This sketch runs on **one ESP32 DevKit V1** and reports its own station MAC address and DHCP-assigned IP to the existing FastAPI heartbeat API. It does not register itself, spoof a MAC address, scan the LAN, or communicate with an LLM.

The configured computer address is **192.168.29.38**, port **8000**. The original heartbeat API is preserved. The multi-device expansion adds separate authenticated command polling and acknowledgement endpoints; see the [feature guide](../docs/MULTI_DEVICE_GUIDE.md).

## Files

```text
esp32_firmware/
  README.md
  secureiot_sentinel/
    secureiot_sentinel.ino
    remote_commands.h         # Polling worker, queues, and acknowledgement retry
    config.example.h          # Shareable configuration template
    config.h                  # Local configuration, ignored by Git
```

The sketch folder and `.ino` filename deliberately match so Arduino IDE opens the sketch correctly. The user's working local `config.h` was preserved, including its Wi-Fi settings. After a fresh Git clone, copy `config.example.h` to `config.h` in the same sketch folder; do not overwrite a working local header.

## 1. Configure Wi-Fi and the backend

Edit **`secureiot_sentinel/config.h`**:

```cpp
constexpr char WIFI_SSID[] = "YOUR_2_4_GHZ_WIFI";
constexpr char WIFI_PASSWORD[] = "YOUR_WIFI_PASSWORD";
constexpr char BACKEND_URL[] = "http://192.168.29.38:8000/api/device/heartbeat";
constexpr char DEVICE_ID[] = "CCTV-ESP32-01";
constexpr char DEVICE_API_TOKEN[] = "";
constexpr char DEVICE_COMMAND_TOKEN[] = "";
```

- Replace Wi-Fi placeholders with actual credentials before uploading. The current working sketch checks for nonempty settings; a nonempty placeholder is not a usable Wi-Fi credential.
- `192.168.29.38` is the **computer's** IPv4 address. The ESP32 obtains its **own, different** IP through DHCP. The firmware reads it with `WiFi.localIP()`; do not hardcode the computer address into the device payload.
- Use `ipconfig` in PowerShell to recheck the computer's active Wi-Fi/Ethernet adapter if its address changes. Update `BACKEND_URL` and re-upload when necessary. `localhost`, `127.0.0.1`, `0.0.0.0`, and port `5173` are not valid destinations for this board's heartbeat.
- The ESP32 needs a **2.4 GHz** Wi-Fi network. The computer can use Ethernet or another band on the same reachable LAN. Guest-network isolation can prevent access between clients.
- Leave `DEVICE_API_TOKEN` empty if the backend's `DEVICE_API_TOKEN` is empty. If the backend enables it, copy that **ingest token** into this local header; it is sent as `X-Device-Token`. The current backend does not require administrator Basic authentication for heartbeats.
- Configure the separate `DEVICE_COMMAND_TOKEN` for dashboard control. From the project root run `.\.venv\Scripts\python.exe scripts/configure_device_control.py`; it synchronizes a private command credential into `backend/.env` and the ignored local header without printing it or changing Wi-Fi settings. This has already been done in the current workspace. Restart the backend and upload the updated sketch once. A fresh empty command token disables remote control while leaving ordinary heartbeats and Serial commands available.
- Do not add an administrator password, `OPENAI_API_KEY`, or any other LLM secret to the firmware. Keep real secrets out of `config.example.h`. `config.h` is already excluded by the project's `.gitignore`; never force-add it. Firmware binaries can contain Wi-Fi credentials, so do not share configured binaries either.

`NTP_SERVER_PRIMARY` and `NTP_SERVER_SECONDARY` are configurable in the same header. The default servers are `pool.ntp.org` and `time.nist.gov`. A valid UTC clock is necessary because the backend requires a timezone-aware timestamp. The sketch retries synchronization and does not send a fabricated epoch while waiting.

## 2. Start the existing backend for LAN access

If the backend already runs on port 8000, stop that instance with Ctrl+C first. From the **project root**, run:

```powershell
cd "C:\Users\Sahasra\OneDrive\Desktop\sentinel\SecureIoT-Sentinel"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

`--host 0.0.0.0` makes FastAPI listen on the LAN interface. It is a server bind address, not the address to put in firmware. Keep the computer on a trusted private network; the heartbeat is HTTP on this demonstration LAN. Do not expose this service through router port forwarding.

On Windows, allow the Python process or TCP port **8000** for the **private** network profile if the firewall blocks it. This guide does not modify firewall rules automatically.

Open this URL on the computer, and preferably also on another device connected to the same LAN:

[http://192.168.29.38:8000/api/health](http://192.168.29.38:8000/api/health)

It should return JSON with `"status": "ok"`. This reachability check is separate from physical ESP32 verification.

The existing frontend still starts normally in a second terminal:

```powershell
cd "C:\Users\Sahasra\OneDrive\Desktop\sentinel\SecureIoT-Sentinel\frontend"
npm run dev
```

Open [the local dashboard](http://127.0.0.1:5173). Browser CORS settings do not govern the ESP32's HTTP requests; do not loosen CORS to fix a board connection problem.

## 3. Arduino IDE board and libraries

1. Open Arduino IDE 2.x.
2. In **File → Preferences → Additional boards manager URLs**, add the official stable package URL if needed:

   ```text
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```

3. In **Boards Manager**, install **esp32 by Espressif Systems**. ESP32 core **3.3.12** is available on this computer and is used for compile verification.
4. Select **Tools → Board → esp32 → DOIT ESP32 DEVKIT V1**. Its CLI board identifier is `esp32:esp32:esp32doit-devkit-v1`. If that board entry is unavailable, **ESP32 Dev Module** is the generic classic-ESP32 alternative; it has not been separately compiled for this deliverable.
5. For the usual DevKit V1, use 4 MB flash, the default partition scheme, and **115200** upload speed as a reliable starting point. Do not select ESP32-S2/S3/C3, Arduino Uno, or a Bluetooth virtual COM port.
6. Libraries: **WiFi**, **HTTPClient**, time/SNTP, FreeRTOS task/queue support, and **cJSON** come with the ESP32 board package. `Arduino.h`, `<time.h>`, `<cstring>`, `<stdint.h>`, and `<atomic>` are bundled core/toolchain headers. No ArduinoJson or third-party Arduino library is required. The actual expanded sketch compiled against core 3.3.12.

Official references: [Espressif installation guide](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html), [station Wi-Fi APIs](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html), and [the HTTPClient header](https://github.com/espressif/arduino-esp32/blob/master/libraries/HTTPClient/src/HTTPClient.h).

## 4. Compile, upload, and open Serial Monitor

1. Open **`secureiot_sentinel/secureiot_sentinel.ino`** through **File → Open**. Verify that the `config.h` tab is present and has your local settings.
2. Connect the single ESP32 with a **USB data cable**. Select its actual USB serial port under **Tools → Port**. Install the correct CP210x or CH340 USB driver if your board needs one.
3. Click **Verify** to compile.
4. Click **Upload**. If the uploader remains at `Connecting...`, hold **BOOT** until connection begins, then release it. Some boards may need a brief **EN/RESET** press.
5. Open **Tools → Serial Monitor**, choose **115200 baud**, and set line ending to **Newline** or **Both NL & CR**. Reset the board if you missed the startup output.
6. The firmware starts in **NORMAL**. It prints Wi-Fi status transitions, the real station MAC, local device IP, backend URL, clock status, and commands. Credentials and token values are not printed.
7. Send `STATUS` at any time to print this information again. Commands are case-insensitive; an oversized or unknown command is rejected safely.

Optional command-line compile, from the project root, if `arduino-cli` is on PATH:

```powershell
arduino-cli compile --fqbn esp32:esp32:esp32doit-devkit-v1 --warnings all --build-path artifacts/firmware/build --output-dir artifacts/firmware/bin esp32_firmware/secureiot_sentinel
```

On this computer the bundled executable is at:

```text
C:\Users\Sahasra\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe
```

Compiling does not upload or verify a physical connection. No upload command was executed as part of this task.

## 5. Register the actual ESP32 identity

The sketch deliberately does **not** auto-register itself. The existing backend requires administrator approval to add a whitelist entry.

1. Read **Actual station MAC** and **Local device IP** from `STATUS`. Do not use the PC's MAC, a Bluetooth MAC, or the illustrative sample below.
2. Sign into the dashboard with your administrator credentials from `backend/.env`.
3. On **Devices → Register device**, enter:

   | Field | Value |
   |---|---|
   | Device ID | `CCTV-ESP32-01` |
   | Device name | A chosen name, such as `ESP32 CCTV camera` |
   | MAC address | The actual station MAC printed by this board |
   | IP address | The actual local IP printed by this board |

The existing registration API is **`POST /api/devices/register`**, with `device_id`, `device_name`, `mac_address`, and `ip_address`, protected by administrator Basic authentication. Registration timestamps and status are assigned by the server, not sent by the ESP32.

If the ID was previously registered to a software-test or different MAC, an administrator must correct that whitelist entry before expecting authorized traffic. Heartbeats sent before registration are correctly classified as `UNAUTHORIZED`; that response is not a Wi-Fi or HTTP failure.

## Exact heartbeat contract

**HTTP POST:** `http://192.168.29.38:8000/api/device/heartbeat`

**Header:** `Content-Type: application/json`

**Optional header:** `X-Device-Token: <configured ingest token>`

The payload below uses the user-reported board identity and an illustrative timestamp. The sketch reads its actual `WiFi.macAddress()`, `WiFi.localIP()`, and synchronized UTC clock on every request; it does not hardcode the MAC or DHCP IP:

```json
{
  "device_id": "CCTV-ESP32-01",
  "mac_address": "1C:C3:AB:3C:9B:D4",
  "ip_address": "192.168.29.50",
  "timestamp": "2026-11-13T06:00:00Z",
  "communication_mode": "NORMAL",
  "source": "DEVICE"
}
```

The actual Pydantic `Heartbeat` schema requires `device_id`, `mac_address`, `ip_address`, and an aware `timestamp`. It accepts `NORMAL`/`BURST` modes (default `NORMAL`) and `DEVICE`/`CONTROLLED_TEST` sources (default `DEVICE`); the firmware explicitly sends both. Extra fields are forbidden, so RSSI and uptime are printed to Serial only, not added to JSON. MACs are normalized by the backend. DHCP changes alone do not trigger identity-mismatch alerts.

## 6. Test NORMAL and BURST

After the one-time firmware upload and physical whitelist registration, the same commands are available from **Devices → physical device details**. NORMAL/BURST requests stay PENDING or DELIVERED until device evidence arrives. STATUS requests the actual current mode; the panel also shows last command time, delivery status, last heartbeat, and confirmation time. See the [dashboard control procedure](../docs/MULTI_DEVICE_GUIDE.md#dashboard-mode-control). Serial commands below remain supported.

### NORMAL

Send `NORMAL` and press Enter. The target interval is **5000 ms**. After Wi-Fi and NTP are ready and the device is registered, inspect:

- Serial Monitor: `HTTP response code: 200`, followed by the actual JSON response body containing `"classification":"AUTHORIZED"`.
- Dashboard → Live monitoring: the registered ID, actual MAC/IP, `AUTHORIZED`, and device-reported source.
- Devices: a recent matching heartbeat makes the trusted device `ONLINE`.

`HTTP 200` means the backend accepted and classified the heartbeat. Always read its `classification`; a successfully received but unregistered or mismatched identity still returns 200.

### BURST

Send `BURST` and press Enter. The target interval becomes **200 ms**; the JSON mode becomes `BURST`. With the default backend configuration, **more than 20 received messages in a sliding 10-second window** produces `ABNORMAL`, severity `HIGH`. The serial response includes the count, reason, and incident ID. Inspect the alert and its analysis on the existing dashboard.

Detection is based on the actual server receipt rate, not the `BURST` label. Requests are sequential and have bounded timeouts; HTTP latency or a slow network can reduce the achievable rate. Compare the printed **Request elapsed** time with 200 ms if the threshold is not reached. No backlog of synthetic catch-up messages is queued.

Send `NORMAL` to finish the deliberate rate test. Allow at least the backend's 10-second window to expire before expecting normal classifications again. Existing incidents remain open until an administrator resolves them. Repeated burst detections are grouped while every heartbeat remains logged. If you changed the backend's configured threshold/window, use those values instead of the defaults above.

Disconnect Wi-Fi or power off the board to check recovery/offline behavior on your hardware. Wi-Fi reconnect is attempted every 10 seconds while disconnected; no blocking Wi-Fi wait loop is used. A request can occupy the main loop until its configured HTTP timeouts expire. With the default backend timeout, the trusted device becomes offline after 20 seconds without a matching heartbeat, plus up to five seconds for the dashboard status update.

## Remote command protocol

`remote_commands.h` starts one FreeRTOS worker for polling and acknowledgement, separate from the heartbeat HTTP request. Main-loop queues execute NORMAL, BURST, and STATUS using the existing functions. An atomic mode value lets acknowledgement report the actual current mode. Poll/ack HTTP operations use separate clients and bounded 700 ms timeouts. The worker skips requests without Wi-Fi or a valid UTC clock. Network failure does not reset the heartbeat mode.

- Poll every two seconds: `GET http://192.168.29.38:8000/api/device/commands/pending?device_id=CCTV-ESP32-01&mac_address=<actual station MAC>`.
- Header: `X-Device-Command-Token: <private configured command credential>`.
- No pending work returns `{"command":null}`. Work includes `id`, `command`, `expires_at`, and `expires_at_unix`.
- The main loop executes a nonexpired command and returns an acknowledgement to the worker. Duplicate command IDs are acknowledged without re-execution; older IDs and expired work are rejected.
- Acknowledge: `POST http://192.168.29.38:8000/api/device/commands/ack`, same credential, `Content-Type: application/json`.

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

Actual values come from runtime identity/clock/mode and the polled command. These extra acknowledgement fields are **not** added to heartbeats. Failed acknowledgements are retried while the command remains valid; terminal rejection/expiry is logged. A device reboot starts NORMAL as before. Polling requires the configured ID/actual MAC to be whitelisted, and a credential is required even if heartbeat ingest authentication is disabled. This does not cryptographically attest hardware identity.

## Troubleshooting

| Symptom | Check / recovery |
|---|---|
| `Wi-Fi placeholders are still present` | Fill in the local `config.h`, save, and upload again. Editing `config.example.h` alone does not change an existing `config.h`. |
| SSID not found / repeated reconnect | Use 2.4 GHz, confirm case-sensitive SSID, signal, router availability, and credentials. Check the Serial status message. |
| No USB serial port / upload timeout | Use a data cable, correct CP210x/CH340 driver, actual board COM port, 115200 upload speed, and BOOT if needed. Close another program holding the port. |
| Garbled Serial text | Set 115200 baud. A brief boot message may precede the sketch output. Reset the board after opening the monitor. |
| Typing commands has no effect | Select Newline or Both NL & CR; send `NORMAL`, `BURST`, or `STATUS`. A current HTTP request may delay command handling until its timeout. |
| Waiting for NTP | DNS and UDP 123 must reach a configured NTP server. Set a reachable local NTP server if the LAN has no Internet. No heartbeat is sent with an invalid clock. |
| Negative HTTP code / connection refused / timeout | Start FastAPI with `--host 0.0.0.0 --port 8000`; recheck computer IPv4 `192.168.29.38`, private-network firewall TCP 8000, same reachable LAN, and guest-client isolation. |
| HTTP 401 | Match `DEVICE_API_TOKEN` on board and backend, or leave both empty. The administrator login is separate and is not used for heartbeats. |
| Command polling/ack HTTP 401 | Match the separate `DEVICE_COMMAND_TOKEN`, restart the backend, and upload the configured firmware. Do not use the administrator password as a board token. |
| Command HTTP 409 / dashboard timeout | Register the actual configured board ID/MAC; verify new firmware is uploaded and polling. Wait for an outstanding command to finish or expire. |
| Command acknowledgement HTTP 410 | The command expired before acknowledgement. Request a fresh command after connectivity recovers; do not interpret the old request as confirmed. |
| HTTP 404 / 405 | Use the exact URL and POST method: `/api/device/heartbeat`, singular `device`. Port 5173 is the frontend, not the firmware API. |
| HTTP 307 / 308 | Remove an accidental trailing slash and use the exact heartbeat path. The firmware does not silently follow redirects. |
| HTTP 422 | Inspect the printed validation response. Required timestamp must include UTC `Z`; do not add unsupported JSON fields. The supplied sketch builds the validated contract. |
| HTTP 5xx | Inspect the backend terminal/log and database availability. The board logs the body and tries again at its next scheduled attempt. |
| HTTP 200 but `UNAUTHORIZED` | Register this actual device ID/MAC through the existing administrator workflow. |
| HTTP 200 but `SUSPICIOUS` | Registered ID exists but its stored MAC differs. Compare the station MAC from `STATUS` with Devices. This is client-reported identity mismatch, not verified physical spoofing. |
| No `ABNORMAL` during BURST | Confirm registration/MAC first; other detections take priority. Confirm rate threshold/window and request elapsed time; `BURST` mode alone is not the detection rule. |

## Validation boundary

The heartbeat JSON template is tested directly against the existing Pydantic schema and isolated FastAPI registration/heartbeat endpoints. Backend/frontend additions provide polling, simulations, and topology while retaining that contract. Compile results are recorded in [BUILD_VALIDATION.md](BUILD_VALIDATION.md).

The user reports that the original firmware successfully communicated physically with HTTP 200, actual station MAC `1C:C3:AB:3C:9B:D4`, and device IP `192.168.29.50`. **The expanded firmware was compiled but not uploaded during this implementation. Physical dashboard mode switching, acknowledgement, polling/heartbeat concurrency, Serial regression, and outage recovery remain unverified.** Confirm them on the actual board after uploading. Browser/software protocol emulation is recorded separately and does not establish physical results.
