// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { MouseEvent } from 'react';
import type { Acao, Filho, No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { corSegura } from '../../util/estilo.ts';
import { textoDe } from '../../util/texto.ts';
import { Flutuante } from '../base/Flutuante.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { useBuscaRapida } from '../datagrid/busca.ts';
import { Desenho, Filhos } from '../Desenho.tsx';
import { useForm } from '../form/EstadoDoForm.tsx';
import { medida } from '../form/TField.tsx';
import { ItensDeMenu } from './TDropDown.tsx';
import { _t } from '../../util/idioma.ts';

interface Cartao { id: string | number; title?: Filho[]; children?: Filho[]; color?: string; search_text?: string; actions?: (Acao | null)[]; action_labels?: ({ label: string; icon?: string } | null)[] }
interface Props {
  items?: Cartao[]; actions?: { label: string; icon?: string; title?: string }[]; action_groups?: { title: string; icon?: string; actions: number[] }[]; use_button?: boolean;
  item_width?: string | number; item_height?: string | number; content_height?: string | number; item_class?: string;
  default_click?: { head?: boolean; body?: boolean } | null; search?: string; navigation?: No; empty_message?: string;
}

/** Clique no cartão só vale fora dos botões e links que ele já tem. */
export const foraDeControle = (fn: () => void) => (e: MouseEvent) => { if (!(e.target as HTMLElement).closest('a, button, input, select, textarea, label')) fn(); };

export function TCardView({ no }: { no: No }) {
  const { executar } = useMotor();
  const form = useForm()?.form;
  const p = (no.props ?? {}) as Props;
  const serve = useBuscaRapida(p.search);
  const agrupadas = new Set(p.action_groups?.flatMap((g) => g.actions));
  const itens = (p.items ?? []).filter((c) => serve(c.search_text ?? [...(c.title ?? []), ...(c.children ?? [])].map(textoDe).join(' ')));
  return (
    <div id={no.id} className="pilha">
      <ul className="cartoes" style={p.item_width ? { gridTemplateColumns: `repeat(auto-fill, minmax(min(100%, ${medida(p.item_width)}), 1fr))` } : undefined}>
        {itens.map((c) => {
          const primeira = c.actions?.find(Boolean);
          const clique = (parte: boolean | undefined) => (parte && primeira ? { className: 'clicavel', onClick: foraDeControle(() => void executar(primeira, form)) } : {});
          const acoes = (p.actions ?? []).map((a, i) => ({ ...a, ...c.action_labels?.[i] })); // com {campo}, cada cartão tem o seu nome
          const botoes = acoes.map((a, i) => {
            const acao = c.actions?.[i];
            return acao && !agrupadas.has(i) && (
              <button key={i} type="button" className={p.use_button ? 'botao' : 'botao-icone'} aria-label={a.label} title={a.title ?? a.label} disabled={acao.disabled} onClick={() => void executar(acao, form)}>
                <TIcon icone={a.icon} />{p.use_button && a.label}
              </button>
            );
          });
          const grupos = p.action_groups?.map((g) => ({ ...g, itens: g.actions.flatMap((i) => (c.actions?.[i] ? [{ ...acoes[i], action: c.actions[i] }] : [])) })).filter((g) => g.itens.length) ?? [];
          return (
            <li key={c.id} className={`cartao ${p.item_class ?? ''}`} style={{ borderTop: corSegura(c.color) && `3px solid ${corSegura(c.color)}`, minHeight: medida(p.item_height) }}>
              {!!c.title?.length && <header {...clique(p.default_click?.head)}><Filhos nos={c.title} /></header>}
              <div style={{ minHeight: medida(p.content_height) }} {...clique(p.default_click?.body)}><Filhos nos={c.children} /></div>
              {(botoes.some(Boolean) || !!grupos.length) && (
                <footer className="acoes">
                  {botoes}
                  {grupos.map((g) => <Flutuante key={g.title} fecharAoEscolher botao={<><TIcon icone={g.icon} />{g.title}<TIcon icone="fas:chevron-down" className="seta" /></>}><ItensDeMenu itens={g.itens} /></Flutuante>)}
                </footer>
              )}
            </li>
          );
        })}
      </ul>
      {!itens.length && <p className="cartao cartao-corpo vazio">{p.empty_message ?? _t('Nenhum registro encontrado.')}</p>}
      {p.navigation && <Desenho no={p.navigation} />}
    </div>
  );
}
