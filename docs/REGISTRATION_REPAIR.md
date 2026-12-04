# Physical ESP32 registration correction — 14 November 2026

## Observed cause

The operational database contained two different identities with the same reported MAC:

| Field | Trusted registration | Actual incoming heartbeat |
|---|---|---|
| Device ID | `cctv-01` | `CCTV-ESP32-01` |
| MAC | `1C:C3:AB:3C:9B:D4` | `1C:C3:AB:3C:9B:D4` |
| IP | `192.168.29.38` (PC address) | `192.168.29.50` (ESP32 address) |
| Whitelisted | Yes | No |
| Last seen / verified | Neither set | Seen, not verified |

`detection_engine.process_heartbeat()` looks up trust by the **exact device ID**, then compares the MAC. It correctly classified the actual board's messages as UNAUTHORIZED. Heartbeat HTTP 200 means accepted/classified, not authorized.

`command_service.authenticate_board()` checks the dedicated token, then configured ID/MAC, then the exact whitelist entry. The token was accepted; the actual firmware ID had no whitelist entry, so `require_physical()` returned 409. Registering the same MAC under another name/ID does not authorize the physical command channel.

The frontend's device-detail links use the selected database row's ID. `/api/devices/cctv-01` therefore came from the stored registration; there was no hardcoded `cctv-01` frontend alias. That row never received heartbeats and stayed OFFLINE. Matching registered heartbeats alone update `last_verified_at`; seeing traffic from a different ID must not make the alias online. The incorrect registered IP was also corrected, but IP is not the trust key and did not cause the 409. DHCP changes remain allowed.

## Credential verification

The ignored firmware `config.h` and backend `.env` command credentials matched. The live backend returned:

- Configured credential before repair: **409**, registration error.
- Deliberately incorrect credential: **401**, credential error.
- Configured credential after repair: **200**, `{"command":null}`.
- Incorrect credential after repair: **401**.

No credential was printed, changed, or copied into shareable source. The flashed board's reported 409 also indicates that its request passed the credential check in this code path. No authentication or registration requirement was disabled. The firmware and its heartbeat JSON were not modified, so this repair needs no firmware upload.

## Implemented correction

The existing administrator-protected registration endpoint now validates the configured physical pair. It rejects the configured station MAC under another ID, or the configured physical ID with another MAC, with actionable 409 messages. It does not silently rename incoming IDs, authorize by MAC alone, or auto-trust received traffic. Other simulated/ordinary identities continue to use their own registration.

For correcting existing mistakes, `DeviceRegistration` adds one optional field, `replaces_device_id`. Existing four-field registration payloads remain valid. The field is accepted only for the exact configured physical ID/MAC, and the previous whitelist record must own that same MAC. Correction, revocation of any old pending commands, and new whitelist insertion share one SQLite write transaction. Failure restores the original state. An alias with event, incident, runtime, command, simulation, or metadata history is retained as untrusted history; only an entirely unused typo row is removed. Historical classifications are never rewritten.

Example administrative correction through `POST /api/devices/register`:

```json
{
  "device_id": "CCTV-ESP32-01",
  "device_name": "CCTV CAMERA entrance",
  "mac_address": "1C:C3:AB:3C:9B:D4",
  "ip_address": "192.168.29.50",
  "replaces_device_id": "cctv-01"
}
```

This requires the existing administrator Basic authentication. It is an explicit correction, not a normal repeated registration request. Do not repeat it once the correct ID is trusted. The heartbeat, command polling, and acknowledgement payloads do not gain this field.

The registration form now explains exact firmware ID versus customizable display name and ESP32 IP versus computer IP. When registering a detected identity, its prefilled ID/MAC are read-only to prevent accidental substitution. Manual registration remains available, with backend validation enforced in all cases.

## Applied operational repair

A consistent SQLite backup was made at `artifacts/registration-before-correction.db`. After verifying the live administrator credentials, the corrected registration route was invoked with those credentials through its in-process HTTP transport. This let the tested new route apply one transaction while leaving the user's running server in place. It created no heartbeat, alert, command, or acknowledgement. The running server immediately used the corrected database state.

Trust moved from unused `cctv-01` to `CCTV-ESP32-01`, preserving the chosen display name and using the IP from matching actual DEVICE heartbeat evidence. The unused alias had no history and was removed. All existing event, incident, alert, analysis, recommendation, and simulation rows were checked against the backup and preserved. Foreign-key checks passed. The audit is `artifacts/registration-correction.json`.

Immediately after registration, `last_verified_at` remained null: registration alone does not establish online status. Subsequent incoming DEVICE heartbeats updated it normally. The live API then reported:

```text
CCTV-ESP32-01
MAC: 1C:C3:AB:3C:9B:D4
IP: 192.168.29.50
Authorization: TRUSTED
Status: ONLINE
Latest classification: AUTHORIZED
```

At the follow-up read, event IDs 174–176 were matching AUTHORIZED DEVICE heartbeats at approximately five-second intervals, ending `2026-11-14T05:03:38.448+00:00`. No software heartbeat was injected into the operational database during this investigation. These observations verify the registration/heartbeat recovery, not dashboard mode switching. No physical mode command was sent; the command history was empty.

Restart the backend once to load the new registration guards and improved conflict messages. The database correction is already effective in the running instance. Vite picks up the form change during development; refresh an already-open details panel to clear a stale alias selection. Any old UNAUTHORIZED incidents remain valid historical evidence and can be reviewed/resolved separately. Nothing automatically resolves or deletes them.

## Regression verification

`tests/test_registration_flow.py` adds seven cases covering wrong/case-mismatched configured ID, wrong configured MAC, the original alias conflict, credential-versus-registration failure, unauthorized correction, transactional correction, exact previous owner, history retention, online transition only after a new matching heartbeat, command poll/ACK after correction, and rollback on storage failure. Generic test fixtures now explicitly configure their illustrative hardware MAC; physical-specific tests configure their own intended MAC rather than depending on local `.env` values.

- Full backend suite: **48 passed**, one existing upstream Starlette/HTTPX warning, 8.12 seconds.
- Frontend suite: **11 passed**.
- Production frontend build: **passed**, 7.36 seconds.

The firmware was unchanged and did not require recompilation or upload. Physical dashboard BURST/NORMAL/STATUS execution and acknowledgement remain a separate acceptance test on the actual board.
