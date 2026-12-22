// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useId, useState } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { Filhos } from '../Desenho.tsx';
import { useForm } from '../form/EstadoDoForm.tsx';
import { Abas, painelDaAba } from './Abas.tsx';

interface Props { pages?: { title: string; children?: Filho[] }[]; current_page?: number; tabs_visible?: boolean; tabs_sensitive?: boolean; tab_action?: Acao }

export function TNotebook({ no }: { no: No }) {
  const { executar } = useMotor();
  const form = useForm()?.form;
  const p = (no.props ?? {}) as Props;
  const base = useId();
  const [atual, setAtual] = useState(p.current_page ?? 0);
  const paginas = p.pages ?? [];
  const mudar = (i: number) => {
    setAtual(i);
    if (p.tab_action) void executar({ ...p.tab_action, params: { ...p.tab_action.params, current_page: i } }, form);
  };
  return (
    <section className="cartao" id={no.id}>
      {p.tabs_visible !== false && <Abas base={base} titulos={paginas.map((x) => x.title)} atual={atual} travadas={p.tabs_sensitive === false} mudar={mudar} />}
      {paginas.map((pagina, i) => (
        <div key={i} className="cartao-corpo" {...painelDaAba(base, i, atual)}><Filhos nos={pagina.children} /></div>
      ))}
    </section>
  );
}
