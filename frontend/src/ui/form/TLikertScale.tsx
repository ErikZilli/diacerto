// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import type { Acao, ItemDeCombo, No } from '../../engine/contrato.ts';
import { chamarFuncao } from '../../engine/funcoes.ts';
import { CaixaDoCampo, useCampo } from './TField.tsx';

interface Props { items?: ItemDeCombo[]; full_width?: boolean; change_action?: Acao; change_function?: string }

export function TLikertScale({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const c = useCampo(no);
  return (
    <CaixaDoCampo {...c}>
      <div id={c.id} tabIndex={-1} role="radiogroup" className={`likert ${p.full_width ? 'inteira' : ''}`} {...c.aria} aria-label={c.rotulo}>
        {c.itens(p.items).map(([k, rotulo]) => (
          <label key={k}>
            <input type="radio" name={c.id} value={k} checked={c.valor === String(k)} disabled={c.travado}
              onChange={() => { c.mudar(String(k)); c.acionar(p.change_action); if (p.change_function) chamarFuncao(p.change_function, [String(k)]); }} />
            <span>{rotulo}</span>
          </label>
        ))}
      </div>
    </CaixaDoCampo>
  );
}
