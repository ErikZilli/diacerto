// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// TBreadCrumb, TXMLBreadCrumb, TPageStep e TPillBar.
import type { Migalha, No } from '../../engine/contrato.ts';
import { LinkDeAcao } from '../base/LinkDeAcao.tsx';
import { _t } from '../../util/idioma.ts';

interface Props { items?: Migalha[]; selected?: string; selected_index?: number }
const ler = (no: No) => {
  const p = (no.props ?? {}) as Props;
  const itens = p.items ?? [];
  return { itens, atual: p.selected_index ?? itens.findIndex((i) => i.label === p.selected) };
};
function Rotulo({ item, atual }: { item: Migalha; atual?: 'page' | 'step' }) {
  return item.action ? <LinkDeAcao acao={item.action} aria-current={atual}>{item.label}</LinkDeAcao> : <span aria-current={atual}>{item.label}</span>;
}

export function TBreadCrumb({ no }: { no: No }) {
  const { itens, atual } = ler(no);
  const escolhido = atual < 0 ? itens.length - 1 : atual;
  return <nav id={no.id} aria-label={_t('Caminho')}><ol className="trilha solta">{itens.map((m, i) => <li key={i}><Rotulo item={m} atual={i === escolhido ? 'page' : undefined} /></li>)}</ol></nav>;
}

export function TPageStep({ no }: { no: No }) {
  const { itens, atual } = ler(no);
  return (
    <ol id={no.id} className="passos" aria-label={_t('Etapas')}>
      {itens.map((m, i) => <li key={i} className={i === atual ? 'atual' : i < atual ? 'completa' : ''}><i aria-hidden="true">{i < atual ? '✓' : i + 1}</i><Rotulo item={m} atual={i === atual ? 'step' : undefined} /></li>)}
    </ol>
  );
}

export function TPillBar({ no }: { no: No }) {
  const { itens, atual } = ler(no);
  return <ul id={no.id} className="pilulas">{itens.map((m, i) => <li key={i}><Rotulo item={m} atual={i === atual ? 'page' : undefined} /></li>)}</ul>;
}
