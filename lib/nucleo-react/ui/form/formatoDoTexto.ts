// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// O formato do texto onde está o cursor, para a barra do THtmlEditor marcar os botões e as listas.

export type Formato = { ligados: string[]; estilo: string; fonte: string; tamanho: string; altura: string };

const DO_NAVEGADOR = ['bold', 'italic', 'underline', 'strikeThrough', 'insertUnorderedList', 'insertOrderedList'];
const ALINHAMENTOS: Record<string, string> = { left: 'justifyLeft', center: 'justifyCenter', right: 'justifyRight', justify: 'justifyFull' };
/** Os botões que ficam pressionados. Os outros (desfazer, linha horizontal) só fazem algo. */
export const MARCAVEIS = new Set([...DO_NAVEGADOR, ...Object.values(ALINHAMENTOS)]);

/** `null` quando o cursor não está dentro de `area`. */
export function lerFormato(area: HTMLElement): Formato | null {
  const s = getSelection();
  if (!s?.rangeCount || !area.contains(s.anchorNode) || !area.contains(s.focusNode)) return null;
  const trecho = s.getRangeAt(0);
  const partes = trechosDe(area, trecho);
  /** O valor, se for o mesmo em tudo o que está escolhido. Misturado fica vazio: a pessoa pode escolher qualquer um. */
  const unico = (ler: (el: HTMLElement) => string) => {
    const primeiro = ler(partes[0]!);
    return partes.every((el) => ler(el) === primeiro) ? primeiro : '';
  };
  const ligados = DO_NAVEGADOR.filter((comando) => document.queryCommandState?.(comando));
  const lado = ALINHAMENTOS[unico(alinhamento)];
  if (lado) ligados.push(lado);
  // Sem nada escolhido, a fonte pode ter sido trocada para o que ainda vai ser digitado: só o navegador sabe.
  const daDigitacao = trecho.collapsed ? document.queryCommandValue?.('fontName') : '';
  return {
    ligados,
    estilo: unico((el) => { const bloco = el.closest('blockquote, pre, h1, h2, h3, h4'); return bloco && area.contains(bloco) ? bloco.localName : 'p'; }),
    fonte: daDigitacao ? primeiraFonte(daDigitacao) : unico((el) => primeiraFonte(getComputedStyle(el).fontFamily)),
    tamanho: unico((el) => { const px = parseFloat(getComputedStyle(el).fontSize); return px ? `${Math.round(px)}px` : ''; }),
    altura: unico(altura),
  };
}

/** Os elementos com texto dentro da seleção. Com o cursor parado, só o elemento onde ele está. */
function trechosDe(area: HTMLElement, trecho: Range): HTMLElement[] {
  const achados = new Set<HTMLElement>();
  if (!trecho.collapsed) {
    const textos = document.createTreeWalker(area, NodeFilter.SHOW_TEXT);
    for (let no = textos.nextNode() as Text | null; no; no = textos.nextNode() as Text | null) {
      if (!trecho.intersectsNode(no)) continue;
      const inicio = no === trecho.startContainer ? trecho.startOffset : 0;
      const fim = no === trecho.endContainer ? trecho.endOffset : no.length;
      if (fim > inicio && no.data.trim()) achados.add(no.parentElement!); // só encostar na ponta não conta
    }
  }
  if (achados.size) return [...achados];
  const { startContainer: no, startOffset } = trecho;
  const dentro = no.childNodes[startOffset] ?? no;
  return [dentro instanceof HTMLElement && dentro.localName !== 'br' ? dentro : no instanceof HTMLElement ? no : no.parentElement!];
}

const primeiraFonte = (familias: string) => (familias.split(',')[0] ?? '').trim().replace(/^["']|["']$/g, '');

function alinhamento(el: HTMLElement): string {
  const { textAlign, direction } = getComputedStyle(el);
  const lado = textAlign.replace(/^-(webkit|moz)-/, '');
  if (lado === 'start' || lado === 'end' || !lado) return (lado === 'end') === (direction === 'rtl') ? 'left' : 'right';
  return lado;
}

/** Quantas vezes o tamanho da letra: 1.0, 1.45. */
function altura(el: HTMLElement): string {
  const { lineHeight, fontSize } = getComputedStyle(el);
  const vezes = Math.round((parseFloat(lineHeight) / parseFloat(fontSize)) * 100) / 100;
  if (!Number.isFinite(vezes)) return '';
  return Number.isInteger(vezes * 10) ? vezes.toFixed(1) : String(vezes);
}
