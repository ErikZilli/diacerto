// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { useRecolher } from '../base/movimento.ts';
import { TIcon } from '../base/TIcon.tsx';
import { Abas, painelDaAba } from '../container/Abas.tsx';
import { Desenho, Filhos } from '../Desenho.tsx';
import { Formulario, useForm } from '../form/EstadoDoForm.tsx';
import { idDoCampo, texto } from '../form/TField.tsx';
import { _t } from '../../util/idioma.ts';

interface Linha { kind?: 'fields' | 'content'; layout?: string[] | null; slots: Filho[][]; id?: string; class?: string; hidden?: boolean }
interface Props {
  name?: string; title?: string; current_page?: number; field_sizes?: string | number | null; tab_action?: Acao | null;
  header_actions?: No[]; pages?: { title: string | null; rows?: Linha[] }[]; actions?: No[];
  /** Botão no topo que mostra e recolhe o corpo e o rodapé. */
  expandable?: { label?: string; icon?: string; start_hidden?: boolean } | null;
}

export function BootstrapFormBuilder({ no }: { no: No }) {
  const p = (no.props ?? {}) as Props;
  const primeira = p.actions?.findIndex((a) => a.type === 'TButton' && !(a.props?.action as Acao | undefined)?.disabled);
  const acoes = p.actions?.map((a, i) => (i === primeira ? { ...a, props: { ...a.props, principal: true } } : a));
  const aninhado = !!useForm();
  const idDoCorpo = useId();
  const [aberto, setAberto] = useState(!p.expandable?.start_hidden);
  const miolo = (
    <>
      <Corpo p={p} aberto={aberto} abrir={() => setAberto(true)} />
      {!!acoes?.length && <footer className="cartao-pe"><Filhos nos={aninhado ? p.actions : acoes} /></footer>}
    </>
  );
  return (
    <Formulario nome={p.name || 'my_form'} className={aninhado ? 'form-interno' : 'cartao'}>
      {(p.title || p.expandable || !!p.header_actions?.length) && (
        <header className="cartao-topo">
          <h2>{p.title}</h2>
          {(p.expandable || !!p.header_actions?.length) && (
            <div className="acoes">
              <Filhos nos={p.header_actions} />
              {p.expandable && <button type="button" className="botao" aria-expanded={aberto} aria-controls={idDoCorpo} onClick={() => setAberto(!aberto)}><TIcon icone={p.expandable.icon} />{p.expandable.label ?? _t('Expandir')}</button>}
            </div>
          )}
        </header>
      )}
      {p.expandable ? <div id={idDoCorpo} className="recolhivel" hidden={!aberto}>{miolo}</div> : miolo}
    </Formulario>
  );
}

function Corpo({ p, aberto, abrir }: { p: Props; aberto: boolean; abrir: () => void }) {
  const { executar } = useMotor();
  const form = useForm()!.form;
  const base = useId();
  const paginas = p.pages ?? [];
  const temAbas = paginas.some((x) => x.title);
  const [atual, setAtual] = useState(p.current_page ?? 0);

  // Erro em campo de outra aba ou de formulário recolhido: abre e só então dá o foco.
  const foco = form.foco;
  const aFocar = useRef<HTMLElement | null>(null);
  useEffect(() => {
    const campo = foco && document.getElementById(form.campos.get(foco.campo)?.id ?? '');
    const aba = campo ? paginas.findIndex((_, i) => document.getElementById(`${base}_painel_${i}`)?.contains(campo)) : -1;
    if (aba < 0) return;
    if (aba === atual && aberto) { campo!.focus(); return; }
    aFocar.current = campo;
    setAtual(aba);
    abrir();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- só reage a um novo pedido de foco
  }, [foco]);
  useEffect(() => { aFocar.current?.focus(); aFocar.current = null; }, [atual, aberto]);

  const mudar = (i: number) => {
    setAtual(i);
    if (p.tab_action) void executar({ ...p.tab_action, params: { ...p.tab_action.params, current_page: i } }, form);
  };
  return (
    <>
      {temAbas && <Abas base={base} titulos={paginas.map((x) => x.title ?? '')} atual={atual} mudar={mudar} />}
      {paginas.map((pagina, i) => (
        <div key={i} className="cartao-corpo linhas" {...(temAbas ? painelDaAba(base, i, atual) : { id: `${base}_painel_${i}` })}>
          {pagina.rows?.map((linha, j) => <LinhaDoForm key={linha.id ?? j} linha={linha} nomeDoForm={form.nome} tamanho={p.field_sizes} />)}
        </div>
      ))}
    </>
  );
}

