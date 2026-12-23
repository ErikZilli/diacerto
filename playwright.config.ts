import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: 'tests/navegador/nucleo',
  outputDir: 'test-results/e2e',
  workers: 2, // só arquivos em paralelo: o servidor falso guarda os dados na memória e cada arquivo usa telas próprias
  timeout: 15_000,
  use: { ...devices['Desktop Chrome'], contextOptions: { reducedMotion: 'reduce' }, baseURL: 'http://127.0.0.1:5181', trace: 'retain-on-failure' },
  webServer: { command: 'npx vite --port 5181', url: 'http://127.0.0.1:5181', env: { NUCLEO_CACHE_DO_VITE: 'node_modules/.vite-e2e' }, reuseExistingServer: false },
});
