import { randomBytes } from 'node:crypto';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { defineConfig, devices } from '@playwright/test';

// As telas de Comunicação no navegador, com o Python de verdade, bancos novos e senha nova a cada rodada.
// Os prints vão para design/prints-comunicacao.
const python = process.platform === 'win32' ? '.venv\\Scripts\\python' : '.venv/bin/python';
// cada processo do Playwright lê este arquivo: o primeiro cria, os outros herdam
process.env.APP_E2E_PASTA ??= mkdtempSync(join(tmpdir(), 'diacerto-comunicacao-'));
process.env.APP_E2E_SENHA ??= `Aa#${randomBytes(12).toString('hex')}`;
const web = join(process.env.APP_E2E_PASTA, 'web');

export default defineConfig({
  testDir: 'e2e-comunicacao',
  outputDir: 'test-results/comunicacao', // o de outra configuração, rodando junto, não apaga
  workers: 1,
  timeout: 45_000,
  use: { ...devices['Desktop Chrome'], contextOptions: { reducedMotion: 'reduce' }, actionTimeout: 10_000, baseURL: 'http://localhost:5184', trace: 'retain-on-failure' },
  webServer: [
    {
      command: `${python} -m uvicorn tests.servidor_comunicacao:app --port 8021 --log-level warning`,
      cwd: '../backend',
      url: 'http://127.0.0.1:8021/engine/shell',
      reuseExistingServer: false,
    },
    {
      // compilado e em pasta própria: não disputa com um `npm run dev` aberto
      command: `npx vite build --outDir "${web}" --emptyOutDir --logLevel warn && npx vite preview --outDir "${web}" --port 5184 --strictPort`,
      url: 'http://localhost:5184',
      env: { NUCLEO_BACKEND: 'http://127.0.0.1:8021', NUCLEO_CACHE_DO_VITE: 'node_modules/.vite-comunicacao' },
      reuseExistingServer: false,
    },
  ],
});
