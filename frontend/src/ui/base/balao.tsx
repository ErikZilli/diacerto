// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Popover da origem: balão com título e conteúdo ao passar o mouse ou focar.
import { useState, type FocusEvent, type MouseEvent, type ReactNode } from 'react';
import type { Filho } from '../../engine/contrato.ts';
import { Filhos } from '../Desenho.tsx';

export interface Popover { title?: string; content?: Filho[]; side?: 'top' | 'bottom' | 'left' | 'right' }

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
      <div role="tooltip" className={`balao ${dica.acima ? 'acima' : ''}`} style={{ left: dica.x, top: dica.y }}>
        {dica.popover.title && <strong>{dica.popover.title}</strong>}
        {dica.extra}
        {!!dica.popover.content?.length && <div><Filhos nos={dica.popover.content} /></div>}
      </div>
    ),
  };
}
