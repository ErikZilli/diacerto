import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: 'e2e',
  workers: 1, // o servidor falso guarda os dados na memória
  use: { ...devices['Desktop Chrome'], baseURL: 'http://127.0.0.1:5181', trace: 'retain-on-failure' },
  webServer: { command: 'npx vite --port 5181', url: 'http://127.0.0.1:5181', reuseExistingServer: false },
});
