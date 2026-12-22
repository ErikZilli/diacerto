// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import type { CSSProperties } from 'react';
import type { No } from '../../engine/contrato.ts';
import { texto } from './TField.tsx';

interface Props { value?: unknown; color?: string; font_size?: string | number; decoration?: string; for?: string; obrigatorio?: boolean }

export function TLabel({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const d = p.decoration ?? '';
  const estilo: CSSProperties = {
    color: p.color,
    fontSize: p.font_size === undefined ? undefined : /^\d+$/.test(String(p.font_size)) ? `${p.font_size}px` : p.font_size,
    fontWeight: d.includes('b') ? 700 : undefined,
    fontStyle: d.includes('i') ? 'italic' : undefined,
    textDecoration: d.includes('u') ? 'underline' : undefined,
  };
  const classe = `rotulo ${p.obrigatorio ? 'obrigatorio' : ''}`;
  return p.for
    ? <label id={no.id} htmlFor={p.for} className={classe} style={estilo}>{texto(p.value)}</label>
    : <span id={no.id} className={classe} style={estilo}>{texto(p.value)}</span>;
}
