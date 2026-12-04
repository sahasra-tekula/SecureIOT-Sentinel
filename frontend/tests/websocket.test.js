import { test } from 'node:test'
import assert from 'node:assert/strict'
import { setTimeout as delay } from 'node:timers/promises'
import { connectLive } from '../src/services/websocket.js'

function setup(t) {
  const original = globalThis.WebSocket
  class TestSocket {
    static CONNECTING = 0
    static OPEN = 1
    static CLOSED = 3
    static instances = []
    readyState = TestSocket.CONNECTING
    sent = []
    closes = []
    constructor(url) { this.url = url; TestSocket.instances.push(this) }
    open() { this.readyState = TestSocket.OPEN; this.onopen?.() }
    close(code, reason) { this.closes.push({ code, reason, state: this.readyState }); this.readyState = TestSocket.CLOSED; this.onclose?.() }
    send(message) { this.sent.push(message) }
    message(value) { this.onmessage?.({ data: value }) }
    disconnect() { this.readyState = TestSocket.CLOSED; this.onclose?.() }
  }
  globalThis.WebSocket = TestSocket
  t.after(() => { globalThis.WebSocket = original })
  return TestSocket
}

test('development setup/cleanup/setup opens one socket, not an aborted handshake', async t => {
  const Socket = setup(t)
  const first = connectLive(() => {}, () => {}, 'ws://localhost/test')
  first()
  const stop = connectLive(() => {}, () => {}, 'ws://localhost/test')
  t.after(stop)
  await delay(10)
  assert.equal(Socket.instances.length, 1)
  assert.equal(Socket.instances[0].closes.length, 0)
  Socket.instances[0].open()
})

test('cleanup during handshake waits for open and closes normally without callbacks', async t => {
  const Socket = setup(t)
  const states = []
  const stop = connectLive(state => states.push(state), () => assert.fail('retired event'), 'ws://localhost/test')
  await delay(10)
  const ws = Socket.instances[0]
  stop()
  assert.equal(ws.closes.length, 0)
  ws.open()
  assert.deepEqual(ws.closes, [{ code: 1000, reason: 'View closed', state: Socket.OPEN }])
  assert.deepEqual(states, ['connecting'])
})

test('delivers live events, ignores protocol pongs and malformed frames, closes once', async t => {
  const Socket = setup(t)
  const events = [], states = []
  const stop = connectLive(state => states.push(state), event => events.push(event), 'ws://localhost/test')
  t.after(stop)
  await delay(10)
  const ws = Socket.instances[0]
  ws.open()
  ws.message('not json')
  ws.message('null')
  ws.message('42')
  ws.message('{}')
  ws.message('{"type":"pong"}')
  ws.message('{"type":"heartbeat"}')
  assert.deepEqual(events, [{ type: 'heartbeat' }])
  assert.deepEqual(states, ['connecting', 'connected'])
  stop()
  assert.equal(ws.closes.length, 1)
})

test('a disconnected socket reconnects and retired handlers cannot affect the new socket', async t => {
  const Socket = setup(t)
  const states = []
  const stop = connectLive(state => states.push(state), () => {}, 'ws://localhost/test')
  t.after(stop)
  await delay(10)
  const first = Socket.instances[0]
  first.open()
  const oldClose = first.onclose
  first.disconnect()
  await delay(1050)
  assert.equal(Socket.instances.length, 2)
  const second = Socket.instances[1]
  second.open()
  oldClose()
  assert.deepEqual(states, ['connecting', 'connected', 'disconnected', 'connecting', 'connected'])
})
