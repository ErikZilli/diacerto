// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TMenu (lista vertical), TMenuBar (barra) e TMenuItem.
import { useState, type ReactNode } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { urlSegura } from '../../util/url.ts';
import { Flutuante } from '../base/Flutuante.tsx';
import { LinkDeAcao } from '../base/LinkDeAcao.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Desenho, Filhos } from '../Desenho.tsx';

interface PropsDoItem { label?: string; icon?: string; action?: Acao | null; url?: string | null; right?: Filho; items?: No[] }
const itensDe = (no: No) => (no.props?.items ?? []) as No[];

function Destino({ p, children }: { p: PropsDoItem; children: ReactNode }) {
  if (p.action) return <LinkDeAcao acao={p.action}>{children}</LinkDeAcao>;
  const url = urlSegura(p.url);
  return url ? <a href={url} target="_blank" rel="noopener noreferrer">{children}</a> : <span>{children}</span>;
}

export function TMenuItem({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDoItem;
  const [aberto, setAberto] = useState(false);
  const miolo = <><TIcon icone={p.icon} /><span className="menu-texto">{p.label}</span>{p.right !== undefined && <Filhos nos={[p.right]} />}</>;
  if (!p.items?.length) return <li><Destino p={p}>{miolo}</Destino></li>;
  return (
    <li>
      <button type="button" aria-expanded={aberto} onClick={() => setAberto(!aberto)}>{miolo}<TIcon icone="fas:chevron-down" className="seta" /></button>
      {aberto && <ul>{p.items.map((i, n) => <Desenho key={i.id ?? n} no={i} />)}</ul>}
    </li>
  );
}

export const TMenu = ({ no }: { no: No }) => <ul id={no.id} className="menu-lista"><Filhos nos={itensDe(no)} /></ul>;

export function TMenuBar({ no }: { no: No }) {
  return (
    <ul id={no.id} className="menu-barra">
      {itensDe(no).map((i, n) => {
        const p = (i.props ?? {}) as PropsDoItem;
        const miolo = <><TIcon icone={p.icon} />{p.label}</>;
        return (
          <li key={i.id ?? n}>
            {p.items?.length
              ? <Flutuante className="menu-topo" fecharAoEscolher botao={<>{miolo}<TIcon icone="fas:chevron-down" className="seta" /></>}><ul className="menu-lista"><Filhos nos={p.items} /></ul></Flutuante>
              : <Destino p={p}>{miolo}</Destino>}
          </li>
        );
      })}
    </ul>
  );
}
