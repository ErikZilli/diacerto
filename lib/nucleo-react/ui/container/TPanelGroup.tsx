// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useId, useState } from 'react';
import type { No } from '../../engine/contrato.ts';
import { Filhos } from '../Desenho.tsx';

interface Props { title?: string; header_actions?: No[]; footer?: No[]; collapsible?: boolean; collapsed?: boolean }

export function TPanelGroup({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const id = useId();
  const [fechado, setFechado] = useState(!!p.collapsed);
  return (
    <section className="cartao" id={no.id}>
      {(p.title || p.header_actions?.length) && (
        <header className="cartao-topo">
          <h2>{p.collapsible
            ? <button type="button" className="recolher" aria-expanded={!fechado} aria-controls={id} onClick={() => setFechado(!fechado)}>
                {p.title}<i className="fas fa-chevron-down ico" aria-hidden="true" /></button>
            : p.title}</h2>
          {!!p.header_actions?.length && <div className="acoes"><Filhos nos={p.header_actions} /></div>}
        </header>
      )}
      <div id={id} hidden={fechado}>
        <div className="cartao-corpo"><Filhos nos={no.children} /></div>
        {!!p.footer?.length && <footer className="cartao-pe"><Filhos nos={p.footer} /></footer>}
      </div>
    </section>
  );
}
