import { randomBytes } from 'node:crypto';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { defineConfig, devices } from '@playwright/test';

// As telas do template no navegador, com o Python de verdade, bancos novos e senha nova a cada rodada.
// Os prints vão para design/prints-app.
const python = process.platform === 'win32' ? '.venv\\Scripts\\python' : '.venv/bin/python';
// cada processo do Playwright lê este arquivo: o primeiro cria, os outros herdam
process.env.APP_E2E_PASTA ??= mkdtempSync(join(tmpdir(), 'diacerto-e2e-'));
process.env.APP_E2E_SENHA ??= `Aa#${randomBytes(12).toString('hex')}`;
const web = join(process.env.APP_E2E_PASTA, 'web');

export default defineConfig({
  testDir: 'e2e-app',
  outputDir: 'test-results/app', // o de outra configuração, rodando junto, não apaga
  workers: 1,
  timeout: 90_000,
  use: { ...devices['Desktop Chrome'], contextOptions: { reducedMotion: 'reduce' }, baseURL: 'http://localhost:5183', trace: 'retain-on-failure' },
  webServer: [
    {
      command: `${python} -m uvicorn tests.servidor_app:app --port 8020 --log-level warning`,
      cwd: '../backend',
      url: 'http://127.0.0.1:8020/engine/shell',
      reuseExistingServer: false,
    },
    {
      // compilado e em pasta própria: não disputa com um `npm run dev` aberto
      command: `npx vite build --outDir "${web}" --emptyOutDir --logLevel warn && npx vite preview --outDir "${web}" --port 5183 --strictPort`,
      url: 'http://localhost:5183',
      env: { NUCLEO_BACKEND: 'http://127.0.0.1:8020', NUCLEO_CACHE_DO_VITE: 'node_modules/.vite-app' },
      reuseExistingServer: false,
    },
  ],
});
