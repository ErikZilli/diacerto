import type { Acao, Rotas } from './contrato.ts';

/** Métodos que só abrem a tela: valem a mesma rota. */
const PADRAO = ['', 'on_reload', 'on_show'];
let rotas: Rotas = {};
export const usarRotas = (novas: Rotas | undefined) => { rotas = novas ?? {}; };

/** A mesma regra do AdiantiRouteTranslator, no servidor. */
function rotaDe(classe: string, metodo: string): string | undefined {
  const daClasse = Object.entries(rotas).filter(([, a]) => a.class === classe);
  const achar = (serve: (m: string) => boolean) => daClasse.find(([, a]) => serve(a.method ?? ''))?.[0];
  return achar((m) => m === metodo) ?? (PADRAO.includes(metodo) ? achar((m) => PADRAO.includes(m)) : undefined);
}

/** Endereço que reabre a tela: /?class=X&method=Y&id=1, ou /rota?id=1. Só parâmetros simples entram. */
export function urlDaAcao(acao: Acao): string {
  const rota = rotaDe(acao.class ?? '', acao.method ?? '');
  const q = new URLSearchParams(rota ? {} : { class: acao.class ?? '' });
  if (acao.method && !rota) q.set('method', acao.method);
  for (const [k, v] of Object.entries(acao.params ?? {})) {
    if (['class', 'method', 'static'].includes(k)) continue;
    if (['string', 'number', 'boolean'].includes(typeof v)) q.set(k, String(v));
  }
  const resto = String(q);
  return rota ? `/${rota}${resto && `?${resto}`}` : `/?${resto}`;
}

export function acaoDaUrl(busca: string, caminho = '/'): Acao | null {
  const { class: classe, method, static: _, ...params } = Object.fromEntries(new URLSearchParams(busca));
  const nome = caminho.slice(1);
  if (Object.hasOwn(rotas, nome)) return { ...rotas[nome]!, params };
  if (!classe) return null;
  return { class: classe, ...(method && { method }), params };
}
