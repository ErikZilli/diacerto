// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { No } from '../../engine/contrato.ts';
import { corSegura, tintaSobre } from '../../util/estilo.ts';
import { TIcon } from '../base/TIcon.tsx';
import { formatar, type Formato, type Valor } from './escala.ts';

export function TNumericIndicator({ no }: { no: No }) {
  const p = (no.props ?? {}) as Formato & { title?: string; value?: Valor; icon?: string; color?: string };
  const cor = corSegura(p.color);
  return (
    <div id={no.id} className="indicador cartao">
      {p.icon && <span className="indicador-icone" style={{ background: cor, color: cor && tintaSobre(cor) }}><TIcon icone={p.icon} /></span>}
      <p><span>{p.title}</span><b>{formatar(p.value, p)}</b></p>
    </div>
  );
}
