import { test } from 'node:test'
import assert from 'node:assert/strict'
import { socketUrl } from '../src/services/network.js'

test('a phone uses the computer LAN hostname rather than its own loopback', () => {
  assert.equal(socketUrl('', 'ws://127.0.0.1:8000/ws/alerts', {hostname:'192.168.29.38'}), 'ws://192.168.29.38:8000/ws/alerts')
  assert.equal(socketUrl('', 'ws://127.0.0.1:8000/ws/alerts', {hostname:'127.0.0.1'}), 'ws://127.0.0.1:8000/ws/alerts')
})
test('explicit and production websocket routes are preserved', () => {
  assert.equal(socketUrl('wss://custom.test/socket','ws://localhost:8000/ws/alerts',{}), 'wss://custom.test/socket')
  assert.equal(socketUrl('', '', {protocol:'https:',host:'sentinel.test',hostname:'sentinel.test'}), 'wss://sentinel.test/ws/alerts')
})
