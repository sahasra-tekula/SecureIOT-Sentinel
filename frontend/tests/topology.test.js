import { test } from 'node:test'
import assert from 'node:assert/strict'
import { topologyTone, deviceKindLabel } from '../src/services/topology.js'
test('offline activity has a grey node while its recorded classification remains evidence', () => {
  assert.equal(topologyTone({activity_status:'OFFLINE',latest_classification:'UNAUTHORIZED',authorization:'UNTRUSTED'}),'offline')
  assert.equal(topologyTone({activity_status:'ONLINE',latest_classification:'UNAUTHORIZED',authorization:'UNTRUSTED'}),'unauthorized')
  assert.equal(topologyTone({activity_status:'ONLINE',latest_classification:'SUSPICIOUS',authorization:'TRUSTED'}),'suspicious')
  assert.equal(topologyTone({activity_status:'ONLINE',latest_classification:'AUTHORIZED',authorization:'TRUSTED'}),'trusted')
})
test('unknown origins are not presented as verified physical hardware', () => {
  assert.equal(deviceKindLabel({device_kind:'UNKNOWN'}),'Origin unverified')
  assert.equal(deviceKindLabel({device_kind:'SIMULATED'}),'Simulated device')
  assert.equal(deviceKindLabel({device_kind:'PHYSICAL'}),'Physical ESP32')
})
