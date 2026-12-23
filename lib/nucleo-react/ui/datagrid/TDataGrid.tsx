// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import { useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import type { Acao, ComandoDeGrade, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { textoDe } from '../../util/texto.ts';
import { Flutuante } from '../base/Flutuante.tsx';
import { useBalao, type Popover } from '../base/balao.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { medida } from '../form/TField.tsx';
import { useForm } from '../form/EstadoDoForm.tsx';
import { filtroDe, useBuscaRapida } from './busca.ts';
import { _t } from '../../util/idioma.ts';

interface Coluna {
  name: string; label: string; align?: 'left' | 'center' | 'right'; width?: string | number | null;
  sorted?: 'asc' | 'desc' | null; auto_hide?: number; visible?: boolean; action?: Acao | null; searchable?: boolean;
}
interface AcaoSimples { kind?: undefined; label: string; icon?: string; class?: string; use_button?: boolean }
interface ItemDoGrupo { label?: string; icon?: string; header?: string; separator?: boolean }
interface GrupoDeAcoes { kind: 'group'; label: string; icon?: string; class?: string; items: ItemDoGrupo[] }
interface Registro {
  kind?: undefined; id?: string | number; class?: string; cells: Record<string, Filho>; actions?: (Acao | null | (Acao | null)[])[];
  edits?: Record<string, { value: string; action: Acao }>; popover?: Popover | null; search_text?: string;
}
type Linha = Registro | { kind: 'group'; level: number; label: string } | { kind: 'subtotal'; level: number; cells: Record<string, Filho> };
interface Props {
  columns?: Coluna[]; actions?: (AcaoSimples | GrupoDeAcoes)[]; action_side?: 'left' | 'right'; rows?: Linha[];
  footer?: Record<string, Filho> | null; empty_message?: string | null; search_input?: string; height?: string | number | null;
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

/** Grupo recolhido esconde o que vem dentro dele. O subtotal dele continua. */
function semFechados(linhas: Linha[], fechados: ReadonlySet<Linha>): Linha[] {
  if (!fechados.size) return linhas;
  let nivel = Infinity; // nível do grupo recolhido em que estamos
  return linhas.filter((l) => {
    if (l.kind === 'group' && l.level <= nivel) { nivel = fechados.has(l) ? l.level : Infinity; return true; }
    return nivel === Infinity || (l.kind === 'subtotal' && l.level <= nivel);
  });
}

function aplicarNaGrade(linhas: Linha[], { op, id, row }: ComandoDeGrade): Linha[] {
  const ehEla = (l: Linha) => !l.kind && String(l.id) === String(id);
  if (op === 'remove') return linhas.filter((l) => !ehEla(l));
  const nova = row as Registro | undefined;
  if (!nova) return linhas;
  return op === 'append' ? [...linhas, nova] : linhas.map((l) => (ehEla(l) ? nova : l));
}

export function TDataGrid({ no }: { no: No }) {
  const { executar, registrarGrade } = useMotor();
  const form = useForm()?.form;
  const p = (no.props ?? {}) as Props;
  const [origem, setOrigem] = useState(p.rows);
  const [registros, setRegistros] = useState(p.rows ?? []);
  if (origem !== p.rows) { setOrigem(p.rows); setRegistros(p.rows ?? []); }
  useEffect(() => (no.id ? registrarGrade(no.id, (c) => setRegistros((r) => aplicarNaGrade(r, c))) : undefined), [no.id, registrarGrade]);
  const largura = useSyncExternalStore(ouvirJanela, () => window.innerWidth);
  const [buscas, setBuscas] = useState<Record<string, string>>({});
  const [fechados, setFechados] = useState<ReadonlySet<Linha>>(new Set());
  const alternar = (g: Linha) => { const novos = new Set(fechados); if (!novos.delete(g)) novos.add(g); setFechados(novos); };
  const [editando, setEditando] = useState<string | null>(null);
  const { prender, esconder, balao } = useBalao();
  const buscaRapida = useBuscaRapida(p.search_input);

  const colunas = (p.columns ?? []).filter((c) => c.visible !== false && !(c.auto_hide && largura <= c.auto_hide));
  const acoes = p.actions ?? [];
  const aDireita = p.action_side === 'right';
  const total = colunas.length + (acoes.length ? 1 : 0);
  const filtros = colunas.filter((c) => c.searchable && buscas[c.name]?.trim()).map((c) => [c.name, filtroDe(buscas[c.name]!)] as const);
  const serve = (r: Registro) => buscaRapida(r.search_text ?? '') && filtros.every(([n, f]) => f(textoDe(r.cells[n])));
  const filtrando = filtros.length > 0 || !buscaRapida('');
  const linhas = semFechados(filtrando ? filtrar(registros, serve) : registros, fechados);

  const comAcoes = (celulas: ReactNode, doLado: ReactNode) => <>{!aDireita && doLado}{celulas}{aDireita && doLado}</>;
  const vaziaDasAcoes = acoes.length > 0 && <td />;
  const celulas = (cells: Record<string, Filho>) => colunas.map((c) => <td key={c.name} className={`al-${c.align ?? 'left'}`}><Filhos nos={[cells[c.name] ?? null]} /></td>);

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
    if (l.kind === 'group') return <tr key={`g${i}`} className={`grupo nivel-${l.level}`}><th scope="rowgroup" role="rowheader" colSpan={total}><button type="button" aria-expanded={!fechados.has(l)} onClick={() => alternar(l)}><TIcon icone="fas:chevron-down" className="seta" />{l.label}</button></th></tr>;
    if (l.kind === 'subtotal') return <tr key={`s${i}`} className="subtotal">{comAcoes(celulas(l.cells), vaziaDasAcoes)}</tr>;
    const chave = String(l.id ?? i);
    return (
      <tr key={chave} className={l.class} {...prender(l.popover)}>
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
                : <button type="button" className="celula-editavel" title={_t('Clique para editar')} aria-label={_t('Editar ^1: ^2', c.label, textoDe(l.cells[c.name]))} onClick={() => setEditando(id)}>{conteudo}<TIcon icone="fas:pen gray" /></button>}
            </td>
          );
        }), acoes.length > 0 && <td className="grade-acoes">{botoes(l)}</td>)}
      </tr>
    );
  };

  return (
    <div className={`grade-rolagem ${p.height ? 'altura-fixa' : ''}`} id={no.id} tabIndex={p.height ? 0 : undefined} style={{ maxHeight: medida(p.height) }} onScroll={esconder}>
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
                {c.searchable && <input type="search" className="entrada busca-na-coluna" aria-label={_t('Buscar em ^1', c.label)} placeholder={_t('Buscar')} value={buscas[c.name] ?? ''}
                  onChange={(e) => setBuscas({ ...buscas, [c.name]: e.target.value })} onKeyDown={(e) => { if (e.key === 'Enter') e.preventDefault(); }} />}
              </th>
            )), acoes.length > 0 && <th className="grade-acoes"><span className="so-leitor">{_t('Ações')}</span></th>)}
          </tr>
        </thead>
        <tbody>
          {linhas.map(desenharLinha)}
          {!linhas.length && (
            <tr><td className="vazio" colSpan={total}>
              {filtrando ? _t('Nenhum registro desta página tem esse texto.') : p.empty_message ?? _t('Nenhum registro encontrado. Mude o filtro e busque de novo.')}
            </td></tr>
          )}
        </tbody>
        {p.footer && linhas.length > 0 && <tfoot><tr>{comAcoes(celulas(p.footer), vaziaDasAcoes)}</tr></tfoot>}
      </table>
      {balao}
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
