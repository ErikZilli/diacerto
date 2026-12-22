// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Cliente do engine: toda TAction vira POST /engine?class=X&method=Y.
import type { Acao, Casca, Resposta } from './contrato.ts';

export interface DadosDoForm { name: string; data: Record<string, unknown> }

/** Falha de transporte (rede, proxy, versão). Erro de negócio chega como comando ou em `errors`. */
export class ErroDeEngine extends Error {}

const VERSAO = 1;
interface Opcoes { buscar?: typeof fetch; sinal?: AbortSignal; doEndereco?: boolean }

async function pedir(url: string, op: RequestInit, buscar: typeof fetch): Promise<{ corpo: unknown; status: number }> {
  let r: Response;
  try {
    r = await buscar(url, { credentials: 'same-origin', ...op });
  } catch (e) {
    if (op.signal?.aborted) throw e;
    throw new ErroDeEngine('Sem conexão com o servidor. Confira a internet e tente de novo.');
  }
  try {
    return { corpo: await r.json(), status: r.status };
  } catch (e) {
    if (op.signal?.aborted) throw e;
    throw new ErroDeEngine(`O servidor respondeu de um jeito inesperado (código ${r.status}). Tente de novo em instantes.`);
  }
}

export async function chamarEngine(acao: Acao, form: DadosDoForm | null, { buscar = fetch, sinal, doEndereco }: Opcoes = {}): Promise<Resposta> {
  const query = new URLSearchParams({ class: acao.class ?? '' });
  if (acao.method) query.set('method', acao.method);
  if (acao.static) query.set('static', '1');

  const { corpo, status } = await pedir(`/engine?${query}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'nucleo' },
    body: JSON.stringify({ params: acao.params ?? {}, form, ...(doEndereco && { from_url: true }) }),
    signal: sinal,
  }, buscar);

  const r = corpo as Partial<Resposta> | null;
  if (typeof r?.version !== 'number') throw new ErroDeEngine(`O servidor respondeu sem o envelope esperado (código ${status}).`);
  if (r.version !== VERSAO) throw new ErroDeEngine('O servidor usa outra versão do contrato. Recarregue a página.');
  const comandos = r.commands ?? [];
  if (status >= 500 && r.request_id) {
    for (const c of comandos) if (c.command === 'message') c.text += `\n\nCódigo do erro: ${r.request_id}`;
  }
  return { version: r.version, request_id: r.request_id, page: r.page ?? null, commands: comandos, errors: r.errors ?? null };
}

export async function buscarCasca(buscar: typeof fetch = fetch): Promise<Casca> {
  const { corpo, status } = await pedir('/engine/shell', { headers: { 'X-Requested-With': 'nucleo' } }, buscar);
  if (status !== 200) throw new ErroDeEngine(`Não deu para carregar o menu (código ${status}).`);
  return corpo as Casca;
}
