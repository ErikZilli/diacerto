// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Painel que abre preso a um botão ou campo. Usa posição fixa para não ser cortado por tabela com rolagem.
import { useEffect, useLayoutEffect, useRef, useState, type ReactNode, type RefObject } from 'react';

export function usePosicao(ancora: RefObject<HTMLElement | null>, painel: RefObject<HTMLElement | null>, aberto: boolean, { largura = false, direita = false } = {}) {
  useLayoutEffect(() => {
    if (!aberto) return;
    const posicionar = () => {
      const [a, el] = [ancora.current?.getBoundingClientRect(), painel.current];
      if (!a || !el) return;
      if (largura) el.style.width = `${a.width}px`;
      const { offsetWidth: w, offsetHeight: h } = el;
      const cabeEmbaixo = a.bottom + 4 + h <= window.innerHeight || a.top < h + 4;
      el.style.top = `${cabeEmbaixo ? a.bottom + 4 : a.top - h - 4}px`;
      el.style.left = `${Math.max(8, Math.min(direita ? a.right - w : a.left, window.innerWidth - w - 8))}px`;
    };
    posicionar();
    window.addEventListener('scroll', posicionar, true);
    window.addEventListener('resize', posicionar);
    return () => { window.removeEventListener('scroll', posicionar, true); window.removeEventListener('resize', posicionar); };
  });
}

interface Props { botao: ReactNode; className?: string; rotulo?: string; dica?: string; direita?: boolean; fecharAoEscolher?: boolean;
  /** Deixa o conteúdo na tela, escondido, para os campos de dentro continuarem no formulário. */
  manter?: boolean; children: ReactNode }

export function Flutuante({ botao, className = 'botao', rotulo, dica, direita, fecharAoEscolher, manter, children }: Props) {
  const [aberto, setAberto] = useState(false);
  const gatilho = useRef<HTMLButtonElement>(null);
  const painel = useRef<HTMLDivElement>(null);
  usePosicao(gatilho, painel, aberto, { direita });
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: Event) => {
      const alvo = e.target as Node;
      if (!painel.current?.contains(alvo) && !gatilho.current?.contains(alvo)) setAberto(false);
    };
    const esc = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      e.preventDefault();
      setAberto(false);
      gatilho.current?.focus();
    };
    document.addEventListener('pointerdown', fora);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', fora); document.removeEventListener('keydown', esc); };
  }, [aberto]);
  return (
    <>
      <button ref={gatilho} type="button" className={className} aria-label={rotulo} title={dica} aria-expanded={aberto} onClick={() => setAberto(!aberto)}>{botao}</button>
      {(aberto || manter) && (
        <div ref={painel} className="flutuante" hidden={!aberto} onClick={(e) => { if (fecharAoEscolher && (e.target as HTMLElement).closest('a, button:not([aria-expanded])')) setAberto(false); }}>
          {children}
        </div>
      )}
    </>
  );
}
