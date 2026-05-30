import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,      // obligatoire pour Docker
    port: 5173,
    proxy: {
      // Proxy API vers FastAPI backend
      '/api': {
        target: 'http://backend:8000',
        changeOrigin: true,
      },
    },
  },
})