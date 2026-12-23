// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Formulário em cartão centralizado, como os de entrar e trocar senha.
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { Desenho, Filhos } from '../Desenho.tsx';
import { Formulario } from './EstadoDoForm.tsx';
import { idDoCampo } from './TField.tsx';

type Linha = { kind: 'field'; label: string; field: No; floating?: boolean } | { kind: 'content'; children?: Filho[] };
interface Props { name?: string; title?: string; rows?: Linha[]; actions?: No[]; footer_actions?: No[] }

export function TModalForm({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const nome = p.name || 'my_form';
  const primeira = p.actions?.findIndex((a) => !(a.props?.action as Acao | undefined)?.disabled);
  return (
    <div id={no.id} className="form-central">
      <Formulario nome={nome} className="cartao">
        {p.title && <h2>{p.title}</h2>}
        {p.rows?.map((l, i) => (l.kind === 'content'
          ? <div key={i}><Filhos nos={l.children} /></div>
          : (
            <div key={i} className={`form-central-campo ${l.floating ? 'flutua' : ''}`}>
              <label htmlFor={idDoCampo(l.field, nome)} className={l.field.props?.required ? 'obrigatorio' : undefined}>{l.label}</label>
              <Desenho no={{ ...l.field, props: { ...l.field.props, nome_do_rotulo: l.label } }} />
            </div>
          )))}
        {!!p.actions?.length && <div className="form-central-acoes"><Filhos nos={p.actions.map((a, i) => ({ ...a, props: { class: 'btn-primary', ...a.props, principal: i === primeira } }))} /></div>}
        {!!p.footer_actions?.length && <footer className="form-central-acoes"><Filhos nos={p.footer_actions} /></footer>}
      </Formulario>
    </div>
  );
}
