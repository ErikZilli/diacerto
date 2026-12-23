// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Ícone em texto, como no TImage da origem: "fa:search", "far:edit blue", "fas:plus #1d8a55". A segunda cor é o fundo.

const CORES = new Set(['blue', 'red', 'green', 'orange', 'gray']);

export function lerIcone(texto: string | null | undefined): { classe: string; cor?: string; fundo?: string } | null {
  const partes = /^(fa[srb]?):([\w-]+)((?:\s+[\w#-]+)*)$/.exec(texto?.trim() ?? '');
  if (!partes) return null;
  const extras = partes[3]!.split(/\s+/).filter(Boolean);
  const [cor, fundo] = extras.filter((e) => /^#([\da-f]{3}|[\da-f]{6})$/i.test(e));
  const classes = extras.filter((e) => !e.startsWith('#')).map((e) => (CORES.has(e) ? `cor-${e}` : e));
  return { classe: [partes[1], `fa-${partes[2]}`, ...classes].join(' '), cor, fundo };
}
