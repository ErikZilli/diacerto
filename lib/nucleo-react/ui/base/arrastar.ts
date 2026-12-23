// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Arrastar e soltar com o mouse. Quem usa também oferece botões, que servem ao teclado e ao toque.
import type { DragEvent, PointerEvent } from 'react';

let arrastado: { grupo: string; chave: string } | null = null;

export const pegar = (grupo: string, chave: string) => ({
  draggable: true,
  onDragStart: (e: DragEvent) => { arrastado = { grupo, chave }; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', chave); },
  onDragEnd: () => { arrastado = null; },
});

/** Recebe o que foi solto. `aceitos` são os grupos de onde pode vir. */
export const receber = (aceitos: string[], soltar: (grupo: string, chave: string) => void) => ({
  onDragOver: (e: DragEvent) => { if (arrastado && aceitos.includes(arrastado.grupo)) e.preventDefault(); },
  onDrop: (e: DragEvent) => {
    if (!arrastado || !aceitos.includes(arrastado.grupo)) return;
    e.preventDefault();
    e.stopPropagation();
    soltar(arrastado.grupo, arrastado.chave);
    arrastado = null;
  },
});

export function moverPara<T>(lista: T[], de: number, para: number): T[] {
  const nova = [...lista];
  const [item] = nova.splice(de, 1);
  if (item !== undefined) nova.splice(para, 0, item);
  return nova;
}

/** Puxar com o ponteiro (esticar evento, mover barra, rolar quadro). Depois de puxar de verdade, o clique que o navegador dispara é engolido. */
export function puxar(e: PointerEvent, { mover, soltar }: { mover?: (dx: number, dy: number) => void; soltar?: (dx: number, dy: number) => void }): void {
  if (e.button) return;
  const [x, y] = [e.clientX, e.clientY];
  let puxou = false;
  const andar = (m: globalThis.PointerEvent) => {
    puxou ||= Math.hypot(m.clientX - x, m.clientY - y) > 4;
    if (puxou) mover?.(m.clientX - x, m.clientY - y);
  };
  const fim = (m: globalThis.PointerEvent) => {
    window.removeEventListener('pointermove', andar);
    window.removeEventListener('pointerup', fim);
    window.removeEventListener('pointercancel', fim);
    if (!puxou) return;
    const engolir = (c: Event) => { c.stopPropagation(); c.preventDefault(); };
    window.addEventListener('click', engolir, { capture: true, once: true });
    setTimeout(() => window.removeEventListener('click', engolir, true));
    if (m.type === 'pointerup') soltar?.(m.clientX - x, m.clientY - y); else mover?.(0, 0);
  };
  window.addEventListener('pointermove', andar);
  window.addEventListener('pointerup', fim);
  window.addEventListener('pointercancel', fim);
}

/** Rola o quadro puxando o fundo com o mouse. No toque o navegador já faz isso. */
export const puxarRolagem = (e: PointerEvent<HTMLElement>): void => {
  const alvo = e.target as HTMLElement;
  if (e.pointerType !== 'mouse' || alvo.closest('a, button, input, select, textarea, [draggable="true"]')) return;
  const quadro = e.currentTarget;
  const { scrollLeft, scrollTop } = quadro;
  puxar(e, { mover: (dx, dy) => { quadro.scrollLeft = scrollLeft - dx; quadro.scrollTop = scrollTop - dy; } });
};
