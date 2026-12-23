// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Busca rápida (enable_search da origem): o datagrid filtra pelo que foi digitado em um campo da página.
import { useSyncExternalStore } from 'react';
import { semAcento } from '../../util/texto.ts';

const valores = new Map<string, string>();
const ouvintes = new Set<() => void>();

export function publicarBusca(campo: string, valor: string): void {
  if ((valores.get(campo) ?? '') === valor) return;
  if (valor) valores.set(campo, valor); else valores.delete(campo);
  ouvintes.forEach((o) => o());
}

const assinar = (o: () => void) => { ouvintes.add(o); return () => { ouvintes.delete(o); }; };

/** Devolve um teste: todas as palavras digitadas precisam aparecer no texto da linha. */
export function useBuscaRapida(campo: string | undefined): (textoDaLinha: string) => boolean {
  const valor = useSyncExternalStore(assinar, () => (campo ? valores.get(campo) ?? '' : ''));
  return filtroDe(valor);
}

export function filtroDe(busca: string): (t: string) => boolean {
  const palavras = semAcento(busca).split(/\s+/).filter(Boolean);
  return (t) => { const alvo = semAcento(t); return palavras.every((p) => alvo.includes(p)); };
}
