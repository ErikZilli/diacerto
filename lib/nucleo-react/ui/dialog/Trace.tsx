// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Painel Trace do rodapé (debug-panel da origem): o último pedido, o que foi junto e a saída do a_dump. Texto puro.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useMotor } from '../../engine/Motor.tsx';
import { _t } from '../../util/idioma.ts';
import { semSegredo } from '../../util/sigilo.ts';
import { despedir } from '../base/movimento.ts';
import { TIcon } from '../base/TIcon.tsx';

/** O painel costuma ir parar em print e em chamado: segredo não aparece nele. */
const escrever = (v: unknown) => JSON.stringify(semSegredo(v), null, 4);

type Aba = 'Pedido' | 'Dados' | 'Despejos';

export function Trace({ aberto, aoFechar }: { aberto: boolean; aoFechar: () => void }) {
  const { despejos, tirarDespejos } = useMotor();
  // Um despejo novo abre o painel sozinho.
  return (aberto || despejos.length > 0) && <Painel aoFechar={() => { tirarDespejos(); aoFechar(); }} />;
}

function Painel({ aoFechar }: { aoFechar: () => void }) {
  const { despejos, rastro } = useMotor();
  const [aba, setAba] = useState<Aba>('Pedido');
  const [deLado, setDeLado] = useState(false);
  const ref = useRef<HTMLElement>(null);
  const lado = useRef(deLado);
  lado.current = deLado;
  useEffect(() => { if (despejos.length) setAba('Despejos'); }, [despejos.length]);
  useLayoutEffect(() => {
    const el = ref.current;
    return () => despedir(el, { transform: lado.current ? 'translateX(-100%)' : 'translateY(100%)' }, 300);
  }, []);
  const { params, ...pedido } = rastro?.acao ?? {};
  return (
    <section ref={ref} className={`trace ${deLado ? 'de-lado' : ''}`} aria-label={_t('Depuração')} onKeyDown={(e) => { if (e.key === 'Escape') aoFechar(); }}>
      <header>
        {(['Pedido', 'Dados', 'Despejos'] as const).map((a) => <button key={a} type="button" className="trace-aba" aria-pressed={a === aba} onClick={() => setAba(a)}>{_t(a)}</button>)}
        <button type="button" className="trace-botao" aria-label={_t('Girar o painel')} title={_t('Girar o painel')} onClick={() => setDeLado(!deLado)}><TIcon icone="fas:rotate-left" /></button>
        <button type="button" className="trace-botao" aria-label={_t('Fechar')} title={_t('Fechar')} onClick={aoFechar}><TIcon icone="fas:xmark" /></button>
      </header>
      <div className="trace-corpo">
        {aba === 'Pedido' && <pre>{escrever(pedido)}</pre>}
        {aba === 'Dados' && <pre>{escrever({ params: params ?? {}, form: rastro?.form ?? null })}</pre>}
        {aba === 'Despejos' && despejos.map((d) => <div key={d.chave}><small>{d.time} {d.title}</small><pre>{d.text}</pre></div>)}
      </div>
    </section>
  );
}
