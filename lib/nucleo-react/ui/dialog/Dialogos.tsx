// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TMessage e TQuestion: um diálogo por vez, na ordem em que o servidor mandou.
import { useEffect, useId, useLayoutEffect, useRef } from 'react';
import { useMotor, type Dialogo } from '../../engine/Motor.tsx';
import { despedir } from '../base/movimento.ts';
import { TIcon } from '../base/TIcon.tsx';
import { _t } from '../../util/idioma.ts';

const TITULOS = { info: 'Informação', warning: 'Aviso', error: 'Erro', question: 'Pergunta' };
const ICONES = { info: 'fas:circle-info blue', warning: 'fas:triangle-exclamation orange', error: 'fas:circle-xmark red', question: 'fas:circle-question blue' };

export function Dialogos({ centrados }: { centrados: boolean }) {
  const { dialogo } = useMotor();
  return dialogo && <Caixa key={dialogo.chave} dialogo={dialogo} centrado={centrados} />;
}

function Caixa({ dialogo: { comando, fechar }, centrado }: { dialogo: Dialogo; centrado: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useLayoutEffect(() => {
    const el = ref.current;
    return () => despedir(el, { opacity: 0, transform: 'translateY(-50px)' }, 300);
  }, []);
  const tipo = comando.command === 'question' ? 'question' : comando.kind;
  useEffect(() => {
    const el = ref.current!;
    const anterior = document.activeElement as HTMLElement | null;
    if (!el.open) el.showModal();
    return () => { el.close(); if (anterior?.isConnected) anterior.focus(); };
  }, []);
  return (
    <dialog ref={ref} className={`dialogo ${centrado ? 'centrado' : ''}`} aria-labelledby={`${id}t`} aria-describedby={`${id}m`}
      onCancel={(e) => { e.preventDefault(); fechar(comando.command === 'message' ? comando.action : null); }}>
      <header className="cartao-topo"><h2 id={`${id}t`}><TIcon icone={ICONES[tipo]} />{comando.title || _t(TITULOS[tipo])}</h2></header>
      <p className="cartao-corpo multilinha" id={`${id}m`}>{comando.text}</p>
      <footer className="cartao-pe">
        {comando.command === 'question' ? (
          <>
            <button type="button" className="botao" onClick={() => fechar(comando.action_no)}>{comando.label_no || _t('Não')}</button>
            <button type="button" className="botao btn-primary" autoFocus onClick={() => fechar(comando.action_yes)}>{comando.label_yes || _t('Sim')}</button>
          </>
        ) : <button type="button" className="botao btn-primary" autoFocus onClick={() => fechar(comando.action)}>OK</button>}
      </footer>
    </dialog>
  );
}
