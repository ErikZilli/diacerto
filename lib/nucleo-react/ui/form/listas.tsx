// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TArrowStep, TSortList e TCheckList.
import { useMemo, useRef } from 'react';
import type { Acao, Filho, ItemDeCombo, No } from '../../engine/contrato.ts';
import { textoDe } from '../../util/texto.ts';
import { moverPara, pegar, receber } from '../base/arrastar.ts';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { CaixaDoCampo, lista, medida, texto, useCampo } from './TField.tsx';
import { _t } from '../../util/idioma.ts';

export function TArrowStep({ no }: { no: No }) {
  const p = (no.props ?? {}) as {
    items?: [string | number, string, string?][]; action?: Acao; hide_text?: boolean; height?: string | number;
    filled_color?: string; filled_font_color?: string; unfilled_color?: string; unfilled_font_color?: string;
  };
  const c = useCampo(no);
  const itens = p.items ?? [];
  const atual = itens.findIndex(([k]) => String(k) === c.valor);
  return (
    <CaixaDoCampo {...c}>
      <ol className="etapas" id={c.id} tabIndex={-1} aria-label={c.rotulo}>
        {itens.map(([k, titulo, cor], i) => {
          const cheia = i <= atual;
          return (
            <li key={k}>
              <button type="button" className={cheia ? 'cheia' : ''} aria-current={i === atual ? 'step' : undefined} aria-label={titulo} title={titulo} disabled={c.travado || !p.action}
                style={{ height: medida(p.height), background: cheia ? cor || p.filled_color : p.unfilled_color, color: cheia ? p.filled_font_color : p.unfilled_font_color }}
                onClick={() => { c.mudar(String(k)); c.acionar(p.action, { key: String(k), value: titulo }); }}>
                {p.hide_text ? i + 1 : titulo}
              </button>
            </li>
          );
        })}
      </ol>
    </CaixaDoCampo>
  );
}

export function TSortList({ no }: { no: No }) {
  const p = (no.props ?? {}) as { items?: ItemDeCombo[]; orientation?: 'vertical' | 'horizontal'; limit?: number; connected_to?: string[]; item_icon?: string };
  const ler = useMemo(() => (v: unknown) => (v === undefined ? (p.items ?? []).map(([k]) => String(k)) : lista(v)), [p.items]);
  const c = useCampo(no, { ler, extras: { itens: p.items, itensSaoValor: true, limite: p.limit, rotulo: texto(no.props?.nome_do_rotulo) || texto(no.props?.label), mudou: () => c.aoMudar() } });
  const { form, nome, valores } = c;
  const ligadas = p.connected_to ?? [];
  const horizontal = p.orientation === 'horizontal';

  // O item pode ter vindo de outra lista, então o rótulo é procurado em todas as ligadas.
  const rotulos = useRef(new Map<string, string>());
  for (const [k, r] of [...ligadas.flatMap((n) => form?.itensDe(n) ?? []), ...c.itens(p.items)]) rotulos.current.set(String(k), r);
  const rotuloDe = (k: string) => rotulos.current.get(k) ?? k;

  const extrasDe = (n: string) => form?.campos.get(n)?.extras?.current;
  const valoresDe = (n: string) => lista(form?.campos.get(n)?.valor);
  const cheia = (n: string) => { const max = extrasDe(n)?.limite; return !!max && valoresDe(n).length >= max; };
  const ordenar = (de: number, para: number) => { if (de !== para && de >= 0) { c.mudar(moverPara(valores, de, para)); c.aoMudar(); } };
  const levar = (de: string, para: string, chave: string, posicao: number) => {
    if (!form || cheia(para)) return;
    form.mudar(de, valoresDe(de).filter((v) => v !== chave));
    form.mudar(para, valoresDe(para).toSpliced(posicao, 0, chave));
    extrasDe(de)?.mudou?.();
    extrasDe(para)?.mudou?.();
  };
  const alvo = (posicao: number) => (c.travado ? {} : receber([nome, ...ligadas], (de, chave) => {
    if (de === nome) ordenar(valores.indexOf(chave), Math.min(posicao, valores.length - 1));
    else levar(de, nome, chave, posicao);
  }));

  return (
    <CaixaDoCampo {...c}>
      <ul id={c.id} tabIndex={-1} aria-label={c.rotulo} className={`ordenavel ${horizontal ? 'horizontal' : ''}`} {...alvo(valores.length)}>
        {valores.map((k, i) => (
          <li key={k} {...(!c.travado && pegar(nome, k))} {...alvo(i)}>
            <TIcon icone={p.item_icon ?? 'fas:grip-vertical gray'} /><span>{rotuloDe(k)}</span>
            {!c.travado && (
              <>
                <button type="button" aria-label={_t('Subir ^1', rotuloDe(k))} disabled={i === 0} onClick={() => ordenar(i, i - 1)}><TIcon icone={horizontal ? 'fas:chevron-left' : 'fas:chevron-up'} /></button>
                <button type="button" aria-label={_t('Descer ^1', rotuloDe(k))} disabled={i === valores.length - 1} onClick={() => ordenar(i, i + 1)}><TIcon icone={horizontal ? 'fas:chevron-right' : 'fas:chevron-down'} /></button>
                {ligadas.map((n) => {
                  const dica = _t('Mover ^1 para ^2', rotuloDe(k), extrasDe(n)?.rotulo || n);
                  return <button key={n} type="button" aria-label={dica} title={dica} disabled={cheia(n)} onClick={() => levar(nome, n, k, valoresDe(n).length)}><TIcon icone="fas:right-left" /></button>;
                })}
              </>
            )}
          </li>
        ))}
        {!valores.length && <li className="vazio">{_t('Nenhum item.')}</li>}
      </ul>
    </CaixaDoCampo>
  );
}

