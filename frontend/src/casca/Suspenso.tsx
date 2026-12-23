import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { Avisador as DadosDoAvisador } from '../engine/contrato.ts';
import { useMotor } from '../engine/Motor.tsx';
import { TIcon } from '../ui/base/TIcon.tsx';

/** Botão da barra que abre um cartão. Fecha com Esc, clique fora ou ao escolher um item. */
export function Suspenso({ rotulo, botao, className, children }: { rotulo: string; botao: ReactNode; className?: string; children: ReactNode }) {
  const [aberto, setAberto] = useState(false);
  const caixa = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: Event) => { if (!caixa.current?.contains(e.target as Node)) setAberto(false); };
    const esc = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      setAberto(false);
      caixa.current?.querySelector('button')?.focus();
    };
    document.addEventListener('pointerdown', fora);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('pointerdown', fora); document.removeEventListener('keydown', esc); };
  }, [aberto]);
  return (
    <span className="suspenso" ref={caixa}>
      <button type="button" className="barra-botao" aria-label={rotulo} aria-expanded={aberto} onClick={() => setAberto(!aberto)}>{botao}</button>
      {aberto && <div className={className} onClick={(e) => { if ((e.target as HTMLElement).closest('button')) setAberto(false); }}>{children}</div>}
    </span>
  );
}

export function Avisador({ rotulo, icone, vazio, dados }: { rotulo: string; icone: string; vazio: string; dados: DadosDoAvisador }) {
  const { executar } = useMotor();
  return (
    <Suspenso rotulo={`${rotulo}: ${dados.count}`} botao={<><TIcon icone={icone} />{dados.count > 0 && <span className="contador">{dados.count}</span>}</>}>
      {dados.items.map((n, i) => (
        <button key={i} type="button" onClick={() => void executar(n.action)}><TIcon icone={n.icon} /><b>{n.label}</b>{n.text && <><br /><small>{n.text}</small></>}</button>
      ))}
      {!dados.items.length && <p>{vazio}</p>}
      {!!dados.actions?.length && <hr />}
      {dados.actions?.map((a) => <button key={a.label} type="button" onClick={() => void executar(a.action)}><TIcon icone={a.icon} /> {a.label}</button>)}
    </Suspenso>
  );
}
