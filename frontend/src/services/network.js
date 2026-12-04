export function socketUrl(explicit, development, page) {
  if (explicit) return explicit
  if (development) {
    const url = new URL(development)
    if (['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname) &&
        !['127.0.0.1', 'localhost', '[::1]'].includes(page.hostname)) url.hostname = page.hostname
    return url.href
  }
  return `${page.protocol === 'https:' ? 'wss:' : 'ws:'}//${page.host}/ws/alerts`
}
