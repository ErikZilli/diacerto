// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM.
import { useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { textoDe } from '../../util/texto.ts';
import { Flutuante } from '../base/Flutuante.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { useForm } from '../form/EstadoDoForm.tsx';
import { filtroDe, useBuscaRapida } from './busca.ts';

interface Coluna {
  name: string; label: string; align?: 'left' | 'center' | 'right'; width?: string | number | null;
  sorted?: 'asc' | 'desc' | null; auto_hide?: number; visible?: boolean; action?: Acao | null; searchable?: boolean;
}
interface AcaoSimples { kind?: undefined; label: string; icon?: string; class?: string; use_button?: boolean }
interface ItemDoGrupo { label?: string; icon?: string; header?: string; separator?: boolean }
interface GrupoDeAcoes { kind: 'group'; label: string; icon?: string; class?: string; items: ItemDoGrupo[] }
interface Popover { title?: string; content?: Filho[]; side?: 'top' | 'bottom' | 'left' | 'right' }
interface Registro {
  kind?: undefined; id?: string | number; class?: string; cells: Record<string, Filho>; actions?: (Acao | null | (Acao | null)[])[];
  edits?: Record<string, { value: string; action: Acao }>; popover?: Popover | null; search_text?: string;
}
type Linha = Registro | { kind: 'group'; level: number; label: string } | { kind: 'subtotal'; level: number; cells: Record<string, Filho> };
interface Props {
  columns?: Coluna[]; actions?: (AcaoSimples | GrupoDeAcoes)[]; action_side?: 'left' | 'right'; rows?: Linha[];
  footer?: Record<string, Filho> | null; empty_message?: string | null; search_input?: string;
}

const ouvirJanela = (avisar: () => void) => {
  window.addEventListener('resize', avisar);
  return () => window.removeEventListener('resize', avisar);
};

/** Fica com os registros que servem e com os grupos que ainda têm algum. Subtotal some: ele somaria linhas escondidas. */
function filtrar(linhas: Linha[], serve: (r: Registro) => boolean): Linha[] {
  const saida: Linha[] = [];
  let menorNivelComLinha = -1; // nível até onde os grupos acima têm registro visível
  for (const l of linhas.toReversed()) {
    if (l.kind === 'subtotal') continue;
    if (l.kind === 'group') {
      if (menorNivelComLinha < l.level) continue;
      saida.push(l);
      menorNivelComLinha = l.level - 1;
    } else if (serve(l)) { saida.push(l); menorNivelComLinha = Infinity; }
  }
  return saida.reverse();
}

export function TDataGrid({ no }: { no: No }) {
  const { executar } = useMotor();
  const form = useForm()?.form;
  const p = (no.props ?? {}) as Props;
  const largura = useSyncExternalStore(ouvirJanela, () => window.innerWidth);
  const [buscas, setBuscas] = useState<Record<string, string>>({});
  const [editando, setEditando] = useState<string | null>(null);
  const [dica, setDica] = useState<{ popover: Popover; x: number; y: number; acima: boolean } | null>(null);
  const buscaRapida = useBuscaRapida(p.search_input);

  const colunas = (p.columns ?? []).filter((c) => c.visible !== false && !(c.auto_hide && largura <= c.auto_hide));
  const acoes = p.actions ?? [];
  const aDireita = p.action_side === 'right';
  const total = colunas.length + (acoes.length ? 1 : 0);
  const filtros = colunas.filter((c) => c.searchable && buscas[c.name]?.trim()).map((c) => [c.name, filtroDe(buscas[c.name]!)] as const);
  const serve = (r: Registro) => buscaRapida(r.search_text ?? '') && filtros.every(([n, f]) => f(textoDe(r.cells[n])));
  const filtrando = filtros.length > 0 || !buscaRapida('');
  const linhas = filtrando ? filtrar(p.rows ?? [], serve) : p.rows ?? [];

  const comAcoes = (celulas: ReactNode, doLado: ReactNode) => <>{!aDireita && doLado}{celulas}{aDireita && doLado}</>;
  const vaziaDasAcoes = acoes.length > 0 && <td />;
  const celulas = (cells: Record<string, Filho>) => colunas.map((c) => <td key={c.name} className={`al-${c.align ?? 'left'}`}><Filhos nos={[cells[c.name] ?? null]} /></td>);

  const mostrarDica = (el: HTMLElement, popover: Popover | null | undefined, x?: number) => {
    if (!popover) return;
    const r = el.getBoundingClientRect();
    const meio = popover.side === 'left' ? r.left : popover.side === 'right' ? r.right : x ?? r.left + r.width / 2;
    const acima = popover.side !== 'bottom' && r.top > 160;
    setDica({ popover, x: Math.max(150, Math.min(meio, window.innerWidth - 150)), y: acima ? r.top - 6 : r.bottom + 6, acima });
  };

  const botoes = (l: Registro) => acoes.map((a, j) => {
    const acao = l.actions?.[j];
    if (a.kind === 'group') {
      const destinos = Array.isArray(acao) ? acao : [];
      if (!destinos.some(Boolean)) return null;
      return (
        <Flutuante key={j} fecharAoEscolher className={`botao ${a.class ?? ''}`} botao={<><TIcon icone={a.icon} />{a.label}<TIcon icone="fas:chevron-down" className="seta" /></>}>
          <ul className="menu-lista">
            {a.items.map((item, n) => {
              const destino = destinos[n];
              if (item.separator) return <li key={n}><hr /></li>;
              if (item.header) return <li key={n} className="menu-secao">{item.header}</li>;
              return destino && <li key={n}><button type="button" disabled={destino.disabled} onClick={() => void executar(destino, form)}><TIcon icone={item.icon} /><span className="menu-texto">{item.label}</span></button></li>;
            })}
          </ul>
        </Flutuante>
      );
    }
    return acao && !Array.isArray(acao) && (
      <button key={j} type="button" className={`${a.use_button ? 'botao' : 'botao-icone'} ${a.class ?? ''}`} title={a.label}
        aria-label={a.label} disabled={acao.disabled} onClick={() => void executar(acao, form)}>
        <TIcon icone={a.icon} />{a.use_button && a.label}
      </button>
    );
  });

  const desenharLinha = (l: Linha, i: number) => {
    if (l.kind === 'group') return <tr key={`g${i}`} className={`grupo nivel-${l.level}`}><th scope="rowgroup" role="rowheader" colSpan={total}>{l.label}</th></tr>;
    if (l.kind === 'subtotal') return <tr key={`s${i}`} className="subtotal">{comAcoes(celulas(l.cells), vaziaDasAcoes)}</tr>;
    const chave = String(l.id ?? i);
    return (
      <tr key={chave} className={l.class} {...(l.popover && {
        onMouseEnter: (e: React.MouseEvent<HTMLElement>) => mostrarDica(e.currentTarget, l.popover, e.clientX), onMouseLeave: () => setDica(null),
        onFocus: (e: React.FocusEvent<HTMLElement>) => mostrarDica(e.currentTarget, l.popover), onBlur: () => setDica(null),
      })}>
        {comAcoes(colunas.map((c) => {
          const edicao = l.edits?.[c.name];
          const conteudo = <Filhos nos={[l.cells[c.name] ?? null]} />;
          const id = `${chave}/${c.name}`;
          return (
            <td key={c.name} className={`al-${c.align ?? 'left'}`}>
              {!edicao ? conteudo : editando === id
                ? <EditorDaCelula rotulo={c.label} valor={edicao.value} fechar={(value) => {
                    setEditando(null);
                    if (value !== null) void executar({ ...edicao.action, params: { ...edicao.action.params, field: c.name, value } }, form);
                  }} />
                : <button type="button" className="celula-editavel" title="Clique para editar" aria-label={`Editar ${c.label}: ${textoDe(l.cells[c.name])}`} onClick={() => setEditando(id)}>{conteudo}<TIcon icone="fas:pen gray" /></button>}
            </td>
          );
        }), acoes.length > 0 && <td className="grade-acoes">{botoes(l)}</td>)}
      </tr>
    );
  };

  return (
    <div className="grade-rolagem" id={no.id} onScroll={() => setDica(null)}>
      <table className="tabela">
        <thead>
          <tr>
            {comAcoes(colunas.map((c) => (
              <th key={c.name} scope="col" className={`al-${c.align ?? 'left'}`} style={c.width ? { width: c.width } : undefined}
                aria-sort={c.sorted ? (c.sorted === 'asc' ? 'ascending' : 'descending') : undefined}>
                {c.action
                  ? <button type="button" disabled={c.action.disabled} onClick={() => void executar(c.action, form)}>
                      {c.label}{c.sorted && <TIcon icone={c.sorted === 'asc' ? 'fas:caret-up gray' : 'fas:caret-down gray'} />}
                    </button>
                  : c.label}
                {c.searchable && <input type="search" className="entrada busca-na-coluna" aria-label={`Buscar em ${c.label}`} placeholder="Buscar" value={buscas[c.name] ?? ''}
                  onChange={(e) => setBuscas({ ...buscas, [c.name]: e.target.value })} onKeyDown={(e) => { if (e.key === 'Enter') e.preventDefault(); }} />}
              </th>
            )), acoes.length > 0 && <th className="grade-acoes"><span className="so-leitor">Ações</span></th>)}
          </tr>
        </thead>
        <tbody>
          {linhas.map(desenharLinha)}
          {!linhas.length && (
            <tr><td className="vazio" colSpan={total}>
              {filtrando ? 'Nenhum registro desta página tem esse texto.' : p.empty_message ?? 'Nenhum registro encontrado. Mude o filtro e busque de novo.'}
            </td></tr>
          )}
        </tbody>
        {p.footer && linhas.length > 0 && <tfoot><tr>{comAcoes(celulas(p.footer), vaziaDasAcoes)}</tr></tfoot>}
      </table>
      {dica && (
        <div role="tooltip" className={`balao ${dica.acima ? 'acima' : ''}`} style={{ left: dica.x, top: dica.y }}>
          {dica.popover.title && <strong>{dica.popover.title}</strong>}
          <div><Filhos nos={dica.popover.content} /></div>
        </div>
      )}
    </div>
  );
}

/** Enter ou sair grava; Esc desiste. Valor igual ao de antes não vai ao servidor. */
function EditorDaCelula({ rotulo, valor, fechar }: { rotulo: string; valor: string; fechar: (valor: string | null) => void }) {
  const [texto, setTexto] = useState(valor);
  const terminou = useRef(false);
  const terminar = (v: string | null) => {
    if (terminou.current) return;
    terminou.current = true;
    fechar(v === valor ? null : v);
  };
  return (
    <input className="entrada" aria-label={rotulo} autoFocus value={texto} onFocus={(e) => e.target.select()} onChange={(e) => setTexto(e.target.value)} onBlur={() => terminar(texto)}
      onKeyDown={(e) => {
        if (e.key === 'Enter') { e.preventDefault(); terminar(texto); }
        if (e.key === 'Escape') { e.preventDefault(); terminar(null); }
      }} />
  );
}
