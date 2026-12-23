// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { Acao, No } from '../../engine/contrato.ts';
import { chamarFuncao } from '../../engine/funcoes.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { urlSegura } from '../../util/url.ts';
import { Flutuante } from '../base/Flutuante.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { useForm } from '../form/EstadoDoForm.tsx';

export interface ItemDeAcao { kind?: 'action' | 'header' | 'separator'; label?: string; icon?: string; title?: string; action?: Acao | null; function?: string; url?: string; escolher?: () => void }

/** Lista de ações dentro de um painel que abre. */
export function ItensDeMenu({ itens }: { itens: ItemDeAcao[] }) {
  const { executar } = useMotor();
  const form = useForm()?.form;
  return (
    <ul className="menu-lista">
      {itens.map((i, n) => {
        if (i.kind === 'separator') return <li key={n}><hr /></li>;
        if (i.kind === 'header') return <li key={n} className="menu-secao">{i.label}</li>;
        const url = urlSegura(i.url);
        if (url) return <li key={n}><a href={url} title={i.title} target="_blank" rel="noopener noreferrer"><TIcon icone={i.icon} /><span className="menu-texto">{i.label}</span></a></li>;
        const escolher = () => { i.escolher?.(); if (i.function) chamarFuncao(i.function); void executar(i.action, form); };
        return <li key={n}><button type="button" title={i.title} disabled={i.action?.disabled} onClick={escolher}><TIcon icone={i.icon} /><span className="menu-texto">{i.label}</span></button></li>;
      })}
    </ul>
  );
}

export function TDropDown({ no }: { no: No }) {
  const p = (no.props ?? {}) as { label?: string; icon?: string; caret?: boolean; title?: string; class?: string; items?: ItemDeAcao[] };
  return (
    <Flutuante className={`botao ${p.class ?? ''}`} dica={p.title} rotulo={p.label ? undefined : p.title} fecharAoEscolher
      botao={<><TIcon icone={p.icon} />{p.label}{p.caret !== false && <TIcon icone="fas:chevron-down" className="seta" />}</>}>
      <ItensDeMenu itens={p.items ?? []} />
    </Flutuante>
  );
}
