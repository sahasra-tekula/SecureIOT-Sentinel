"""Persistent, expiring commands. Only device evidence confirms an operating mode."""
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from ..database import utcnow, rows

PENDING = ("PENDING", "DELIVERED")


def physical_identity(settings, device_id, mac):
    return device_id == settings.physical_device_id and mac.upper() == settings.physical_device_mac


def expire_commands(conn):
    return conn.execute("""UPDATE device_commands SET status='TIMED_OUT',error='Device did not acknowledge before expiry.'
      WHERE status IN ('PENDING','DELIVERED') AND expires_at<=?""", (utcnow(),)).rowcount


def require_physical(conn, settings, device_id):
    row = conn.execute("SELECT mac_address FROM whitelist_records WHERE device_id=?", (device_id,)).fetchone()
    if not row or not physical_identity(settings, device_id, row["mac_address"]):
        owner = conn.execute("SELECT device_id FROM whitelist_records WHERE mac_address=?", (settings.physical_device_mac,)).fetchone()
        if owner and owner["device_id"] != settings.physical_device_id:
            raise HTTPException(409, f"The ESP32 MAC is trusted under {owner['device_id']}, but firmware uses {settings.physical_device_id}. An administrator must correct the registration; aliases do not authorize commands.")
        raise HTTPException(409, f"Register the physical ESP32 as {settings.physical_device_id} with station MAC {settings.physical_device_mac} before sending commands.")


def authenticate_board(conn, settings, device_id, mac, token):
    if not settings.command_token:
        raise HTTPException(503, "Physical-device command credentials are not configured.")
    if not secrets.compare_digest(token.encode(), settings.command_token.encode()):
        raise HTTPException(401, "Invalid device command credential.")
    if not physical_identity(settings, device_id, mac):
        raise HTTPException(403, "Command polling is restricted to the configured physical ESP32 identity.")
    require_physical(conn, settings, device_id)


def create_command(db, settings, device_id, command, username):
    if not settings.command_token:
        raise HTTPException(503, "Configure DEVICE_COMMAND_TOKEN in backend/.env and the local firmware header first.")
    with db.connect(write=True) as conn:
        expire_commands(conn)
        require_physical(conn, settings, device_id)
        if conn.execute("SELECT 1 FROM device_commands WHERE device_id=? AND status IN ('PENDING','DELIVERED')", (device_id,)).fetchone():
            raise HTTPException(409, "A command is already pending. Wait for its acknowledgement or timeout.")
        now = utcnow()
        expires = (datetime.now(timezone.utc) + timedelta(seconds=settings.command_timeout)).isoformat(timespec="milliseconds")
        command_id = conn.execute("""INSERT INTO device_commands(device_id,command,requested_at,expires_at,requested_by)
          VALUES (?,?,?,?,?)""", (device_id, command, now, expires, username)).lastrowid
        return dict(conn.execute("SELECT * FROM device_commands WHERE id=?", (command_id,)).fetchone())


def poll_command(db, settings, device_id, mac, token):
    with db.connect(write=True) as conn:
        expire_commands(conn)
        authenticate_board(conn, settings, device_id, mac, token)
        row = conn.execute("""SELECT * FROM device_commands WHERE device_id=?
          AND status IN ('PENDING','DELIVERED') ORDER BY id LIMIT 1""", (device_id,)).fetchone()
        if not row:
            return None
        conn.execute("UPDATE device_commands SET status='DELIVERED',delivered_at=?,delivery_attempts=delivery_attempts+1 WHERE id=?", (utcnow(), row["id"]))
        return {"id": row["id"], "command": row["command"], "expires_at": row["expires_at"],
                "expires_at_unix": int(datetime.fromisoformat(row["expires_at"]).timestamp())}


def acknowledge(db, settings, payload, token):
    # Commit timeout updates before reporting an expired acknowledgement.
    with db.connect(write=True) as conn:
        expire_commands(conn)
    with db.connect(write=True) as conn:
        authenticate_board(conn, settings, payload.device_id, payload.mac_address, token)
        if payload.source != "DEVICE":
            raise HTTPException(403, "Simulated clients cannot acknowledge physical-device commands.")
        row = conn.execute("SELECT * FROM device_commands WHERE id=? AND device_id=?", (payload.command_id, payload.device_id)).fetchone()
        if not row:
            raise HTTPException(404, "Command not found.")
        if row["status"] == "TIMED_OUT":
            raise HTTPException(410, "Command expired; its acknowledgement was ignored.")
        if row["status"] in ("ACKNOWLEDGED", "FAILED"):
            return dict(row)  # Lost responses may be retried without repeating an operation.
        if row["status"] != "DELIVERED":
            raise HTTPException(409, "Command must be polled before acknowledgement.")
        mismatch = row["command"] != "STATUS" and row["command"] != payload.communication_mode
        status = "FAILED" if payload.status == "FAILED" or mismatch else "ACKNOWLEDGED"
        error = payload.error or ("Reported mode does not match requested mode." if mismatch else None)
        now = utcnow()
        conn.execute("""UPDATE device_commands SET status=?,acknowledged_at=?,confirmed_mode=?,error=? WHERE id=?""",
                     (status, now, payload.communication_mode, error, row["id"]))
        conn.execute("""INSERT INTO device_runtime(device_id,communication_mode,confirmed_at,confirmation_source,last_command_id)
          VALUES (?,?,?,'ACK',?) ON CONFLICT(device_id) DO UPDATE SET communication_mode=excluded.communication_mode,
          confirmed_at=excluded.confirmed_at,confirmation_source='ACK',last_command_id=excluded.last_command_id""",
          (payload.device_id, payload.communication_mode, now, row["id"]))
        return dict(conn.execute("SELECT * FROM device_commands WHERE id=?", (row["id"],)).fetchone())


def command_status(db, settings, device_id):
    with db.connect(write=True) as conn:
        expire_commands(conn)
        device = conn.execute("SELECT * FROM devices WHERE device_id=?", (device_id,)).fetchone()
        if not device:
            raise HTTPException(404, "Device not found.")
        trusted = conn.execute("SELECT mac_address FROM whitelist_records WHERE device_id=?", (device_id,)).fetchone()
        runtime = conn.execute("SELECT * FROM device_runtime WHERE device_id=?", (device_id,)).fetchone()
        commands = rows(conn.execute("SELECT * FROM device_commands WHERE device_id=? ORDER BY id DESC LIMIT 15", (device_id,)))
        heartbeat = conn.execute("""SELECT received_at FROM communication_events WHERE device_id=? AND mac_address=?
          AND source='DEVICE' ORDER BY id DESC LIMIT 1""", (device_id, settings.physical_device_mac)).fetchone()
    return {"device_id": device_id, "configured": bool(settings.command_token),
            "eligible": bool(trusted and physical_identity(settings, device_id, trusted["mac_address"])),
            "current_mode": runtime["communication_mode"] if runtime else None,
            "confirmed_at": runtime["confirmed_at"] if runtime else None,
            "confirmation_source": runtime["confirmation_source"] if runtime else None,
            "last_heartbeat_at": heartbeat["received_at"] if heartbeat else None,
            "latest_command": commands[0] if commands else None, "commands": commands}
