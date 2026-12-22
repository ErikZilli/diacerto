// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useState } from 'react';
import type { Acao, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { CaixaDoCampo, useCampo } from './TField.tsx';

interface Props { max_length?: number; toggle_visibility?: boolean; autocomplete?: boolean; inner_icon?: { icon: string; side?: string }; exit_action?: Acao }

export function TPassword({ no }: { no: No }) {
  const { executar } = useMotor();
  const c = useCampo(no);
  const p = (no.props ?? {}) as Props;
  const [visivel, setVisivel] = useState(false);
  const alterna = p.toggle_visibility !== false;
  return (
    <CaixaDoCampo {...c}>
      <span className={`com-icone ${p.inner_icon && !alterna ? (p.inner_icon.side ?? 'right') : 'right'}`}>
        <input
          id={c.id} name={c.p.name} type={visivel ? 'text' : 'password'} className="entrada" value={c.valor}
          placeholder={c.p.placeholder} disabled={c.travado} maxLength={p.max_length}
          autoComplete={p.autocomplete === false ? 'new-password' : undefined} {...c.aria}
          onChange={(e) => c.mudar(e.target.value)} onBlur={() => { if (p.exit_action) void executar(p.exit_action, c.form); }}
        />
        {alterna
          ? <button type="button" className="botao-interno" aria-label={visivel ? 'Esconder senha' : 'Mostrar senha'} disabled={c.travado}
              onClick={() => setVisivel(!visivel)}><TIcon icone={visivel ? 'far:eye-slash' : 'far:eye'} /></button>
          : p.inner_icon && <TIcon icone={p.inner_icon.icon} />}
      </span>
    </CaixaDoCampo>
  );
}
