from datetime import datetime, timezone, timedelta
from ..database import rows


def list_devices(db, settings):
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=settings.heartbeat_timeout)).isoformat(timespec="milliseconds")
    with db.connect() as conn:
        result = rows(conn.execute("""SELECT d.*, w.mac_address AS expected_mac,
          CASE WHEN w.id IS NULL THEN 'UNTRUSTED' ELSE 'TRUSTED' END AS authorization,
          CASE WHEN w.id IS NOT NULL AND d.last_verified_at >= ? THEN 'ONLINE' ELSE 'OFFLINE' END AS status,
          CASE WHEN d.last_seen >= ? THEN 'ONLINE' ELSE 'OFFLINE' END AS activity_status,
          m.device_kind AS declared_kind,m.device_type,
          (SELECT COUNT(*) FROM communication_events e WHERE e.device_id=d.device_id) AS event_count,
          (SELECT classification FROM communication_events e WHERE e.device_id=d.device_id ORDER BY id DESC LIMIT 1) AS latest_classification,
          (SELECT communication_mode FROM communication_events e WHERE e.device_id=d.device_id ORDER BY id DESC LIMIT 1) AS last_reported_mode,
          (SELECT COUNT(*) FROM communication_events e WHERE e.device_id=d.device_id AND source='DEVICE') AS device_reported_events
          FROM devices d LEFT JOIN whitelist_records w ON d.device_id=w.device_id
          LEFT JOIN device_metadata m ON m.device_id=d.device_id
          ORDER BY d.last_seen DESC, d.device_id""", (cutoff, cutoff)))
    for device in result:
        kind = device.pop("declared_kind")
        if not kind:
            if device["device_id"] == settings.physical_device_id and device["mac_address"] == settings.physical_device_mac:
                kind = "PHYSICAL"
            elif device["event_count"] and not device["device_reported_events"]:
                kind = "SIMULATED"
            else:
                kind = "UNKNOWN"
        device["device_kind"] = kind
        device["display_status"] = device["status"] if device["authorization"] == "TRUSTED" else device["activity_status"]
        device["device_type"] = device["device_type"] or ("ESP32" if kind == "PHYSICAL" else "UNKNOWN")
    return result

