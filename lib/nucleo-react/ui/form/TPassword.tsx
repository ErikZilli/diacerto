// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useState } from 'react';
import type { No } from '../../engine/contrato.ts';
import { TIcon } from '../base/TIcon.tsx';
import { CaixaDoCampo, useCampo } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

interface Props { max_length?: number; toggle_visibility?: boolean; autocomplete?: boolean; inner_icon?: { icon: string; side?: string } }

export function TPassword({ no }: { no: No }) {
  const c = useCampo(no);
  const p = (no.props ?? {}) as Props;
  const [visivel, setVisivel] = useState(false);
  const alterna = p.toggle_visibility !== false;
  return (
    <CaixaDoCampo {...c}>
      <span className={`com-icone ${p.inner_icon && !alterna ? (p.inner_icon.side ?? 'right') : 'right'}`}>
        <input
          id={c.id} name={c.nome} type={visivel ? 'text' : 'password'} className="entrada" value={c.valor}
          placeholder={c.p.placeholder} disabled={c.travado} maxLength={p.max_length}
          autoComplete={p.autocomplete === false ? 'new-password' : undefined} {...c.aria}
          onChange={(e) => c.mudar(e.target.value)} onBlur={() => c.aoSair()}
        />
        {alterna
          ? <button type="button" className="botao-interno" aria-label={visivel ? _t('Esconder senha') : _t('Mostrar senha')} disabled={c.travado}
              onClick={() => setVisivel(!visivel)}><TIcon icone={visivel ? 'far:eye-slash' : 'far:eye'} /></button>
          : p.inner_icon && <TIcon icone={p.inner_icon.icon} />}
      </span>
    </CaixaDoCampo>
  );
}
