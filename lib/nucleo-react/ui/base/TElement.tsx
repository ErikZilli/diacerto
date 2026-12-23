// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Elemento genérico. Só passa tag e atributo das listas abaixo: o resto é descartado.
import { createElement, type MouseEvent, type ReactNode } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { estiloDoHtml } from '../../util/estilo.ts';
import { urlDeImagem, urlSegura } from '../../util/url.ts';
import { Filhos } from '../Desenho.tsx';
import { useBalao, type Popover } from './balao.tsx';

const TAGS = new Set(('a abbr b blockquote br caption code dd div dl dt em figcaption figure h1 h2 h3 h4 h5 h6 hr i img li mark ol p pre s '
  + 'section small span strong sub sup table tbody td tfoot th thead tr u ul').split(' '));
const VAZIAS = new Set(['br', 'hr', 'img']);
const ATRIBUTOS: Record<string, string> = {
  class: 'className', title: 'title', href: 'href', src: 'src', alt: 'alt', role: 'role', colspan: 'colSpan', rowspan: 'rowSpan',
};

function limpar(atributos: Record<string, unknown>): Record<string, unknown> {
  const saida: Record<string, unknown> = {};
  for (const [nome, valor] of Object.entries(atributos)) {
    const n = nome.toLowerCase();
    if (valor === null || valor === undefined || typeof valor === 'object') continue;
    if (n === 'href' || n === 'src') {
      const url = (n === 'src' ? urlDeImagem : urlSegura)(String(valor));
      if (url) saida[n] = url;
    } else if (ATRIBUTOS[n]) saida[ATRIBUTOS[n]] = valor;
    else if (n === 'style') saida.style = Object.fromEntries(estiloDoHtml(valor).map(([k, v]) => [k.replace(/-(\w)/g, (_, l: string) => l.toUpperCase()), v]));
    else if (/^(aria|data)-[\w-]+$/.test(n)) saida[n] = valor;
  }
  return saida;
}

/** Recebe foco para o balão também abrir no toque e no teclado. */
function ComBalao({ popover, tag, atributos, children }: { popover: Popover; tag: string; atributos: Record<string, unknown>; children: ReactNode }) {
  const { prender, balao } = useBalao();
  return <>{createElement(tag, { tabIndex: 0, ...atributos, ...prender(popover) }, children)}{balao}</>;
}

export function TElement({ no }: { no: No }) {
  const { executar } = useMotor();
  const pedida = String(no.props?.tag ?? 'div').toLowerCase();
  const tag = TAGS.has(pedida) ? pedida : 'span';
  const atributos = limpar((no.props?.attributes ?? {}) as Record<string, unknown>);
  const acao = no.props?.action as Acao | undefined;
  if (VAZIAS.has(tag)) return createElement(tag, { ...atributos, id: no.id });
  if (acao) {
    return (
      <button type="button" id={no.id} {...atributos} className={`botao-texto ${atributos.className ?? ''}`} disabled={acao.disabled}
        onClick={(e: MouseEvent) => { e.stopPropagation(); void executar(acao); }}>
        <Filhos nos={no.children} />
      </button>
    );
  }
  if (tag === 'a' && /^(https?:)?\/\//i.test(String(atributos.href ?? '').trim())) {
    Object.assign(atributos, { target: '_blank', rel: 'noopener noreferrer' }); // o outro site não sabe de onde a pessoa veio
  }
  const popover = no.props?.popover as Popover | undefined;
  if (popover) return <ComBalao popover={popover} tag={tag} atributos={{ ...atributos, id: no.id }}><Filhos nos={no.children} /></ComBalao>;
  return createElement(tag, { ...atributos, id: no.id }, <Filhos nos={no.children} />);
}
