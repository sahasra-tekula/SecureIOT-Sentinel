import { api } from './api.js'

export function browserPayload(session, mode) {
  return { device_id: session.device_id, mac_address: session.mac_address, ip_address: session.ip_address,
    timestamp: new Date().toISOString(), communication_mode: mode, source: 'CONTROLLED_TEST' }
}

export function startBrowserHeartbeats(session, { mode = 'NORMAL', onResult, onError, post = api.post.bind(api) }) {
  let currentMode = mode, stopped = false, sending = false, timer
  async function tick() {
    if (stopped || sending) return
    sending = true
    const began = Date.now()
    try {
      const response = await post('/device/heartbeat', browserPayload(session, currentMode), {
        headers: { 'X-Simulation-Token': session.client_token }, timeout: 10000,
      })
      if (!stopped) onResult?.(response.data)
    } catch (error) {
      if (!stopped) onError?.(error)
      if (error?.response?.status === 401 || error?.response?.status === 403) stopped = true
    } finally {
      sending = false
      if (!stopped) timer = setTimeout(tick, Math.max(0, (currentMode === 'BURST' ? 200 : 5000) - (Date.now() - began)))
    }
  }
  timer = setTimeout(tick, 0)
  return {
    stop() { stopped = true; clearTimeout(timer) },
    setMode(next) {
      if (!['NORMAL', 'BURST'].includes(next)) throw new Error('Unsupported simulation mode')
      currentMode = next; clearTimeout(timer)
      if (!stopped && !sending) timer = setTimeout(tick, 0)
    },
  }
}
