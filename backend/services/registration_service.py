"""Exact configured hardware identity and explicit, transactional alias correction."""
from fastapi import HTTPException


def validate_physical_registration(settings, payload):
    expected_id, expected_mac = settings.physical_device_id, settings.physical_device_mac
    if payload.mac_address == expected_mac and payload.device_id != expected_id:
        raise HTTPException(409, f"This is the configured ESP32 MAC. Register its exact firmware device ID {expected_id}; device names may be customized.")
    if payload.device_id == expected_id and payload.mac_address != expected_mac:
        raise HTTPException(409, f"The configured physical device {expected_id} requires station MAC {expected_mac}. Verify STATUS and the backend physical-device configuration.")
    if payload.replaces_device_id and (payload.device_id != expected_id or payload.mac_address != expected_mac):
        raise HTTPException(409, "Registration correction is restricted to the configured physical ESP32 ID and MAC.")


def revoke_registration_alias(conn, settings, payload):
    previous = payload.replaces_device_id
    if not previous:
        return
    if previous == payload.device_id:
        raise HTTPException(409, "The previous registration ID must differ from the firmware device ID.")
    row = conn.execute("SELECT mac_address FROM whitelist_records WHERE device_id=?", (previous,)).fetchone()
    if not row or row["mac_address"] != settings.physical_device_mac:
        raise HTTPException(409, "The previous registration must own this exact configured physical MAC. Nothing was changed.")
    conn.execute("DELETE FROM whitelist_records WHERE device_id=?", (previous,))
    conn.execute("UPDATE devices SET last_verified_at=NULL WHERE device_id=?", (previous,))
    conn.execute("UPDATE device_commands SET status='FAILED',error='Registration corrected to the configured firmware ID.' WHERE device_id=? AND status IN ('PENDING','DELIVERED')", (previous,))
    # An unused typo is not a second participant. Retain aliases with ANY history
    # or metadata; never rename/reclassify existing events, incidents, or profiles.
    references = ("communication_events", "security_incidents", "device_metadata",
                  "device_runtime", "device_commands", "simulation_devices")
    if not any(conn.execute(f"SELECT 1 FROM {table} WHERE device_id=? LIMIT 1", (previous,)).fetchone() for table in references):
        conn.execute("DELETE FROM devices WHERE device_id=?", (previous,))
