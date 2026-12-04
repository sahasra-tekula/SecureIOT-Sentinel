import { test } from 'node:test'
import assert from 'node:assert/strict'
import { setTimeout as delay } from 'node:timers/promises'
import { browserPayload, startBrowserHeartbeats } from '../src/services/browserClient.js'
const session = { device_id:'MOBILE-ANDROID-01-TEST', mac_address:'02:00:00:00:00:01',ip_address:'192.0.2.10',client_token:'scoped-test-token' }

test('browser requests are explicitly simulated and carry the server-assigned identity', () => {
  const payload=browserPayload(session,'BURST')
  assert.equal(payload.source,'CONTROLLED_TEST')
  assert.equal(payload.mac_address,session.mac_address)
  assert.equal(payload.communication_mode,'BURST')
  assert.ok(payload.timestamp.endsWith('Z'))
})
test('generator sends the actual heartbeat route, passes through classification, and stops', async () => {
  const requests=[], results=[]
  const generator=startBrowserHeartbeats(session,{mode:'BURST',onResult:r=>results.push(r),post:async(path,payload,config)=>{
    requests.push({path,payload,config}); return {data:{classification:'SUSPICIOUS',event_id:requests.length}}
  }})
  await delay(240); generator.stop()
  const count=requests.length; await delay(240)
  assert.ok(count>=1); assert.equal(requests.length,count)
  assert.equal(requests[0].path,'/device/heartbeat')
  assert.equal(requests[0].config.headers['X-Simulation-Token'],session.client_token)
  assert.equal(results[0].classification,'SUSPICIOUS')
})
