// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Animações da origem (theme.css, theme.js, jQuery UI e Bootstrap 5), com os mesmos tempos.
// Rodam sempre, como na origem. Com template.respect_reduced_motion, quem pediu menos movimento no sistema vê tudo na hora.
import { useLayoutEffect, useRef, useState, type RefObject } from 'react';

/** O "swing" do jQuery, usado na cortina e nas linhas que somem. */
const SWING = 'cubic-bezier(.37, 0, .63, 1)';

const parado = (el: Element) => !('animate' in el)
  || (document.documentElement.classList.contains('menos-movimento') && matchMedia('(prefers-reduced-motion: reduce)').matches);

export const rolagemAoTopo = (): ScrollToOptions => ({ top: 0, behavior: parado(document.body) ? 'auto' : 'smooth' });

/** Abre e fecha pela altura, como o collapse do Bootstrap. O escondido sai da leitura de tela e do Tab. */
export function useRecolher<T extends HTMLElement>(aberto: boolean, ms = 350): { ref: RefObject<T | null>; hidden: boolean } {
  const ref = useRef<T>(null);
  const [oculto, setOculto] = useState(!aberto);
  const antes = useRef(aberto);
  const altura = useRef<number | null>(null); // onde parou, se virar no meio do caminho
  if (aberto && oculto) setOculto(false);
  useLayoutEffect(() => {
    const el = ref.current;
    if (antes.current === aberto || !el) return;
    antes.current = aberto;
    if (parado(el)) { setOculto(!aberto); return; }
    const cheio = `${el.offsetHeight}px`;
    const fechado = { height: '0px', paddingTop: '0px', paddingBottom: '0px', marginTop: '0px', marginBottom: '0px', overflow: 'hidden' };
    const inicio = altura.current === null ? null : { ...fechado, height: `${altura.current}px` };
    altura.current = null;
    const passos = aberto ? [inicio ?? fechado, { height: cheio, overflow: 'hidden' }] : [inicio ?? { height: cheio, overflow: 'hidden' }, fechado];
    const anda = el.animate(passos, { duration: ms, easing: ms < 300 ? SWING : 'ease', fill: aberto ? 'none' : 'forwards' });
    let andando = true;
    anda.onfinish = () => {
      andando = false;
      if (!aberto) setOculto(true);
    };
    return () => {
      if (andando) altura.current = el.offsetHeight;
      anda.cancel();
    };
  }, [aberto, ms]);
  return { ref, hidden: oculto };
}

/**
 * A peça já saiu da tela para o React e para o teclado; o que se move é só uma cópia muda dela.
 * Assim o foco volta na hora, e um formulário que saiu não fica registrado junto com o da tela.
 */
export function despedir(el: HTMLElement | null, saida: Keyframe, ms: number) {
  if (!el?.isConnected || parado(el)) return;
  const { left, top, width, height } = el.getBoundingClientRect();
  if (!width || !height) return;
  // <dialog> aberto não aceita ser popover, e só o popover fica por cima das janelas que continuam abertas
  const copia = document.createElement('div');
  copia.className = el.className;
  copia.append(...[...el.childNodes].map((n) => n.cloneNode(true)));
  copia.querySelectorAll('iframe, script').forEach((n) => n.remove());
  copia.querySelectorAll('[id], [name]').forEach((n) => { n.removeAttribute('id'); if (n.getAttribute('type') !== 'radio') n.removeAttribute('name'); });
  copia.inert = true;
  copia.setAttribute('aria-hidden', 'true');
  copia.classList.add('de-saida');
  Object.assign(copia.style, { position: 'fixed', inset: 'auto', left: `${left}px`, top: `${top}px`, width: `${width}px`, height: `${height}px`, margin: '0', transform: 'none' });
  copia.popover = 'manual';
  document.body.append(copia);
  copia.showPopover();
  const rolagem = [...el.querySelectorAll('.janela-corpo')].map((n) => n.scrollTop);
  copia.querySelectorAll('.janela-corpo').forEach((n, i) => { n.scrollTop = rolagem[i] ?? 0; });
  const anda = copia.animate([{}, saida], { duration: ms, easing: SWING });
  anda.onfinish = anda.oncancel = () => copia.remove();
}
