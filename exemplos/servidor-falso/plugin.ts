import type { ServerResponse } from 'node:http';
import type { Connect, Plugin } from 'vite';
import { criarServidorFalso } from './servidor.ts';

async function lerCorpo(req: Connect.IncomingMessage): Promise<Buffer<ArrayBuffer>> {
  const partes: Buffer[] = [];
  for await (const p of req) partes.push(p as Buffer);
  return Buffer.concat(partes);
}

/** Responde /engine no próprio Vite, sem precisar do Python. Os dados ficam na memória e voltam ao início quando ele reinicia. */
export function engineFalso(): Plugin {
  const servidor = criarServidorFalso();
  const tratar = async (req: Connect.IncomingMessage, res: ServerResponse) => {
    const url = new URL(req.originalUrl ?? '/', 'http://x');
    const bruto = await lerCorpo(req);
    const { status, corpo } = url.pathname === '/engine/upload' && req.method === 'POST'
      ? servidor.receberArquivo(req.headers, await new Response(bruto, { headers: { 'Content-Type': req.headers['content-type'] ?? '' } }).formData())
      : servidor.atender(req.method ?? 'GET', url, req.headers, bruto.toString('utf8'));
    res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }).end(JSON.stringify(corpo));
  };
  const instalar = (m: Connect.Server) => m.use('/engine', (req, res, erro) => { tratar(req, res).catch(erro); });
  return {
    name: 'engine-falso',
    configureServer: (s) => { instalar(s.middlewares); },
    configurePreviewServer: (s) => { instalar(s.middlewares); },
  };
}
