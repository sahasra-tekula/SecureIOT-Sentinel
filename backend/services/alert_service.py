from datetime import datetime, timezone, timedelta
from .ai_analysis import fallback, store_analysis


def create_or_group(conn, payload, classification, reason, count, now, settings, expected_mac):
    category, severity = {
        "UNAUTHORIZED": ("UNAUTHORIZED_DEVICE", "HIGH"),
        "SUSPICIOUS": ("MAC_MISMATCH", "CRITICAL"),
        "ABNORMAL": ("ABNORMAL_COMMUNICATION", "HIGH")
    }[classification]
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=settings.alert_cooldown)).isoformat(timespec="milliseconds")
    existing = conn.execute("""SELECT id FROM security_incidents WHERE device_id=? AND category=?
      AND mac_address=? AND source=? AND status!='RESOLVED' AND last_seen>=? ORDER BY id DESC LIMIT 1""",
      (payload.device_id, category, payload.mac_address, payload.source, cutoff)).fetchone()
    if existing:
        conn.execute("UPDATE security_incidents SET occurrences=occurrences+1,last_seen=?,message_count=?,reason=? WHERE id=?",
                     (now, count, reason, existing["id"]))
        return existing["id"], False
    evidence = dict(device_id=payload.device_id, mac_address=payload.mac_address,
                    expected_mac=expected_mac, ip_address=str(payload.ip_address), category=category,
                    severity=severity, reason=reason, source=payload.source, opened_at=now,
                    last_seen=now, message_count=count, occurrences=1)
    incident_id = conn.execute("""INSERT INTO security_incidents
      (device_id,mac_address,expected_mac,ip_address,category,severity,reason,source,opened_at,last_seen,message_count)
      VALUES (:device_id,:mac_address,:expected_mac,:ip_address,:category,:severity,:reason,:source,:opened_at,:last_seen,:message_count)""", evidence).lastrowid
    conn.execute("INSERT INTO security_alerts(incident_id,created_at) VALUES (?,?)", (incident_id, now))
    store_analysis(conn, incident_id, fallback(evidence), evidence, fallback_reason="Initial deterministic analysis.")
    return incident_id, True

