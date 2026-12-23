// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Textos fixos da tela no idioma da pessoa. O português fica no código; os outros vêm do traducoes.json, que só é
// baixado por quem usa outro idioma. Os textos das telas chegam do servidor já traduzidos.
const IDIOMAS = ['en', 'es', 'fr', 'de', 'it'];
const LOCAIS: Record<string, string> = { pt: 'pt-BR', en: 'en-US', es: 'es-ES', fr: 'fr-FR', de: 'de-DE', it: 'it-IT' };

let idioma = 'pt';
let textos: Record<string, string[]> = {};

/** Troca o idioma. Termina quando os textos chegaram, para a tela não piscar em português. */
export async function usarIdioma(novo = 'pt'): Promise<void> {
  if (IDIOMAS.includes(novo)) {
    try { textos = (await import('./traducoes.json')).default; } catch { novo = 'pt'; }
  } else novo = 'pt';
  idioma = novo;
  document.documentElement.lang = LOCAIS[novo]!;
}

/** O texto em português, no idioma da pessoa, com ^1, ^2... trocados. Sem tradução, fica o português. */
export function _t(texto: string, ...valores: unknown[]): string {
  const traduzido = textos[texto]?.[IDIOMAS.indexOf(idioma)] ?? texto;
  return valores.length ? traduzido.replace(/\^(\d)/g, (_, n: string) => String(valores[Number(n) - 1] ?? '')) : traduzido;
}

/** Para números e datas escritos pelo navegador. */
export const local = (): string => LOCAIS[idioma]!;
