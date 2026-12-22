import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';
import { engineFalso } from './mock/plugin.ts';

// Com NUCLEO_BACKEND=http://127.0.0.1:8000 o /engine vai para o Python. Sem ela, responde o servidor falso.
const backend = process.env.NUCLEO_BACKEND;

export default defineConfig({
  plugins: [react(), ...(backend ? [] : [engineFalso()])],
  server: { host: '127.0.0.1', port: 5180, strictPort: true, proxy: backend ? { '/engine': backend } : undefined },
  test: { environment: 'jsdom', include: ['testes/**/*.test.{ts,tsx}'], setupFiles: ['testes/preparo.ts'] },
});
