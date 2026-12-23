// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TExpander, TFrame, TPanel, TScroll, TTable, TTableRow, TTableCell e TPageFrame.
import type { CSSProperties } from 'react';
import type { Filho, No } from '../../engine/contrato.ts';
import { urlDaAcao } from '../../engine/endereco.ts';
import { Flutuante } from '../base/Flutuante.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { medida, texto } from '../form/TField.tsx';

type Medida = string | number | null;
const caixa = (p: { width?: Medida; height?: Medida }): CSSProperties => ({ width: medida(p.width), height: medida(p.height), maxWidth: '100%' });

export function TExpander({ no }: { no: No }) {
  const p = (no.props ?? {}) as { label?: string; icon?: string; class?: string; caret_side?: 'left' | 'right'; pull_side?: 'left' | 'right' };
  const seta = <TIcon icone="fas:chevron-down" className="seta" />;
  return (
    <Flutuante manter direita={p.pull_side === 'right'} className={`botao ${p.class ?? ''}`} botao={<>{p.caret_side === 'left' && seta}<TIcon icone={p.icon} />{p.label}{p.caret_side !== 'left' && seta}</>}>
      <div className="expansor"><Filhos nos={no.children} /></div>
    </Flutuante>
  );
}

export function TFrame({ no }: { no: No }) {
  const p = (no.props ?? {}) as { legend?: string; width?: Medida; height?: Medida };
  return <fieldset id={no.id} className="moldura" style={caixa(p)}>{p.legend && <legend>{p.legend}</legend>}<div className="pilha"><Filhos nos={no.children} /></div></fieldset>;
}

export function TPanel({ no }: { no: No }) {
  const p = (no.props ?? {}) as { width?: Medida; height?: Medida; items?: { col: number; row: number; children: Filho[] }[] };
  return (
    <div id={no.id} className="painel-livre" style={{ maxWidth: '100%', overflow: 'auto' }}>
      <div style={{ position: 'relative', width: medida(p.width), height: medida(p.height) }}>
        {p.items?.map((i, n) => <div key={n} style={{ position: 'absolute', left: Number(i.col) || 0, top: Number(i.row) || 0 }}><Filhos nos={i.children} /></div>)}
      </div>
    </div>
  );
}

export function TScroll({ no }: { no: No }) {
  const p = (no.props ?? {}) as { width?: Medida; height?: Medida; margin?: Medida; transparent?: boolean };
  // tabIndex: sem ele não dá para rolar pelo teclado.
  return <div id={no.id} tabIndex={0} className={`rolagem ${p.transparent ? 'transparente' : ''}`} style={{ ...caixa(p), padding: medida(p.margin) }}><Filhos nos={no.children} /></div>;
}

const SECOES = ['thead', 'tbody', 'tfoot'] as const;
export function TTable({ no }: { no: No }) {
  const p = (no.props ?? {}) as { width?: Medida; border?: Medida; class?: string };
  const linhas = (no.children ?? []).filter((f): f is No => typeof f === 'object' && f?.type === 'TTableRow');
  const secaoDe = (l: No) => SECOES.find((s) => s === l.props?.section) ?? 'tbody';
  return (
    <div className="rolagem-lateral">
      <table id={no.id} className={`tabela-livre ${Number.parseInt(texto(p.border)) ? 'com-borda' : ''} ${p.class ?? ''}`} style={{ width: medida(p.width) }}>
        {SECOES.map((Secao) => {
          const daSecao = linhas.filter((l) => secaoDe(l) === Secao);
          return !!daSecao.length && <Secao key={Secao}><Filhos nos={daSecao} /></Secao>;
        })}
      </table>
    </div>
  );
}
export const TTableRow = ({ no }: { no: No }) => <tr id={no.id} className={texto(no.props?.class) || undefined}><Filhos nos={no.children} /></tr>;
export function TTableCell({ no }: { no: No }) {
  const p = (no.props ?? {}) as { tag?: 'td' | 'th'; colspan?: number; rowspan?: number; align?: 'left' | 'center' | 'right'; valign?: 'top' | 'middle' | 'bottom'; width?: Medida; class?: string };
  const Celula = p.tag === 'th' ? 'th' : 'td';
  return <Celula id={no.id} colSpan={p.colspan} rowSpan={p.rowspan} className={p.class} style={{ textAlign: p.align, verticalAlign: p.valign, width: medida(p.width) }}><Filhos nos={no.children} /></Celula>;
}

export function TPageFrame({ no }: { no: No }) {
  const p = (no.props ?? {}) as { class?: string; method?: string; params?: Record<string, unknown>; width?: Medida; height?: Medida };
  if (!p.class) return null;
  return <iframe id={no.id} className="quadro" title={p.class} loading="lazy" src={urlDaAcao({ class: p.class, method: p.method, params: p.params })} style={{ ...caixa(p), width: medida(p.width) ?? '100%', height: medida(p.height) ?? '400px' }} />;
}
