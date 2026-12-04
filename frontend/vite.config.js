import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode, command }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const target = env.BACKEND_PROXY_TARGET || 'http://127.0.0.1:8000'
  const devSocket = new URL('/ws/alerts', target)
  devSocket.protocol = devSocket.protocol === 'https:' ? 'wss:' : 'ws:'
  return {
    plugins: [react(), tailwindcss()],
    define: { __SENTINEL_DEV_WS_URL__: JSON.stringify(command === 'serve' ? devSocket.href : '') },
    server: { port: 5173, strictPort: true, proxy: {
      '/api': { target, changeOrigin: true },
    } },
    build: { rollupOptions: { output: { manualChunks: {
      charts: ['recharts'],
      react: ['react', 'react-dom', 'react-router-dom'],
    } } } },
  }
})
