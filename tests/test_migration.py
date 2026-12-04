import sqlite3
from backend.config import Settings
from backend.database import Database


def test_additive_schema_upgrade_preserves_existing_device_and_trust(tmp_path):
    path = tmp_path/'legacy.db'
    with sqlite3.connect(path) as conn:
        conn.executescript('''CREATE TABLE devices(device_id TEXT PRIMARY KEY,device_name TEXT NOT NULL,
          mac_address TEXT NOT NULL,ip_address TEXT NOT NULL,registered_at TEXT,last_seen TEXT,last_verified_at TEXT);
          CREATE TABLE whitelist_records(id INTEGER PRIMARY KEY,device_id TEXT UNIQUE NOT NULL REFERENCES devices(device_id),
          mac_address TEXT UNIQUE NOT NULL,registered_at TEXT NOT NULL);''')
        conn.execute('INSERT INTO devices(device_id,device_name,mac_address,ip_address) VALUES (?,?,?,?)',
                     ('CCTV-ESP32-01','Existing camera','1C:C3:AB:3C:9B:D4','192.168.29.50'))
        conn.execute('INSERT INTO whitelist_records(device_id,mac_address,registered_at) VALUES (?,?,?)',
                     ('CCTV-ESP32-01','1C:C3:AB:3C:9B:D4','2026-11-13T00:00:00+00:00'))
    Database(str(path))
    upgraded=Database(str(path))
    with upgraded.connect() as conn:
        assert conn.execute('SELECT count(*) FROM devices').fetchone()[0]==1
        assert conn.execute('SELECT mac_address FROM whitelist_records').fetchone()[0]=='1C:C3:AB:3C:9B:D4'
        for table in ('device_metadata','device_runtime','device_commands','simulation_devices'):
            assert conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0]==0
        assert conn.execute('PRAGMA foreign_key_check').fetchall()==[]
