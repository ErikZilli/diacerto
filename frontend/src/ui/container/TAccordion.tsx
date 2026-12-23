// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useId, useState } from 'react';
import type { Filho, No } from '../../engine/contrato.ts';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';

/** Fechado, o painel só fica escondido: o que foi digitado nele continua no envio. */
export function TAccordion({ no }: { no: No }) {
  const base = useId();
  const [abertos, setAbertos] = useState<Record<number, boolean>>({});
  const paginas = ((no.props ?? {}) as { pages?: { title: string; children?: Filho[] }[] }).pages ?? [];
  return (
    <div className="cartao sanfona" id={no.id}>
      {paginas.map((p, i) => (
        <section key={i}>
          <h2>
            <button type="button" id={`${base}_titulo_${i}`} aria-expanded={!!abertos[i]} aria-controls={`${base}_painel_${i}`} onClick={() => setAbertos({ ...abertos, [i]: !abertos[i] })}>
              {p.title}<TIcon icone="fas:chevron-down" className="seta" />
            </button>
          </h2>
          <div className="cartao-corpo" role="region" id={`${base}_painel_${i}`} aria-labelledby={`${base}_titulo_${i}`} hidden={!abertos[i]}><Filhos nos={p.children} /></div>
        </section>
      ))}
    </div>
  );
}
