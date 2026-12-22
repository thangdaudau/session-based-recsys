import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

const BACKEND_URL = 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': BACKEND_URL },
    // WSL không phát sự kiện thay đổi file trên ổ đĩa Windows
    watch: { usePolling: true, interval: 500 },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test-setup.ts',
  },
})
