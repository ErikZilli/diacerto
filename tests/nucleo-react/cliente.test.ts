import { describe, expect, it, vi } from 'vitest';
import { buscarCasca, chamarEngine, enviarArquivo, ErroDeEngine } from '../../lib/nucleo-react/engine/cliente.ts';

const json = (corpo: unknown, status = 200) =>
  new Response(JSON.stringify(corpo), { status, headers: { 'Content-Type': 'application/json' } });
const vazio = { version: 1, page: null, commands: [], errors: null };

describe('cliente do engine', () => {
  it('manda classe e método na query e o resto no corpo', async () => {
    const buscar = vi.fn(async (_url: string, _op?: RequestInit) => json(vazio));
    await chamarEngine(
      { class: 'AssinanteForm', method: 'on_save', params: { id: 1 }, static: true },
      { name: 'f', data: { nome: 'Ana' } },
      { buscar: buscar as unknown as typeof fetch },
    );
    const [url, op] = buscar.mock.calls[0]!;
    expect(url).toBe('/engine?class=AssinanteForm&method=on_save&static=1');
    expect(op).toMatchObject({ method: 'POST', credentials: 'same-origin' });
    expect(op!.headers).toMatchObject({ 'X-Requested-With': 'nucleo', 'Content-Type': 'application/json' });
    expect(JSON.parse(op!.body as string)).toEqual({ params: { id: 1 }, form: { name: 'f', data: { nome: 'Ana' } } });
  });
  it('devolve em X-CSRF-Token o último código recebido, também no envio de arquivo', async () => {
    const vistos: unknown[] = [];
    const respostas = [json({ ...vazio, csrf_token: 'novo' }), json(vazio), json(vazio), json({ csrf_token: 'da casca' }), json(vazio), json({}), json(vazio)];
    const buscar = (async (_url: string, op?: RequestInit) => {
      vistos.push((op!.headers as Record<string, string>)['X-CSRF-Token']);
      return respostas.shift()!;
    }) as unknown as typeof fetch;
    await chamarEngine({ class: 'Login' }, null, { buscar });
    await chamarEngine({ class: 'X' }, null, { buscar });
    await enviarArquivo({ class: 'X' }, 'foto', new File(['x'], 'a.png'), buscar);
    await buscarCasca(buscar);
    await chamarEngine({ class: 'X' }, null, { buscar });
    await buscarCasca(buscar); // sem login: esquece o código
    await chamarEngine({ class: 'X' }, null, { buscar });
    expect(vistos).toEqual([undefined, 'novo', 'novo', undefined, 'da casca', undefined, undefined]);
  });
  it('lê o envelope mesmo com status de erro', async () => {
    const r = await chamarEngine({ class: 'X' }, null, {
      buscar: async () => json({ ...vazio, commands: [{ command: 'message', kind: 'error', text: 'Sem permissão' }] }, 403),
    });
    expect(r.commands).toHaveLength(1);
  });
  it('erro 500 mostra o request_id na mensagem', async () => {
    const corpo = { ...vazio, request_id: '9f2c', commands: [{ command: 'message', kind: 'error', text: 'Falha' }] };
    const r500 = await chamarEngine({ class: 'X' }, null, { buscar: async () => json(corpo, 500) });
    expect(r500.commands[0]).toMatchObject({ text: 'Falha\n\nCódigo do erro: 9f2c' });
    const r200 = await chamarEngine({ class: 'X' }, null, { buscar: async () => json(corpo) });
    expect(r200.commands[0]).toMatchObject({ text: 'Falha' });
  });
  it('rede caída e resposta estranha viram ErroDeEngine com texto claro', async () => {
    await expect(chamarEngine({ class: 'X' }, null, { buscar: async () => { throw new TypeError('x'); } }))
      .rejects.toThrow(ErroDeEngine);
    await expect(chamarEngine({ class: 'X' }, null, { buscar: async () => new Response('<h1>502</h1>', { status: 502 }) }))
      .rejects.toThrow(/502/);
    await expect(chamarEngine({ class: 'X' }, null, { buscar: async () => json({ ...vazio, version: 2 }) }))
      .rejects.toThrow(/versão/);
  });
});
