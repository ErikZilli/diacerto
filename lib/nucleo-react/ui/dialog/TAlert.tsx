// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useState } from 'react';
import type { No } from '../../engine/contrato.ts';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { _t } from '../../util/idioma.ts';

const ICONES = { info: 'fas:circle-info', success: 'fas:circle-check', warning: 'fas:triangle-exclamation', danger: 'fas:circle-xmark' };

export function TAlert({ no }: { no: No }) {
  const p = (no.props ?? {}) as { kind?: keyof typeof ICONES; closable?: boolean };
  const [fechado, setFechado] = useState(false);
  if (fechado) return null;
  const tipo = p.kind && p.kind in ICONES ? p.kind : 'info';
  return (
    <div id={no.id} className={`alerta ${tipo}`} role={tipo === 'danger' || tipo === 'warning' ? 'alert' : 'status'}>
      <TIcon icone={ICONES[tipo]} />
      <div><Filhos nos={no.children} /></div>
      {p.closable && <button type="button" className="botao-icone" aria-label={_t('Fechar aviso')} title={_t('Fechar aviso')} onClick={() => setFechado(true)}><TIcon icone="fas:xmark" /></button>}
    </div>
  );
}
