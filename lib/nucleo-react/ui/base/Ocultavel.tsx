// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Valor que começa escondido, com um botão de olho para mostrar (toggle_visibility de TLabel e TTextDisplay).
import { useState, type ReactNode } from 'react';
import { TIcon } from './TIcon.tsx';
import { _t } from '../../util/idioma.ts';

export function Ocultavel({ id, children }: { id?: string; children: ReactNode }) {
  const [visivel, setVisivel] = useState(false);
  const dica = visivel ? _t('Esconder valor') : _t('Mostrar valor');
  return (
    <span id={id} className="texto-solto">
      {visivel ? children : <span aria-hidden="true">••••••</span>}
      <button type="button" aria-label={dica} title={dica} onClick={() => setVisivel(!visivel)}><TIcon icone={visivel ? 'far:eye-slash' : 'far:eye'} /></button>
    </span>
  );
}