interface ColunaDaLista { name: string; label: string; align?: string; width?: string | number | null }
export function TCheckList({ no }: { no: No }) {
  const p = (no.props ?? {}) as { columns?: ColunaDaLista[]; rows?: { id: string | number; cells: Record<string, Filho> }[]; check_all?: boolean; height?: string | number; select_action?: Acao };
  const colunas = p.columns ?? [];
  const linhas = p.rows ?? [];
  const ids = linhas.map((l) => String(l.id));
  const c = useCampo(no, { ler: lista, extras: { chaves: () => ids } });
  const todos = ids.length > 0 && ids.every((id) => c.valores.includes(id));
  const alternar = (id: string) => {
    const novos = c.valores.includes(id) ? c.valores.filter((v) => v !== id) : [...c.valores, id];
    c.mudar(ids.filter((x) => novos.includes(x)));
    c.acionar(p.select_action, { key: id });
  };
  return (
    <CaixaDoCampo {...c}>
      <div className="grade-rolagem lista-de-marcar" id={c.id} tabIndex={-1} role="group" aria-label={c.rotulo} style={{ maxHeight: medida(p.height) }}>
        <table className="tabela">
          <thead><tr>
            <th className="grade-marca">{p.check_all !== false && <input type="checkbox" aria-label={_t('Marcar todos')} checked={todos} disabled={c.travado || !ids.length} onChange={() => { c.mudar(todos ? [] : ids); c.acionar(p.select_action); }} />}</th>
            {colunas.map((col) => <th key={col.name} scope="col" className={`al-${col.align ?? 'left'}`} style={{ width: medida(col.width) }}>{col.label}</th>)}
          </tr></thead>
          <tbody>
            {linhas.map((l) => (
              <tr key={l.id} onClick={(e) => { if (!c.travado && !(e.target as HTMLElement).closest('input, a, button')) alternar(String(l.id)); }}>
                <td className="grade-marca"><input type="checkbox" aria-label={textoDe(l.cells[colunas[0]?.name ?? '']) || String(l.id)} checked={c.valores.includes(String(l.id))} disabled={c.travado} onChange={() => alternar(String(l.id))} /></td>
                {colunas.map((col) => <td key={col.name} className={`al-${col.align ?? 'left'}`}><Filhos nos={[l.cells[col.name] ?? null]} /></td>)}
              </tr>
            ))}
            {!linhas.length && <tr><td className="vazio" colSpan={colunas.length + 1}>{_t('Nenhum registro encontrado.')}</td></tr>}
          </tbody>
        </table>
      </div>
    </CaixaDoCampo>
  );
}
