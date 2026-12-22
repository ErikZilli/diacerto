import type { CSSProperties, MouseEvent, ReactNode } from 'react';
import type { Acao } from '../../engine/contrato.ts';
import { urlDaAcao } from '../../engine/endereco.ts';
import { useMotor } from '../../engine/Motor.tsx';

/** Link de verdade (abre em outra aba com Ctrl), mas o clique comum passa pelo motor. */
export function LinkDeAcao({ acao, children, ...resto }: { acao: Acao; children: ReactNode; className?: string; 'aria-current'?: 'page' | 'step'; style?: CSSProperties; title?: string; id?: string }) {
  const { executar } = useMotor();
  const clicar = (e: MouseEvent) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    void executar(acao);
  };
  if (acao.disabled) return <span {...resto} aria-disabled="true">{children}</span>;
  return <a href={urlDaAcao(acao)} onClick={clicar} {...resto}>{children}</a>;
}
