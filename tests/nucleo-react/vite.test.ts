// @vitest-environment node
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import type { AddressInfo } from 'node:net';
import { createServer } from 'vite';
import { expect, it } from 'vitest';

it('o servidor de desenvolvimento entrega a tela, e não os bancos nem as chaves que estão na raiz', async () => {
  const pasta = `tmp/teste-vite-${process.pid}`;
  const alvos = ['x.db', 'seed.txt', 'pagina.html', 'modulo.ts'];
  mkdirSync(pasta, { recursive: true });
  for (const nome of alvos) writeFileSync(`${pasta}/${nome}`, '"segredo-de-teste"');
  const vite = await createServer({ logLevel: 'silent', cacheDir: `${pasta}/cache`, server: { port: 0, strictPort: false, watch: null }, optimizeDeps: { noDiscovery: true } });
  try {
    await vite.listen();
    const base = `http://127.0.0.1:${(vite.httpServer!.address() as AddressInfo).port}`;
    const pedir = async (url: string) => { const r = await fetch(base + url); return { situacao: r.status, texto: await r.text() }; };
    expect((await pedir('/')).texto).toContain('/lib/nucleo-react/main.tsx');
    expect((await pedir('/lib/nucleo-react/main.tsx')).situacao).toBe(200);
    const raiz = process.cwd().replaceAll('\\', '/');
    for (const nome of alvos) {
      for (const url of [`/${pasta}/${nome}`, `/${pasta}/${nome}?raw`, `/${pasta}/${nome}?url&inline`, `/@fs/${raiz}/${pasta}/${nome}`]) {
        expect((await pedir(url)).texto, url).not.toContain('segredo-de-teste');
      }
    }
    for (const url of ['/partida.py', '/app/config/application.toml', '/rodar-template.ps1']) expect((await pedir(url)).situacao, url).toBe(403);
  } finally {
    await vite.close();
    rmSync(pasta, { recursive: true, force: true });
  }
}, 60_000);
