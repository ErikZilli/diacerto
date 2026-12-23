// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Janela sobre a tela (page.target = "window"). A de trás continua viva: é nela que o TSeekButton escreve.
import { useEffect, useLayoutEffect, useRef } from 'react';
import { useMotor, type Janela } from '../../engine/Motor.tsx';
import { despedir } from '../base/movimento.ts';
import { TIcon } from '../base/TIcon.tsx';
import { Desenho } from '../Desenho.tsx';
import { Protecao } from '../Protecao.tsx';
import { medida } from '../form/TField.tsx';
import { Avisos } from './TToast.tsx';
import { _t } from '../../util/idioma.ts';

export function Janelas() {
  const { janelas } = useMotor();
  return janelas.map((j, i) => <TWindow key={j.class} janela={j} deCima={i === janelas.length - 1}
    emCima={janelas.slice(i + 1).filter((o) => o.container).length} sobre={janelas.slice(0, i).some((o) => o.container)} />);
}

function TWindow({ janela, deCima, emCima, sobre }: { janela: Janela; deCima: boolean; emCima: number; sobre: boolean }) {
  const { fecharJanela } = useMotor();
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    const anterior = document.activeElement as HTMLElement | null;
    if (!el.open) el.showModal();
    return () => { el.close(); if (anterior?.isConnected) anterior.focus(); };
  }, []);
  const cortina = !!janela.container;
  // Como na origem: a cortina desliza para fora, a janela some na hora.
  useLayoutEffect(() => {
    const el = ref.current;
    return () => { if (cortina) despedir(el, { transform: 'translateX(100%)' }, 320); };
  }, [cortina]);
  const fechar = () => fecharJanela(janela.class);
  return (
    <dialog ref={ref} className={`dialogo janela ${cortina ? 'cortina' : ''} ${cortina && sobre ? 'sobre-cortina' : ''}`} aria-label={janela.title ?? janela.class} style={{ width: medida(cortina ? janela.container_width : janela.window?.width), ...(cortina && emCima && { '--desvio': `${emCima * 20}px` }) }} onCancel={(e) => { e.preventDefault(); fechar(); }}>
      <header className="cartao-topo">
        <h2>{janela.title}</h2>
        <button type="button" className="botao-icone" aria-label={_t('Fechar janela')} onClick={fechar}><TIcon icone="fas:xmark" /></button>
      </header>
      <div className="cartao-corpo janela-corpo" style={{ height: medida(janela.window?.height) }}><Protecao key={janela.chave}><Desenho no={janela.tree} /></Protecao></div>
      {/* O que está fora do dialog fica atrás do fundo escuro. */}
      {deCima && <Avisos />}
    </dialog>
  );
}
