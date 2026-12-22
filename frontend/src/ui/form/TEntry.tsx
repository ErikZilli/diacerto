// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import type { Acao, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { aplicarMascara, aplicarMascaraNumerica, type MascaraNumerica } from '../../util/mascara.ts';
import { TIcon } from '../base/TIcon.tsx';
import { CaixaDoCampo, texto, useCampo, useCursor } from './TField.tsx';

interface Props {
  mask?: string; numeric_mask?: MascaraNumerica; max_length?: number; min_length?: number; input_type?: string;
  force_case?: 'upper' | 'lower'; completion?: string[]; autocomplete?: boolean;
  inner_icon?: { icon: string; side?: 'left' | 'right' }; exit_action?: Acao;
}
const TIPOS = new Set(['text', 'email', 'tel', 'url', 'search', 'number', 'color']);

export function TEntry({ no }: { no: No }) {
  const { executar } = useMotor();
  const c = useCampo(no);
  const p = (no.props ?? {}) as Props;
  const cursor = useCursor(c.valor);
  const lista = p.completion?.length ? `${c.id}_lista` : undefined;
  const mascarado = !!(p.mask || p.numeric_mask || p.force_case);
  const tipo = !mascarado && p.input_type && TIPOS.has(p.input_type) ? p.input_type : 'text';

  const formatar = (v: string) => {
    if (p.force_case === 'upper') v = v.toUpperCase();
    if (p.force_case === 'lower') v = v.toLowerCase();
    if (p.numeric_mask) v = aplicarMascaraNumerica(v, p.numeric_mask);
    else if (p.mask) v = aplicarMascara(v, p.mask);
    return p.max_length ? v.slice(0, p.max_length) : v;
  };

  return (
    <CaixaDoCampo {...c}>
      <span className={p.inner_icon ? `com-icone ${p.inner_icon.side ?? 'right'}` : 'sem-icone'}>
        <input
          ref={cursor.ref} id={c.id} name={c.p.name} type={tipo} className={`entrada ${p.numeric_mask ? 'numero' : ''}`}
          value={c.valor} placeholder={c.p.placeholder} disabled={c.travado} maxLength={p.max_length} minLength={p.min_length}
          inputMode={p.numeric_mask || /^[9!\W]+$/.test(p.mask ?? '') ? 'numeric' : undefined}
          autoComplete={p.autocomplete === false ? 'off' : undefined} list={lista} {...c.aria}
          onChange={(e) => { if (mascarado) cursor.guardar(e.target); c.mudar(formatar(e.target.value)); }}
          onBlur={() => { if (c.valor === '-') c.mudar(''); if (p.exit_action) void executar(p.exit_action, c.form); }}
        />
        {p.inner_icon && <TIcon icone={p.inner_icon.icon} />}
      </span>
      {lista && <datalist id={lista}>{p.completion!.map((t) => <option key={t} value={texto(t)} />)}</datalist>}
    </CaixaDoCampo>
  );
}
