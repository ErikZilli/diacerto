// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useId, useState, type CSSProperties } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { Filhos } from '../Desenho.tsx';
import { useForm } from '../form/EstadoDoForm.tsx';
import { Abas, painelDaAba } from './Abas.tsx';

interface Props { pages?: { title: string; children?: Filho[] }[]; current_page?: number; tabs_visible?: boolean; tabs_sensitive?: boolean; tab_action?: Acao; pills?: boolean; direction?: 'left' | 'right' | 'below'; divisions?: [number, number] }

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
  const lado = p.tabs_visible !== false && (p.direction === 'left' || p.direction === 'right') ? p.direction : null;
  const [abas, conteudo] = (p.divisions ?? [2, 10]).map((n) => `minmax(0, ${Number(n) || 1}fr)`);
  const colunas = lado && ({ '--colunas': lado === 'left' ? `${abas} ${conteudo}` : `${conteudo} ${abas}` } as CSSProperties);
  return (
    <section className={`cartao ${p.direction ? `abas-${p.direction}` : ''}`} id={no.id} style={colunas ?? undefined}>
      {p.tabs_visible !== false && <Abas base={base} titulos={paginas.map((x) => x.title)} atual={atual} travadas={p.tabs_sensitive === false} pilulas={p.pills} vertical={!!lado} mudar={mudar} />}
      <div className="abas-paineis">
        {paginas.map((pagina, i) => (
          <div key={i} className="cartao-corpo" {...painelDaAba(base, i, atual)}><Filhos nos={pagina.children} /></div>
        ))}
      </div>
    </section>
  );
}
