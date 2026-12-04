"""Deterministic priority: unknown > known-ID mismatch > rate > authorized.

Server receipt times and persisted events govern rate detection, never client clocks.
BEGIN IMMEDIATE serializes count/insert/deduplication even under concurrent requests.
"""
from datetime import datetime, timedelta, timezone
import logging
from ..database import utcnow
from .alert_service import create_or_group


def process_heartbeat(db, settings, payload):
    now = utcnow()
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=settings.rate_window)).isoformat(timespec="milliseconds")
    with db.connect(write=True) as conn:
        registered = conn.execute("SELECT mac_address FROM whitelist_records WHERE device_id=?", (payload.device_id,)).fetchone()
        expected = registered["mac_address"] if registered else None
        count = conn.execute("SELECT COUNT(*) FROM communication_events WHERE device_id=? AND received_at>=?",
                             (payload.device_id, cutoff)).fetchone()[0] + 1
        if not registered:
            classification, reason = "UNAUTHORIZED", "Device identity is not in the trusted-device whitelist."
        elif expected != payload.mac_address:
            classification, reason = "SUSPICIOUS", f"Reported MAC mismatch: expected {expected}, observed {payload.mac_address}. Client-reported identity; physical spoofing is unverified."
        elif count > settings.rate_threshold:
            classification, reason = "ABNORMAL", f"{count} messages in {settings.rate_window}s exceeds the configured threshold of {settings.rate_threshold}."
        else:
            classification, reason = "AUTHORIZED", "Registered device ID and reported MAC match; communication rate is normal."
        conn.execute("""INSERT INTO devices(device_id,device_name,mac_address,ip_address,last_seen)
          VALUES (?,?,?,?,?) ON CONFLICT(device_id) DO UPDATE SET last_seen=excluded.last_seen""",
          (payload.device_id, payload.device_id, payload.mac_address, str(payload.ip_address), now))
        if expected == payload.mac_address:
            conn.execute("UPDATE devices SET last_verified_at=?,ip_address=? WHERE device_id=?", (now, str(payload.ip_address), payload.device_id))
        event_id = conn.execute("""INSERT INTO communication_events
          (device_id,mac_address,ip_address,client_timestamp,received_at,communication_mode,source,classification,reason,message_count)
          VALUES (?,?,?,?,?,?,?,?,?,?)""", (payload.device_id, payload.mac_address, str(payload.ip_address),
          payload.timestamp.astimezone(timezone.utc).isoformat(), now, payload.communication_mode, payload.source,
          classification, reason, count)).lastrowid
        if (payload.device_id == settings.physical_device_id and payload.mac_address == settings.physical_device_mac
                and payload.source == "DEVICE"):
            conn.execute("""INSERT INTO device_runtime(device_id,communication_mode,confirmed_at,confirmation_source)
              VALUES (?,?,?,'HEARTBEAT') ON CONFLICT(device_id) DO UPDATE SET communication_mode=excluded.communication_mode,
              confirmed_at=excluded.confirmed_at,confirmation_source='HEARTBEAT'""", (payload.device_id, payload.communication_mode, now))
        incident_id, new_alert = None, False
        if classification != "AUTHORIZED":
            incident_id, new_alert = create_or_group(conn, payload, classification, reason, count, now, settings, expected)
    if new_alert:
        logging.getLogger("sentinel.detection").info(
            "Incident %s created: device=%s classification=%s source=%s",
            incident_id, payload.device_id, classification, payload.source)
    return dict(event_id=event_id, device_id=payload.device_id, classification=classification,
                reason=reason, message_count=count, incident_id=incident_id, new_alert=new_alert, received_at=now)

