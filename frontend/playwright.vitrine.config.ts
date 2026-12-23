import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { defineConfig, devices } from '@playwright/test';

// A vitrine no navegador, com o Python de verdade e um banco novo a cada rodada. Os prints vão para design/prints-vitrine.
const python = process.platform === 'win32' ? '.venv\\Scripts\\python' : '.venv/bin/python';
const banco = join(tmpdir(), `vitrine-${process.pid}.db`);

export default defineConfig({
  testDir: 'e2e-vitrine',
  outputDir: 'test-results/e2e-vitrine',
  workers: 2,
  timeout: 40_000,
  use: { ...devices['Desktop Chrome'], contextOptions: { reducedMotion: 'reduce' }, baseURL: 'http://127.0.0.1:5182', trace: 'retain-on-failure' },
  webServer: [
    {
      command: `${python} -m uvicorn exemplo.servidor:app --port 8018 --log-level warning`,
      cwd: '../backend',
      url: 'http://127.0.0.1:8018/engine/shell',
      env: { NUCLEO_EXEMPLO_DB: banco },
      reuseExistingServer: false,
    },
    {
      command: 'npx vite --port 5182',
      url: 'http://127.0.0.1:5182',
      env: { NUCLEO_BACKEND: 'http://127.0.0.1:8018', NUCLEO_CACHE_DO_VITE: 'node_modules/.vite-vitrine' },
      reuseExistingServer: false,
    },
  ],
});
