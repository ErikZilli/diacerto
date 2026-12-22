import type { CSSProperties } from 'react';

/** Cor que veio do servidor: #hex ou nome CSS. Barra url(), var() e qualquer outra função. */
export const corSegura = (v: unknown): string | undefined =>
  (typeof v === 'string' && /^(#[\da-f]{3,8}|[a-z]+)$/i.test(v.trim()) ? v.trim() : undefined);

/** Preto ou branco, o que ler melhor em cima da cor. Nome CSS fica com branco. */
export function tintaSobre(cor: string | undefined): string {
  const hex = /^#([\da-f]{6})/i.exec(cor ?? '')?.[1] ?? /^#([\da-f]{3})$/i.exec(cor ?? '')?.[1]?.replace(/./g, '$&$&');
  if (!hex) return '#fff';
  const [r, g, b] = [0, 2, 4].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.3 ? '#191919' : '#fff';
}

export interface PropsDeTexto { value?: string | number | null; color?: string; size?: string | number | null; decoration?: string; align?: 'left' | 'center' | 'right'; width?: string | number | null }

export function estiloDoTexto(p: PropsDeTexto): CSSProperties {
  const d = p.decoration?.toLowerCase() ?? '';
  const numero = (v: unknown) => /^\d+(\.\d+)?$/.test(String(v));
  return {
    color: corSegura(p.color), fontSize: p.size ? (numero(p.size) ? `${p.size}pt` : p.size) : undefined,
    fontWeight: d.includes('b') ? 'bold' : undefined, fontStyle: d.includes('i') ? 'italic' : undefined, textDecoration: d.includes('u') ? 'underline' : undefined,
    textAlign: p.align, ...(p.width && { display: 'inline-block', width: numero(p.width) ? `${p.width}px` : p.width }),
  };
}
