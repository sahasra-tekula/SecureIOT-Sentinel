from datetime import datetime, timedelta, timezone


def test_empty_topology_has_no_invented_devices_or_traffic(client):
    result = client.get("/api/topology").json()
    assert result["devices"] == result["links"] == []
    assert len(result["components"]) == 4 and "not a LAN scan" in result["scope"]


def test_topology_distinguishes_physical_simulated_and_actual_traffic(client, auth, app):
    app.state.settings.physical_device_mac = '1C:C3:AB:3C:9B:D4'
    physical = {"device_id":"CCTV-ESP32-01","device_name":"Physical camera","mac_address":"1C:C3:AB:3C:9B:D4","ip_address":"192.168.29.50"}
    client.post("/api/devices/register", auth=auth, json=physical)
    client.post("/api/device/heartbeat", json={k:v for k,v in physical.items() if k!='device_name'} | {"timestamp":datetime.now(timezone.utc).isoformat()})
    client.post("/api/simulations/devices", auth=auth, json={"device_id":"LAPTOP-IOT-01","device_name":"Simulated laptop","simulator_type":"LAPTOP"})
    result=client.get('/api/topology').json()
    by_id={d['device_id']:d for d in result['devices']}
    assert by_id['CCTV-ESP32-01']['device_kind']=='PHYSICAL'
    assert by_id['LAPTOP-IOT-01']['device_kind']=='SIMULATED' and by_id['LAPTOP-IOT-01']['event_count']==0
    assert len(result['links'])==1 and result['links'][0]['source']=='CCTV-ESP32-01'
    client.post('/api/simulations/LAPTOP-IOT-01/heartbeat',auth=auth,json={})
    result=client.get('/api/topology').json()
    sim=next(d for d in result['devices'] if d['device_id']=='LAPTOP-IOT-01')
    assert sim['latest_classification']=='UNAUTHORIZED' and sim['activity_status']=='ONLINE'
    assert len({d['device_id'] for d in result['devices']})==2 and len(result['links'])==2
    with app.state.db.connect(write=True) as conn:
        old=(datetime.now(timezone.utc)-timedelta(seconds=30)).isoformat(timespec='milliseconds')
        conn.execute('UPDATE devices SET last_seen=?,last_verified_at=?',(old,old))
    assert all(d['activity_status']=='OFFLINE' for d in client.get('/api/topology').json()['devices'])