const RECIPIENTES = new Set(['TElement', 'TPanelGroup', 'TNotebook', 'TVBox', 'THBox', 'TForm', 'BootstrapFormBuilder', 'TDataGrid', 'BootstrapDatagridWrapper', 'TButton', 'TLabel', 'THidden',
  'TAccordion', 'TExpander', 'TFrame', 'TPanel', 'TScroll', 'TTable', 'TTableRow', 'TTableCell', 'TPageFrame', 'TMenu', 'TMenuBar', 'TMenuItem', 'TFormSeparator', 'TModalForm']);
const ehNo = (f: Filho | undefined): f is No => typeof f === 'object' && f !== null;
const ehCampo = (f: Filho | undefined): f is No => ehNo(f) && !!f.props?.name && !RECIPIENTES.has(f.type);
const nomesDe = (nos: Filho[]): string[] => nos.flatMap((f) => (ehNo(f) ? [...(ehCampo(f) ? [texto(f.props?.name)] : []), ...nomesDe(f.children ?? [])] : []));
/** col-sm-4 vira 4 das 12 colunas. */
const colunas = (classe: string | undefined) => Number(/\bcol(?:-\w+)?-(\d+)\b/.exec(classe ?? '')?.[1] ?? 12);

function LinhaDoForm({ linha, nomeDoForm, tamanho }: { linha: Linha; nomeDoForm: string; tamanho?: string | number | null }) {
  const { slots, layout } = linha;
  const form = useForm()!.form;
  const chaveDosNomes = JSON.stringify(slots.flatMap(nomesDe));
  const nomes = useMemo(() => JSON.parse(chaveDosNomes) as string[], [chaveDosNomes]);
  useLayoutEffect(() => (nomes.length ? form.registrarLinha(nomes, !!linha.hidden) : undefined), [form, nomes, linha.hidden]);
  const escondida = form.escondidos[nomes[0] ?? ''] ?? linha.hidden;
  const soOculto = slots.every((s) => s.every((f) => ehNo(f) && f.type === 'THidden'));
  const pares = !layout && linha.kind !== 'content' && (slots.length === 2 || slots.length === 4);

  const recolher = useRecolher<HTMLDivElement>(!escondida && !soOculto, 200);

  // Liga cada rótulo sozinho ao campo do slot seguinte.
  const prontos = slots.map((slot) => [...slot]);
  prontos.forEach((slot, i) => {
    const rotulo = slot.length === 1 && ehNo(slot[0]) && slot[0].type === 'TLabel' ? slot[0] : null;
    const campos = rotulo ? (prontos[i + 1] ?? []).filter(ehCampo) : [];
    if (!rotulo || !campos.length || rotulo.props?.for) return;
    slot[0] = { ...rotulo, props: { ...rotulo.props, for: idDoCampo(campos[0]!, nomeDoForm), obrigatorio: campos.some((c) => c.props?.required) } };
  });
  const nomear = (slot: Filho[], i: number) => {
    let vistos = 0;
    const rotulo = prontos[i - 1]?.[0];
    const ligado = ehNo(rotulo) && rotulo.type === 'TLabel' && rotulo.props?.for;
    return slot.map((f): Filho => {
      if (!ehCampo(f)) return f;
      const semRotulo = vistos++ > 0 || !ligado;
      const nome = texto(f.props?.label) || (ligado ? texto(rotulo.props?.value) : '');
      return { ...f, props: { ...(tamanho && { size: tamanho }), ...f.props, ...(nome && { nome_do_rotulo: nome }), ...(semRotulo && nome && { rotulo_aria: nome }) } };
    });
  };

  return (
    <div {...recolher} id={linha.id} className={`linha ${pares ? `pares-${slots.length / 2}` : 'grade'} ${linha.class ?? ''}`}>
      {prontos.map((slot, i) => (
        <div key={i} className="slot" style={pares ? undefined : { gridColumn: `span ${layout ? colunas(layout[i]) : Math.max(1, Math.floor(12 / slots.length))}` }}>
          {nomear(slot, i).map((f, j) => (ehNo(f) ? <Desenho key={f.id ?? j} no={f} /> : <span key={j}>{f}</span>))}
        </div>
      ))}
    </div>
  );
}
