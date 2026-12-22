// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
// Arrastar e soltar com o mouse. Quem usa também oferece botões, que servem ao teclado e ao toque.
import type { DragEvent } from 'react';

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
