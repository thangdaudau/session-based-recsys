import { defineConfig, devices } from '@playwright/test'

// Đặt E2E_BASE_URL để thử một bản đang chạy sẵn, ví dụ bản Docker Compose
const runningUrl = process.env.E2E_BASE_URL

export default defineConfig({
  testDir: './tests/e2e',
  testMatch: '*.e2e.ts',
  outputDir: './node_modules/.tmp/playwright',
  use: { baseURL: runningUrl ?? 'http://localhost:5173', ...devices['Desktop Chrome'], screenshot: 'only-on-failure' },
  ...(runningUrl === undefined && {
    webServer: [
      {
        command:
          'uv run uvicorn demo_realbased.backend.main:app --app-dir src --port 8000',
        cwd: '../../..',
        url: 'http://localhost:8000/api/health',
        timeout: 120_000,
        reuseExistingServer: true,
      },
      { command: 'npm run dev -- --strictPort', url: 'http://localhost:5173', reuseExistingServer: true },
    ],
  }),
})
