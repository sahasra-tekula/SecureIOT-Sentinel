import { socketUrl } from './network.js'

function liveUrl() {
  return socketUrl(import.meta.env?.VITE_WS_URL,
    typeof __SENTINEL_DEV_WS_URL__ !== 'undefined' ? __SENTINEL_DEV_WS_URL__ : '', location)
}

export function connectLive(onState, onEvent, url = liveUrl()) {
  let socket, reconnectTimer, pingTimer, stopped = false, attempt = 0

  function retire(ws) {
    if (!ws) return
    ws.onmessage = ws.onclose = ws.onerror = null
    // Let an in-flight handshake finish before closing it. Aborting CONNECTING
    // creates browser/proxy errors during development remounts and navigation.
    if (ws.readyState === WebSocket.CONNECTING) ws.onopen = () => ws.close(1000, 'View closed')
    else {
      ws.onopen = null
      if (ws.readyState === WebSocket.OPEN) ws.close(1000, 'View closed')
    }
  }

  function connect() {
    if (stopped) return
    onState('connecting')
    const ws = new WebSocket(url)
    socket = ws
    ws.onopen = () => {
      if (stopped || socket !== ws) { retire(ws); return }
      attempt = 0
      onState('connected')
      pingTimer = setInterval(() => { if (ws.readyState === WebSocket.OPEN) ws.send('ping') }, 20000)
    }
    ws.onmessage = ({ data }) => {
      if (stopped || socket !== ws) return
      let event
      try { event = JSON.parse(data) } catch { return }
      if (!event || typeof event !== 'object' || typeof event.type !== 'string') return
      if (event.type !== 'pong') onEvent(event)
    }
    // Browser WebSockets emit close after error; close owns the single retry.
    ws.onerror = () => {}
    ws.onclose = () => {
      if (stopped || socket !== ws) return
      clearInterval(pingTimer)
      socket = null
      onState('disconnected')
      if (!stopped) reconnectTimer = setTimeout(connect, Math.min(1000 * 2 ** attempt++, 15000))
    }
  }

  // StrictMode performs setup/cleanup/setup synchronously in development.
  // Scheduling construction lets the discarded setup cancel before opening.
  reconnectTimer = setTimeout(connect, 0)
  return () => {
    stopped = true
    clearTimeout(reconnectTimer)
    clearInterval(pingTimer)
    retire(socket)
    socket = null
  }
}

