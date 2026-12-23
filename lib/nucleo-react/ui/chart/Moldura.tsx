// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Parte comum dos gráficos (TChartBase): título, legenda, dica, teclado e tabela com todos os valores.
import { useLayoutEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from 'react';
import type { No } from '../../engine/contrato.ts';
import { corSegura } from '../../util/estilo.ts';
import { TIcon } from '../base/TIcon.tsx';
import { formatar, MAXIMO_DE_SERIES, type Formato, type Valor } from './escala.ts';
import { _t } from '../../util/idioma.ts';

export interface Serie { name: string; data?: Valor[] }
export interface PropsDoGrafico extends Formato { title?: string; height?: number | string; colors?: string[]; x_labels?: (string | number)[]; y_label?: string; datasets?: Serie[] }

export const corDaSerie = (i: number, cores?: string[]): string => corSegura(cores?.[i]) ?? `var(--serie-${i + 1})`;
/** Largura aproximada de um texto do gráfico, para reservar espaço antes de desenhar. */
export const larguraDoTexto = (t: string): number => t.length * 7;

export function useLargura() {
  const ref = useRef<HTMLDivElement>(null);
  const [largura, setLargura] = useState(640);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const medir = () => { if (el.clientWidth) setLargura(el.clientWidth); };
    medir();
    const o = new ResizeObserver(medir);
    o.observe(el);
    return () => o.disconnect();
  }, []);
  return [ref, largura] as const;
}

export interface ItemDaLegenda { nome: string; cor: string; valor?: string }
export const Legenda = ({ itens, rotulo = _t('Séries') }: { itens: ItemDaLegenda[]; rotulo?: string }) => (
  <ul className="grafico-legenda" aria-label={rotulo}>{itens.map((i, n) => <li key={n}><i style={{ background: i.cor }} /><span>{i.nome}</span>{i.valor && <b>{i.valor}</b>}</li>)}</ul>
);

interface PropsDaMoldura { no: No; tabela: { colunas: string[]; linhas: { nome: string; valores: string[] }[] }; vazio: boolean; legenda?: ReactNode; aviso?: string; unidade?: string; children: ReactNode }

export function Moldura({ no, tabela, vazio, legenda, aviso, unidade, children }: PropsDaMoldura) {
  const [emTabela, setEmTabela] = useState(false);
  const titulo = no.props?.title as string | undefined;
  return (
    <figure id={no.id} className="grafico" aria-label={titulo ?? _t('Gráfico')}>
      <header>
        <div>{titulo && <figcaption>{titulo}</figcaption>}{unidade && <small>{unidade}</small>}</div>
        {!vazio && <button type="button" className="botao-texto" onClick={() => setEmTabela(!emTabela)}><TIcon icone={emTabela ? 'fas:chart-simple' : 'fas:table'} />{emTabela ? _t('Ver gráfico') : _t('Ver tabela')}</button>}
      </header>
      {vazio ? <p className="grafico-vazio">{_t('Sem dados para mostrar.')}</p> : emTabela ? (
        <div className="grade-rolagem">
          <table className="tabela">
            <thead><tr><td />{tabela.colunas.map((c, i) => <th key={i} scope="col" className="al-right">{c}</th>)}</tr></thead>
            <tbody>{tabela.linhas.map((l, i) => <tr key={i}><th scope="row" className="al-left">{l.nome}</th>{l.valores.map((v, j) => <td key={j} className="al-right">{v}</td>)}</tr>)}</tbody>
          </table>
        </div>
      ) : <>{legenda}{children}{aviso && <p className="grafico-aviso">{aviso}</p>}</>}
    </figure>
  );
}

