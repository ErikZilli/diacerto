import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { App } from '../../lib/nucleo-react/App.tsx';
import type { Casca, Comando, Erros, Filho, No, Resposta } from '../../lib/nucleo-react/engine/contrato.ts';

export const no = (type: string, props: Record<string, unknown> = {}, children?: Filho[]): No => ({ type, props, children });
export const pagina = (children: Filho[], extra: Partial<Resposta['page'] & object> = {}): Resposta => ({
  version: 1, commands: [], errors: null, page: { class: 'Tela', title: 'Tela', tree: no('TPage', {}, children), ...extra },
});
export const soComandos = (...commands: Comando[]): Resposta => ({ version: 1, page: null, commands, errors: null });
export const comErros = (errors: Erros): Resposta => ({ version: 1, page: null, commands: [], errors });

export const casca: Casca = {
  app: { name: 'Diacerto' },
  company: { name: 'Estúdio Fôlego', subtitle: 'Pilates' },
  home: { class: 'Tela' },
  menu: [
    { label: 'Visão geral', icon: 'fas:sliders', items: [{ label: 'Início', action: { class: 'Tela' } }] },
    { label: 'Cadastros', icon: 'fas:folder-open', items: [
      { label: 'Assinantes', action: { class: 'AssinanteList' }, related: ['AssinanteForm'] },
      { label: 'Faturas e cobrança', action: { class: 'FaturaList' } },
    ] },
  ],
  user: { name: 'Renata Sales', email: 'renata@exemplo.com.br' },
  footer: { left: 'Estúdio Fôlego', right: 'Demonstração', items: [no('TActionLink', { value: 'Manuais', action: { class: 'WikiList' } })] },
};

export interface Pedido { class: string | null; method: string | null; static: string | null; corpo: { params: Record<string, unknown>; form: null | { name: string; data: Record<string, unknown> }; from_url?: boolean } }

/** Sobe o app inteiro com um servidor que responde na ordem dada (a última resposta se repete). */
export function abrir(...respostas: (Resposta | Promise<Resposta> | (() => Promise<Resposta>))[]) {
  const pedidos: Pedido[] = [];
  const envios: { url: string; corpo: FormData }[] = [];
  const buscar = (async (url: string, op?: RequestInit) => {
    if (url === '/engine/shell') return new Response(JSON.stringify(casca));
    const q = new URL(url, 'http://x').searchParams;
    if (op!.body instanceof FormData) envios.push({ url, corpo: op!.body });
    else pedidos.push({ class: q.get('class'), method: q.get('method'), static: q.get('static'), corpo: JSON.parse(op!.body as string) });
    const proxima = respostas.length > 1 ? respostas.shift()! : respostas[0]!;
    const r = await (typeof proxima === 'function' ? proxima() : proxima);
    return new Response(JSON.stringify(r));
  }) as unknown as typeof fetch;
  history.replaceState(null, '', '/');
  const tela = render(<App buscar={buscar} />);
  return { pedidos, envios, usuario: userEvent.setup(), ...tela };
}
