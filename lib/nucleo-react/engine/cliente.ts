// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Cliente do engine: toda TAction vira POST /engine?class=X&method=Y.
import type { Acao, Casca, Resposta } from './contrato.ts';
import { usarRotas } from './endereco.ts';
import { _t } from '../util/idioma.ts';

export interface DadosDoForm { name: string; data: Record<string, unknown> }

/** Falha de transporte (rede, proxy, versão). Erro de negócio chega como comando ou em `errors`. */
export class ErroDeEngine extends Error {}

const VERSAO = 1;
let codigoCsrf: string | undefined;
const cabecalhos = () => ({ 'X-Requested-With': 'nucleo', ...(codigoCsrf && { 'X-CSRF-Token': codigoCsrf }) });
interface Opcoes { buscar?: typeof fetch; sinal?: AbortSignal; doEndereco?: boolean }

async function pedir(url: string, op: RequestInit, buscar: typeof fetch): Promise<{ corpo: unknown; status: number }> {
  let r: Response;
  try {
    r = await buscar(url, { credentials: 'same-origin', ...op });
  } catch (e) {
    if (op.signal?.aborted) throw e;
    throw new ErroDeEngine(_t('Sem conexão com o servidor. Confira a internet e tente de novo.'));
  }
  try {
    return { corpo: await r.json(), status: r.status };
  } catch (e) {
    if (op.signal?.aborted) throw e;
    throw new ErroDeEngine(_t('O servidor respondeu de um jeito inesperado (código ^1). Tente de novo em instantes.', r.status));
  }
}

export async function chamarEngine(acao: Acao, form: DadosDoForm | null, { buscar = fetch, sinal, doEndereco }: Opcoes = {}): Promise<Resposta> {
  const query = new URLSearchParams({ class: acao.class ?? '' });
  if (acao.method) query.set('method', acao.method);
  if (acao.static) query.set('static', '1');

  return lerEnvelope(await pedir(`/engine?${query}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...cabecalhos() },
    body: JSON.stringify({ params: acao.params ?? {}, form, ...(doEndereco && { from_url: true }) }),
    signal: sinal,
  }, buscar));
}

/** Manda um arquivo. O servidor guarda e devolve em `data` o nome e um código, nunca um caminho. */
export async function enviarArquivo(servico: Acao, nome: string, arquivo: File, buscar: typeof fetch = fetch): Promise<Resposta> {
  const corpo = new FormData();
  corpo.set('name', nome);
  corpo.set('params', JSON.stringify(servico.params ?? {}));
  corpo.set('file', arquivo);
  const query = new URLSearchParams({ class: servico.class ?? '' });
  return lerEnvelope(await pedir(`/engine/upload?${query}`, { method: 'POST', headers: cabecalhos(), body: corpo }, buscar));
}

function lerEnvelope({ corpo, status }: { corpo: unknown; status: number }): Resposta {
  const r = corpo as Partial<Resposta> | null;
  if (typeof r?.version !== 'number') throw new ErroDeEngine(_t('O servidor respondeu sem o envelope esperado (código ^1).', status));
  if (r.version !== VERSAO) throw new ErroDeEngine(_t('O servidor usa outra versão do contrato. Recarregue a página.'));
  if (r.csrf_token) codigoCsrf = r.csrf_token;
  const comandos = r.commands ?? [];
  if (status >= 500 && r.request_id) {
    for (const c of comandos) if (c.command === 'message') c.text += `\n\n${_t('Código do erro: ^1', r.request_id)}`;
  }
  return { version: r.version, request_id: r.request_id, page: r.page ?? null, commands: comandos, errors: r.errors ?? null, data: r.data };
}

export async function buscarCasca(buscar: typeof fetch = fetch): Promise<Casca> {
  const { corpo, status } = await pedir('/engine/shell', { headers: { 'X-Requested-With': 'nucleo' } }, buscar);
  if (status !== 200) throw new ErroDeEngine(_t('Não deu para carregar o menu (código ^1).', status));
  const casca = corpo as Casca;
  codigoCsrf = casca.csrf_token;
  usarRotas(casca.routes);
  return casca;
}