/** Gráfico de séries sobre categorias: cuida da moldura, do ponto ativo e da dica. Quem chama só desenha. */
export function GraficoDeSeries({ no, acharIndice, altura, children }: {
  no: No; altura: number;
  acharIndice: (x: number, y: number, largura: number) => number;
  children: (p: { series: Serie[]; rotulos: string[]; largura: number; ativo: number | null }) => ReactNode;
}) {
  const p = (no.props ?? {}) as PropsDoGrafico;
  const todas = p.datasets ?? [];
  const series = todas.slice(0, MAXIMO_DE_SERIES);
  const total = Math.max(p.x_labels?.length ?? 0, ...todas.map((s) => s.data?.length ?? 0));
  const rotulos = Array.from({ length: total }, (_, i) => String(p.x_labels?.[i] ?? ''));
  const [ref, largura] = useLargura();
  const [ponto, setPonto] = useState<{ i: number; x: number | null; y: number } | null>(null);
  const legenda = series.map((s, i) => ({ nome: s.name, cor: corDaSerie(i, p.colors) }));

  const apontar = (e: PointerEvent<HTMLElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const i = acharIndice(e.clientX - r.left, e.clientY - r.top, largura);
    setPonto(i >= 0 && i < total ? { i, x: e.clientX - r.left, y: e.clientY - r.top } : null);
  };
  const teclar = (e: KeyboardEvent) => {
    const passo = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (e.key === 'Escape') return setPonto(null);
    if (!passo && e.key !== 'Home' && e.key !== 'End') return;
    e.preventDefault();
    const i = e.key === 'Home' ? 0 : e.key === 'End' ? total - 1 : Math.max(0, Math.min(total - 1, (ponto?.i ?? 0) + passo!));
    setPonto({ i, x: null, y: 0 });
  };
  const i = ponto?.i;
  return (
    <Moldura no={no} vazio={!todas.some((s) => s.data?.some((v) => v !== null && v !== undefined && v !== ''))} unidade={p.y_label} legenda={series.length > 1 && <Legenda itens={legenda} />}
      aviso={todas.length > series.length ? _t('O gráfico mostra ^1 de ^2 séries. A tabela tem todas.', series.length, todas.length) : undefined}
      tabela={{ colunas: todas.map((s) => s.name), linhas: rotulos.map((nome, n) => ({ nome, valores: todas.map((s) => formatar(s.data?.[n], p)) })) }}>
      <div ref={ref} className="grafico-area" style={{ height: altura }} role="group" tabIndex={0} aria-label={_t('^1: use as setas para ler os valores', p.title ?? _t('Gráfico'))}
        onPointerMove={apontar} onPointerDown={apontar} onPointerLeave={() => setPonto(null)} onFocus={() => setPonto((a) => a ?? { i: 0, x: null, y: 0 })} onBlur={() => setPonto(null)} onKeyDown={teclar}>
        <svg width={largura} height={altura} aria-hidden="true">{children({ series, rotulos, largura, ativo: i ?? null })}</svg>
        <div role="status" aria-label={_t('Valores')} className={`grafico-dica ${ponto ? '' : 'fora'}`}
          style={ponto?.x != null && ponto.x < largura / 2 ? { left: ponto.x + 14, top: Math.max(0, ponto.y - 20) } : { right: ponto?.x != null ? largura - ponto.x + 14 : 0, top: Math.max(0, (ponto?.y ?? 0) - 20) }}>
          {i !== undefined && <><strong>{rotulos[i]}</strong><ul>{series.map((s, n) => <li key={n}><i style={{ background: legenda[n]!.cor }} /><span>{s.name}</span><b>{formatar(s.data?.[i], p)}</b></li>)}</ul></>}
        </div>
      </div>
    </Moldura>
  );
}

/** Rótulos do eixo de categorias. Quando não cabem todos, mostra um a cada tantos. */
export function RotulosEmbaixo({ rotulos, x, espaco, y }: { rotulos: string[]; x: (i: number) => number; espaco: number; y: number }) {
  const cada = Math.max(1, Math.ceil((Math.max(...rotulos.map(larguraDoTexto)) + 10) / espaco));
  return rotulos.map((r, i) => (i % cada ? null : <text key={i} x={x(i)} y={y} textAnchor="middle">{r}</text>));
}
