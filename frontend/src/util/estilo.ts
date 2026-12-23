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

const COR = /^(#[\da-f]{3,8}|[a-z]{3,20}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*(,\s*[\d.]{1,6}\s*)?\))$/i;
const DO_TEXTO: Record<string, RegExp> = {
  color: COR, 'background-color': COR, 'font-family': /^[a-z\d '-]{1,40}(,[a-z\d '-]{1,40}){0,5}$/i, 'font-size': /^\d{1,3}(\.\d{1,3})?(px|pt)$/i,
  'line-height': /^[123](\.\d{1,2})?$/, 'text-align': /^(left|center|right|justify)$/i,
};

/** Estilo que uma pessoa pode pôr no texto dela: letra, cor e alinhamento. As mesmas regras do servidor (estilo_seguro.py). */
export function estiloDoHtml(v: unknown): [nome: string, valor: string][] {
  const texto = String(v ?? '');
  if (texto.length > 500) return [];
  return texto.split(';').flatMap((d) => {
    const [nome, valor] = [d.slice(0, d.indexOf(':')).trim().toLowerCase(), d.slice(d.indexOf(':') + 1).trim().replaceAll('"', "'")];
    if (!d.includes(':') || !DO_TEXTO[nome]?.test(valor)) return [];
    const px = parseFloat(valor) * (/pt$/i.test(valor) ? 4 / 3 : 1);
    return nome === 'font-size' && (px < 8 || px > 200) ? [] : [[nome, valor] as [string, string]];
  });
}
