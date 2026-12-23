// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TTimeline e TTreeView.
import { useState } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { medida } from '../form/TField.tsx';

interface Momento { id: string | number; title?: string; children?: Filho[]; label?: string; time?: string; icon?: string; align?: 'left' | 'right'; actions?: ({ label: string; icon?: string; class?: string; action: Acao } | null)[] }

export function TTimeline({ no }: { no: No }) {
  const { executar } = useMotor();
  const p = (no.props ?? {}) as { items?: Momento[]; both_sides?: boolean; final_icon?: string };
  const itens = p.items ?? [];
  return (
    <ol id={no.id} className={`linha-do-tempo ${p.both_sides ? 'dois-lados' : ''}`}>
      {itens.flatMap((m, i) => {
        const acoes = m.actions?.filter((a) => a !== null) ?? [];
        return [
          m.label && m.label !== itens[i - 1]?.label && <li key={`d${i}`} className="tempo-data"><span>{m.label}</span></li>,
          <li key={m.id} className={`tempo-item ${m.align === 'right' ? 'direita' : ''}`}>
            <span className="tempo-icone"><TIcon icone={m.icon ?? 'fas:circle'} /></span>
            <div className="cartao">
              {(m.title || m.time) && <header><h3>{m.title}</h3>{m.time && <span><TIcon icone="far:clock" />{m.time}</span>}</header>}
              {!!m.children?.length && <div><Filhos nos={m.children} /></div>}
              {!!acoes.length && <footer className="acoes">{acoes.map((a, n) => <button key={n} type="button" className={`botao ${a.class ?? ''}`} disabled={a.action.disabled} onClick={() => void executar(a.action)}><TIcon icone={a.icon} />{a.label}</button>)}</footer>}
            </div>
          </li>,
        ];
      })}
      {p.final_icon && <li className="tempo-item fim"><span className="tempo-icone"><TIcon icone={p.final_icon} /></span></li>}
    </ol>
  );
}

interface Galho { key?: string | number; label?: string; icon?: string; items?: Galho[]; children?: Filho[] }
interface PropsDaArvore { items?: Galho[]; collapsed?: boolean; width?: string | number; item_icon?: string; item_action?: Acao }

export function TTreeView({ no }: { no: No }) {
  const p = (no.props ?? {}) as PropsDaArvore;
  return <ul id={no.id} className="arvore" style={{ width: medida(p.width) }}>{p.items?.map((g, i) => <Ramo key={g.key ?? i} g={g} p={p} />)}</ul>;
}

function Ramo({ g, p }: { g: Galho; p: PropsDaArvore }) {
  const { executar } = useMotor();
  const [aberto, setAberto] = useState(!p.collapsed);
  if (g.children) return <li><Filhos nos={g.children} /></li>;
  if (g.items) {
    return (
      <li>
        <button type="button" aria-expanded={aberto} onClick={() => setAberto(!aberto)}><TIcon icone="fas:chevron-right gray" className="seta" /><TIcon icone={g.icon ?? (aberto ? 'fas:folder-open orange' : 'fas:folder orange')} />{g.label}</button>
        {aberto && <ul>{g.items.map((f, i) => <Ramo key={f.key ?? i} g={f} p={p} />)}</ul>}
      </li>
    );
  }
  const miolo = <><TIcon icone={g.icon ?? p.item_icon} />{g.label}</>;
  return (
    <li>
      {p.item_action
        ? <button type="button" className="folha" onClick={() => void executar({ ...p.item_action, params: { ...p.item_action!.params, key: g.key, value: g.label } })}>{miolo}</button>
        : <span className="folha">{miolo}</span>}
    </li>
  );
}
