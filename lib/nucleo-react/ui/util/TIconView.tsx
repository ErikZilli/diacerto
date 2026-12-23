// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
import type { MouseEvent } from 'react';
import { GRAVA, type Acao, type Filho, type No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { pegar, receber } from '../base/arrastar.ts';
import { useBalao, type Popover } from '../base/balao.tsx';
import { Flutuante } from '../base/Flutuante.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { foraDeControle } from './TCardView.tsx';
import { ItensDeMenu, type ItemDeAcao } from './TDropDown.tsx';
import { _t } from '../../util/idioma.ts';

interface Item { id: string | number; icon?: string; label?: string; children?: Filho[]; info?: Record<string, unknown>; popover?: Popover | null; menu?: ItemDeAcao[]; drag?: boolean; drop?: boolean }
interface Props { items?: Item[]; double_click?: boolean; move_action?: Acao | null }
const GRUPO = 'icones';
const comPrefixo = (prefixo: string, info: Item['info']) => Object.fromEntries(Object.entries(info ?? {}).map(([k, v]) => [`${prefixo}_${k}`, v]));

export function TIconView({ no }: { no: No }) {
  const { executar } = useMotor();
  const { prender, balao } = useBalao();
  const p = (no.props ?? {}) as Props;
  const itens = p.items ?? [];
  const mover = (origem: Item | undefined, alvo: Item) => {
    if (origem && origem !== alvo) void executar({ ...p.move_action, ...GRAVA, params: { ...p.move_action!.params, ...comPrefixo('source', origem.info), ...comPrefixo('target', alvo.info) } });
  };
  // O botão direito abre o mesmo menu do botão de ações, que também serve ao teclado e ao toque.
  const abrirMenu = (e: MouseEvent<HTMLElement>) => {
    const botao = e.currentTarget.querySelector<HTMLButtonElement>(':scope > button');
    if (!botao) return;
    e.preventDefault();
    if (botao.getAttribute('aria-expanded') === 'false') botao.click();
  };
  return (
    <>
      <ul id={no.id} className="icones">
        {itens.map((i) => {
          const primeira = i.menu?.find((m) => m.action)?.action;
          const destinos = p.move_action && i.drag ? itens.filter((d) => d.drop && d !== i) : [];
          const menu: ItemDeAcao[] = [...(i.menu ?? []), ...(destinos.length ? [{ kind: 'header' as const, label: _t('Mover para') }] : []),
            ...destinos.map((d) => ({ label: d.label ?? String(d.id), icon: d.icon, escolher: () => mover(i, d) }))];
          return (
            <li key={i.id} {...prender(i.popover)} onContextMenu={abrirMenu} onDoubleClick={p.double_click && primeira ? foraDeControle(() => void executar(primeira)) : undefined}
              {...(p.move_action && i.drag && pegar(GRUPO, String(i.id)))} {...(p.move_action && i.drop && receber([GRUPO], (_, id) => mover(itens.find((x) => String(x.id) === id), i)))}>
              {i.children?.length ? <Filhos nos={i.children} /> : <><TIcon icone={i.icon} className="icone-grande" /><span>{i.label}</span></>}
              {!!menu.length && <Flutuante className="botao-interno" rotulo={_t('Ações de ^1', i.label ?? i.id)} fecharAoEscolher botao={<TIcon icone="fas:ellipsis-vertical" />}><ItensDeMenu itens={menu} /></Flutuante>}
            </li>
          );
        })}
      </ul>
      {balao}
    </>
  );
}
