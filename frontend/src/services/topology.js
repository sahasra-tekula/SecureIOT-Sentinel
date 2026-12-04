export function topologyTone(device) {
  if (device.activity_status !== 'ONLINE') return 'offline'
  if (['SUSPICIOUS', 'ABNORMAL'].includes(device.latest_classification)) return 'suspicious'
  if (device.authorization !== 'TRUSTED' || device.latest_classification === 'UNAUTHORIZED') return 'unauthorized'
  return 'trusted'
}

export function deviceKindLabel(device) {
  return device.device_kind === 'PHYSICAL' ? 'Physical ESP32' : device.device_kind === 'SIMULATED' ? 'Simulated device' : 'Origin unverified'
}
