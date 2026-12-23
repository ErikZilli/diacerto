// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { ItemDeCombo, No } from '../../engine/contrato.ts';
import { CaixaDoCampo, useCampo } from './TField.tsx';

interface Props { items?: ItemDeCombo[]; full_width?: boolean }

export function TLikertScale({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const c = useCampo(no);
  return (
    <CaixaDoCampo {...c}>
      <div id={c.id} tabIndex={-1} role="radiogroup" className={`likert ${p.full_width ? 'inteira' : ''}`} {...c.aria} aria-label={c.rotulo}>
        {c.itens(p.items).map(([k, rotulo]) => (
          <label key={k}>
            <input type="radio" name={c.id} value={k} checked={c.valor === String(k)} disabled={c.travado}
              onChange={() => { c.mudar(String(k)); c.aoMudar(); }} />
            <span>{rotulo}</span>
          </label>
        ))}
      </div>
    </CaixaDoCampo>
  );
}
