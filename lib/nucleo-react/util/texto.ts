import type { Filho } from '../engine/contrato.ts';

export const semAcento = (t: string): string => t.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();

/** Texto que aparece dentro de um nó, para filtro e rótulo de acessibilidade. */
export function textoDe(filho: Filho | undefined): string {
  if (filho === null || filho === undefined) return '';
  if (typeof filho !== 'object') return String(filho);
  return filho.children?.map(textoDe).join(' ') || String(filho.props?.value ?? filho.props?.label ?? '');
}
