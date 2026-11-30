import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In dev, /api and the live WebSocket are proxied to the FastAPI backend.
const target = process.env.VITE_BACKEND || 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': { target, changeOrigin: true, ws: true, rewrite: (p) => p.replace(/^\/api/, '') },
    },
  },
})
