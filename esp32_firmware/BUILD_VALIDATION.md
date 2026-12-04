# Firmware validation

## Command-polling expansion — 14 November 2026

The updated `.ino` plus `remote_commands.h` compiled with the installed real ESP32 toolchain. No upload or serial-port action was performed.

| Item | Result |
|---|---|
| Arduino CLI / ESP32 core | 1.5.1 / 3.3.12 |
| FQBN | `esp32:esp32:esp32doit-devkit-v1` |
| Warning level / exit | `all` / 0, no compiler warnings reported |
| Program storage | 973,680 / 1,310,720 bytes (74%) |
| Static RAM | 48,856 / 327,680 bytes (14%) |
| Remaining RAM at link time | 278,824 bytes; not a runtime heap measurement |

Command from the project root:

```powershell
& 'C:\Users\Sahasra\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe' --config-file 'artifacts/firmware/arduino-cli.yaml' compile --fqbn esp32:esp32:esp32doit-devkit-v1 --build-path 'artifacts/firmware/build-command-polling' --output-dir 'artifacts/firmware/bin-command-polling' --jobs 2 --warnings all 'esp32_firmware/secureiot_sentinel'
```

The shared example contains placeholders only. Existing local Wi-Fi settings were preserved; a generated command credential was added only to ignored local configuration. Firmware binaries and sketch build directories are ignored because compiled secrets may be embedded.

The final suite passes **41 backend tests**, including the original firmware contract tests and new command tests; **11 frontend tests** and the production build also pass. An isolated browser/software protocol test exercised BURST → NORMAL → STATUS with pending states before acknowledgements. It was explicitly a protocol emulator, not the physical board. The user's original physical heartbeat success is reported in the [feature guide](../docs/MULTI_DEVICE_GUIDE.md); the updated firmware still needs uploading and hardware acceptance checks.

The record below describes the earlier heartbeat-only implementation and its verification state at that time; it is not the current expansion's scope.

## Original heartbeat-only record — 13 November 2026

## Compile-only verification

The actual sketch was compiled with the installed Espressif toolchain, not a syntax stub:

| Item | Verified value |
|---|---|
| Arduino CLI | 1.5.1, bundled inside Arduino IDE |
| ESP32 Arduino core | 3.3.12 |
| Board | DOIT ESP32 DEVKIT V1 |
| FQBN | `esp32:esp32:esp32doit-devkit-v1` |
| Compiler package | Installed `esp-x32/2601`, Xtensa ESP32 compiler |
| Warning level | `all` |
| Result | Exit code 0; no compiler warnings reported |
| Program storage | 948,912 / 1,310,720 bytes (72%) |
| Static RAM | 48,816 / 327,680 bytes (14%) |
| Remaining RAM at link time | 278,864 bytes for local variables/heap |

RAM figures are linker output, not a measurement of runtime heap usage on hardware.

The bundled CLI was found at:

```text
C:\Users\Sahasra\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe
```

The build command, from the project root, used local artifact/cache directories and the already installed core:

```powershell
& 'C:\Users\Sahasra\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe' --config-file 'artifacts/firmware/arduino-cli.yaml' compile --fqbn esp32:esp32:esp32doit-devkit-v1 --build-path 'artifacts/firmware/build' --output-dir 'artifacts/firmware/bin' --jobs 2 --warnings all 'esp32_firmware/secureiot_sentinel'
```

The artifact configuration is local and ignored by Git. For ordinary Arduino IDE use, click Verify after selecting the documented board. For a standalone CLI on PATH, the portable compile command is in the firmware README.

An initial sandboxed attempt could not load the toolchain DLL. The same compile succeeded with approved execution outside the sandbox. No toolchain replacement or dependency download was needed. No `--upload`, `-u`, or serial-port upload command was used.

## Existing backend contract verification

Files inspected before implementation:

- `backend/schemas.py`: identity validation, aware timestamp, mode/source enums, and forbidden extra fields.
- `backend/routes/monitoring.py`: exact `POST /api/device/heartbeat` endpoint.
- `backend/routes/devices.py`: administrator-protected whitelist registration and its fields.
- `backend/security.py` and `backend/config.py`: optional `X-Device-Token` ingest authentication; separate administrator credentials.
- `backend/services/detection_engine.py`: whitelist/MAC/rate priorities, server receipt-time window, and configurable thresholds.

`tests/test_firmware_contract.py` reads the **actual C++ JSON format string** from the sketch. It checks both modes against the existing Pydantic model and posts the same payload to isolated registration/heartbeat endpoints.

Actual command and result:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_firmware_contract.py -q --tb=short --basetemp=artifacts/firmware/pytest-contract
```

```text
4 passed, 1 warning in 0.27s
```

The single warning is the existing Starlette TestClient HTTPX deprecation, not a firmware warning. Tests verify JSON/schema compatibility, UTC awareness, the configured route/IP/port, use of runtime station identity APIs, successful registration and AUTHORIZED detection, and ABNORMAL detection on message 21. They do not measure the physical board's heartbeat timing. Illustrative test identities are confined to disposable test databases; no requests were sent to the operational heartbeat server.

## Scope and remaining physical checks

Changes are confined to firmware, its configuration/docs, a firmware contract test file, and documentation references. Existing backend and frontend source was not changed.

`config.h` still contains Wi-Fi placeholders and is ignored by the existing Git rules. The shareable example has the user's configured destination `http://192.168.29.38:8000/api/device/heartbeat`. No real Wi-Fi password, administrator password, ingest token, or LLM key was added to source or printed during validation.

**Physical communication is not verified.** Upload to the one actual ESP32, configure Wi-Fi, check station MAC/IP and UTC synchronization, register that actual identity, and verify NORMAL/BURST responses, recovery, and offline status using the firmware README. Compile success and software API tests are not substitutes for those hardware checks.
