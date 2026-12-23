// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useId, useState } from 'react';
import type { Filho, No } from '../../engine/contrato.ts';
import { useRecolher } from '../base/movimento.ts';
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
          <Painel aberto={!!abertos[i]} id={`${base}_painel_${i}`} titulo={`${base}_titulo_${i}`} filhos={p.children} />
        </section>
      ))}
    </div>
  );
}

function Painel({ aberto, id, titulo, filhos }: { aberto: boolean; id: string; titulo: string; filhos?: Filho[] }) {
  const recolher = useRecolher<HTMLDivElement>(aberto);
  return <div {...recolher} className="cartao-corpo" role="region" id={id} aria-labelledby={titulo}><Filhos nos={filhos} /></div>;
}
