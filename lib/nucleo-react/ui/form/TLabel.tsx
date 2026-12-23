// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { CSSProperties } from 'react';
import type { No } from '../../engine/contrato.ts';
import { Ocultavel } from '../base/Ocultavel.tsx';
import { medida, texto } from './TField.tsx';

interface Props { value?: unknown; color?: string; font_size?: string | number; decoration?: string; for?: string; obrigatorio?: boolean; toggle_visibility?: boolean; align?: 'left' | 'center' | 'right'; width?: string | number }

export function TLabel({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const d = p.decoration ?? '';
  const estilo: CSSProperties = {
    color: p.color,
    fontSize: p.font_size === undefined ? undefined : /^\d+$/.test(String(p.font_size)) ? `${p.font_size}px` : p.font_size,
    fontWeight: d.includes('b') ? 700 : undefined,
    fontStyle: d.includes('i') ? 'italic' : undefined,
    textDecoration: d.includes('u') ? 'underline' : undefined,
    textAlign: p.align,
    ...(p.width && { display: 'inline-block', width: medida(p.width) }),
  };
  const classe = `rotulo ${p.obrigatorio ? 'obrigatorio' : ''}`;
  const id = p.toggle_visibility ? undefined : no.id;
  const rotulo = p.for
    ? <label id={id} htmlFor={p.for} className={classe} style={estilo}>{texto(p.value)}</label>
    : <span id={id} className={classe} style={estilo}>{texto(p.value)}</span>;
  return p.toggle_visibility ? <Ocultavel id={no.id}>{rotulo}</Ocultavel> : rotulo;
}
