import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';
import { engineFalso } from './exemplos/servidor-falso/plugin.ts';

// Com NUCLEO_BACKEND=http://127.0.0.1:8000 o /engine vai para o Python. Sem ela, responde o servidor falso.
const backend = process.env.NUCLEO_BACKEND;

export default defineConfig({
  // cada roteiro do navegador usa a sua: dois servidores do Vite não podem dividir a pasta de cache
  cacheDir: process.env.NUCLEO_CACHE_DO_VITE || undefined,
  plugins: [react(), ...(backend ? [] : [engineFalso()])],
  // a raiz tem mockups e demonstrações com .html próprio: sem isto o Vite procuraria dependências neles
  optimizeDeps: { entries: ['index.html'] },
  server: {
    host: '127.0.0.1', port: 5180, strictPort: true, proxy: backend ? { '/engine': backend } : undefined,
    // a raiz também tem os bancos, os anexos e a chave da demonstração: só sai pelo endereço o que é da tela
    fs: { strict: true, allow: ['index.html', 'lib/nucleo-react', 'public', 'node_modules'] },
    watch: { ignored: ['**/.venv/**', '**/.demo-template*/**', '**/app/**', '**/lib/nucleo/**', '**/files/**', '**/tmp/**', '**/design/**'] },
  },
  // primeiros navegadores com light-dark(): sem isto o CSS sai traduzido, e o menu perde o modo próprio
  build: { cssTarget: ['chrome123', 'edge123', 'firefox120', 'safari17.5'] },
  test: { environment: 'jsdom', include: ['tests/nucleo-react/**/*.test.{ts,tsx}'], setupFiles: ['tests/nucleo-react/preparo.ts'] },
});
