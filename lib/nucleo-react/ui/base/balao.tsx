// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Popover da origem: balão com título e conteúdo ao passar o mouse ou focar.
import { useLayoutEffect, useRef, useState, type FocusEvent, type MouseEvent, type ReactNode } from 'react';
import type { Filho } from '../../engine/contrato.ts';
import { Filhos } from '../Desenho.tsx';
import { despedir } from './movimento.ts';

export interface Popover { title?: string; content?: Filho[]; side?: 'top' | 'bottom' | 'left' | 'right' }

function Balao({ acima, x, y, children }: { acima: boolean; x: number; y: number; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    return () => despedir(el, { opacity: 0 }, 150);
  }, []);
  return <div ref={ref} role="tooltip" className={`balao ${acima ? 'acima' : ''}`} style={{ left: x, top: y }}>{children}</div>;
}

export function useBalao() {
  const [dica, setDica] = useState<{ popover: Popover; extra?: ReactNode; x: number; y: number; acima: boolean } | null>(null);
  const mostrar = (el: HTMLElement, popover: Popover, extra: ReactNode, x?: number) => {
    const r = el.getBoundingClientRect();
    const meio = popover.side === 'left' ? r.left : popover.side === 'right' ? r.right : x ?? r.left + r.width / 2;
    const acima = popover.side !== 'bottom' && r.top > (extra ? 280 : 160);
    setDica({ popover, extra, x: Math.max(150, Math.min(meio, window.innerWidth - 150)), y: acima ? r.top - 6 : r.bottom + 6, acima });
  };
  const esconder = () => setDica(null);
  return {
    esconder,
    /** Eventos para espalhar no elemento que mostra o balão. */
    prender: (popover: Popover | null | undefined | false | '', extra?: ReactNode) => (popover ? {
      onMouseEnter: (e: MouseEvent<HTMLElement>) => mostrar(e.currentTarget, popover, extra, e.clientX), onMouseLeave: esconder,
      onFocus: (e: FocusEvent<HTMLElement>) => mostrar(e.currentTarget, popover, extra), onBlur: esconder,
    } : {}),
    balao: dica && (
      <Balao acima={dica.acima} x={dica.x} y={dica.y}>
        {dica.popover.title && <strong>{dica.popover.title}</strong>}
        {dica.extra}
        {!!dica.popover.content?.length && <div><Filhos nos={dica.popover.content} /></div>}
      </Balao>
    ),
  };
}
