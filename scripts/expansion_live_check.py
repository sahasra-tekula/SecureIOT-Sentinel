"""Read/write checks ONLY on the isolated QA server; never talks to the physical ESP32."""
import argparse
import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
IDENTITY = {'device_id':'CCTV-ESP32-01','mac_address':'1C:C3:AB:3C:9B:D4','ip_address':'192.168.29.50'}
AUTH = ('qa-operator','local-verification-only')
HEADERS = {'X-Device-Command-Token':'qa-command-token'}


def checked(response):
    response.raise_for_status()
    return response.json()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare-board','ack-pending','report'])
    args=parser.parse_args()
    print('ISOLATED SOFTWARE QA - command protocol emulation, not physical-device verification.')
    with httpx.Client(base_url='http://127.0.0.1:8001',timeout=20,trust_env=False) as client:
        assert checked(client.get('/api/dashboard/stats'))['environment_label']=='Isolated software QA'
        if args.action=='prepare-board':
            response=client.post('/api/devices/register',auth=AUTH,json=IDENTITY|{'device_name':'Protocol emulator (not hardware)'})
            if response.status_code!=409: checked(response)
            checked(client.post('/api/device/heartbeat',json=IDENTITY|{'timestamp':datetime.now(timezone.utc).isoformat(),'communication_mode':'NORMAL'}))
            print('Prepared an isolated NORMAL report for testing the command UI.')
        elif args.action=='ack-pending':
            command=checked(client.get('/api/device/commands/pending',params={k:IDENTITY[k] for k in ('device_id','mac_address')},headers=HEADERS))['command']
            assert command, 'Queue a command in the QA frontend first.'
            before=checked(client.get('/api/devices/CCTV-ESP32-01/commands'))
            mode=before['current_mode'] if command['command']=='STATUS' else command['command']
            response=checked(client.post('/api/device/commands/ack',headers=HEADERS,json=IDENTITY|{
                'timestamp':datetime.now(timezone.utc).isoformat(),'communication_mode':mode,'source':'DEVICE','command_id':command['id']}))
            assert response['status']=='ACKNOWLEDGED'
            print(json.dumps({'command':command['command'],'before_mode':before['current_mode'],'confirmed_mode':mode,'status':response['status']}))
        else:
            stats=checked(client.get('/api/dashboard/stats'))
            profiles=checked(client.get('/api/simulations'))
            topology=checked(client.get('/api/topology'))
            commands=checked(client.get('/api/devices/CCTV-ESP32-01/commands'))
            assert all(not p['running'] for p in profiles), 'Stop QA generators before final verification.'
            assert len({d['device_id'] for d in topology['devices']})==len(topology['devices'])
            assert all(d['event_count']>0 for d in topology['devices'] if any(l['source']==d['device_id'] for l in topology['links']))
            with sqlite3.connect(ROOT/'artifacts'/'expansion-qa.db') as conn:
                assert not conn.execute('PRAGMA foreign_key_check').fetchall()
                classifications=dict(conn.execute('SELECT classification,count(*) FROM communication_events GROUP BY classification').fetchall())
            with sqlite3.connect(ROOT/'artifacts'/'expansion-before.db') as original, sqlite3.connect(ROOT/'backend'/'data'/'sentinel.db') as operational:
                previous=original.execute('SELECT * FROM communication_events ORDER BY id').fetchall()
                current=operational.execute('SELECT * FROM communication_events WHERE id<=? ORDER BY id',(previous[-1][0],)).fetchall() if previous else []
                assert previous==current, 'Existing heartbeat history changed unexpectedly.'
                controlled=operational.execute("SELECT count(*) FROM communication_events WHERE source='CONTROLLED_TEST'").fetchone()[0]
            report={'checked_at':datetime.now(timezone.utc).isoformat(),'environment':'Isolated software QA',
                'physical_command_switching_verified':False,'command_protocol_emulated':True,'stats':stats,
                'classifications':classifications,'all_qa_generators_stopped':True,
                'topology_nodes':len(topology['devices']),'topology_traffic_links':len(topology['links']),
                'commands':[{'command':c['command'],'status':c['status'],'confirmed_mode':c['confirmed_mode']} for c in commands['commands']],
                'preserved_operational_event_rows':len(previous),'operational_controlled_test_events':controlled,
                'offline_simulations':[p['device_id'] for p in profiles if p['activity_status']=='OFFLINE']}
            (ROOT/'artifacts'/'expansion-live.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
