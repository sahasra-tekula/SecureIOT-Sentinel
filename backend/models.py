"""SQLite schema. Received timestamps are server-generated UTC ISO strings."""
SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
 device_id TEXT PRIMARY KEY, device_name TEXT NOT NULL,
 mac_address TEXT NOT NULL, ip_address TEXT NOT NULL,
 registered_at TEXT, last_seen TEXT, last_verified_at TEXT
);
CREATE TABLE IF NOT EXISTS whitelist_records (
 id INTEGER PRIMARY KEY, device_id TEXT UNIQUE NOT NULL REFERENCES devices(device_id),
 mac_address TEXT UNIQUE NOT NULL, registered_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS communication_events (
 id INTEGER PRIMARY KEY, device_id TEXT NOT NULL REFERENCES devices(device_id),
 mac_address TEXT NOT NULL, ip_address TEXT NOT NULL,
 client_timestamp TEXT NOT NULL, received_at TEXT NOT NULL,
 communication_mode TEXT NOT NULL, source TEXT NOT NULL,
 classification TEXT NOT NULL, reason TEXT NOT NULL, message_count INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_device_time ON communication_events(device_id, received_at);
CREATE INDEX IF NOT EXISTS idx_events_time ON communication_events(received_at);
CREATE INDEX IF NOT EXISTS idx_events_class ON communication_events(classification, id);
CREATE TABLE IF NOT EXISTS security_incidents (
 id INTEGER PRIMARY KEY, device_id TEXT NOT NULL REFERENCES devices(device_id),
 mac_address TEXT NOT NULL, expected_mac TEXT, ip_address TEXT NOT NULL,
 category TEXT NOT NULL, severity TEXT NOT NULL, reason TEXT NOT NULL,
 source TEXT NOT NULL, opened_at TEXT NOT NULL, last_seen TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN','INVESTIGATING','RESOLVED')),
 occurrences INTEGER NOT NULL DEFAULT 1, message_count INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_incident_group ON security_incidents(device_id,category,mac_address,last_seen);
CREATE TABLE IF NOT EXISTS security_alerts (
 id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL UNIQUE REFERENCES security_incidents(id),
 created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ai_incident_summaries (
 id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL REFERENCES security_incidents(id),
 summary TEXT NOT NULL, provenance TEXT NOT NULL, model TEXT,
 created_at TEXT NOT NULL, evidence_json TEXT NOT NULL, fallback_reason TEXT
);
CREATE INDEX IF NOT EXISTS idx_analysis_incident ON ai_incident_summaries(incident_id,id);
CREATE TABLE IF NOT EXISTS security_recommendations (
 id INTEGER PRIMARY KEY, analysis_id INTEGER NOT NULL REFERENCES ai_incident_summaries(id),
 position INTEGER NOT NULL, action TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS device_metadata (
 device_id TEXT PRIMARY KEY REFERENCES devices(device_id),
 device_kind TEXT NOT NULL CHECK(device_kind IN ('PHYSICAL','SIMULATED','UNKNOWN')),
 device_type TEXT NOT NULL DEFAULT 'UNKNOWN', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS device_runtime (
 device_id TEXT PRIMARY KEY REFERENCES devices(device_id), communication_mode TEXT NOT NULL,
 confirmed_at TEXT NOT NULL, confirmation_source TEXT NOT NULL, last_command_id INTEGER
);
CREATE TABLE IF NOT EXISTS device_commands (
 id INTEGER PRIMARY KEY, device_id TEXT NOT NULL REFERENCES devices(device_id),
 command TEXT NOT NULL CHECK(command IN ('NORMAL','BURST','STATUS')),
 status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','DELIVERED','ACKNOWLEDGED','FAILED','TIMED_OUT')),
 requested_at TEXT NOT NULL, expires_at TEXT NOT NULL, delivered_at TEXT,
 acknowledged_at TEXT, delivery_attempts INTEGER NOT NULL DEFAULT 0,
 confirmed_mode TEXT, error TEXT, requested_by TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_commands_device ON device_commands(device_id,id);
CREATE INDEX IF NOT EXISTS idx_commands_pending ON device_commands(status,expires_at);
CREATE TABLE IF NOT EXISTS simulation_devices (
 device_id TEXT PRIMARY KEY REFERENCES devices(device_id),
 simulator_type TEXT NOT NULL, created_at TEXT NOT NULL,
 client_token_hash TEXT, token_expires_at TEXT, last_error TEXT
);
"""

