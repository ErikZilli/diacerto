import type { Acao } from './contrato.ts';

/** Endereço que reabre a tela: /?class=X&method=Y&id=1. Só parâmetros simples entram. */
export function urlDaAcao(acao: Acao): string {
  const q = new URLSearchParams({ class: acao.class ?? '' });
  if (acao.method) q.set('method', acao.method);
  for (const [k, v] of Object.entries(acao.params ?? {})) {
    if (['class', 'method', 'static'].includes(k)) continue;
    if (['string', 'number', 'boolean'].includes(typeof v)) q.set(k, String(v));
  }
  return `/?${q}`;
}

export function acaoDaUrl(busca: string): Acao | null {
  const { class: classe, method, static: _, ...params } = Object.fromEntries(new URLSearchParams(busca));
  if (!classe) return null;
  return { class: classe, ...(method && { method }), params };
}
