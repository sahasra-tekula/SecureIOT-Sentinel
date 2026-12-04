from concurrent.futures import ThreadPoolExecutor
from backend.services.detection_engine import process_heartbeat
from backend.schemas import Heartbeat


def test_concurrent_heartbeats_cannot_duplicate_alerts(app, heartbeat):
    payload = Heartbeat.model_validate(heartbeat)
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: process_heartbeat(app.state.db, app.state.settings, payload), range(12)))
    assert len({result["event_id"] for result in results}) == 12
    assert sum(result["new_alert"] for result in results) == 1
    with app.state.db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM communication_events").fetchone()[0] == 12
        assert conn.execute("SELECT occurrences FROM security_incidents").fetchone()[0] == 12
        assert conn.execute("SELECT COUNT(*) FROM security_alerts").fetchone()[0] == 1

