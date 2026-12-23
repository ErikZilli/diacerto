// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Menu da esquerda, em quantos níveis o menu.xml tiver. Com o menu mestre (generateMasterMenu do theme.js) há
// uma faixa com um botão por módulo, e ao lado só os itens do módulo escolhido.
import { useState, type ReactNode } from 'react';
import type { Casca, ItemDeMenu } from '../engine/contrato.ts';
import { useMotor } from '../engine/Motor.tsx';
import { LinkDeAcao } from '../ui/base/LinkDeAcao.tsx';
import { useRecolher } from '../ui/base/movimento.ts';
import { TIcon } from '../ui/base/TIcon.tsx';
import { semAcento } from '../util/texto.ts';
import { urlSegura } from '../util/url.ts';
import { Marca } from './Marca.tsx';
import { _t } from '../util/idioma.ts';

/** Do módulo até o item da tela. Primeiro a tela que é do próprio item, depois a que só o mantém aceso. */
export function caminhoNoMenu(menu: ItemDeMenu[], classe: string): ItemDeMenu[] | null {
  const procurar = (itens: ItemDeMenu[], serve: (i: ItemDeMenu) => boolean | undefined): ItemDeMenu[] | null => {
    for (const item of itens) {
      if (serve(item)) return [item];
      const dentro = item.items && procurar(item.items, serve);
      if (dentro) return [item, ...dentro];
    }
    return null;
  };
  return procurar(menu, (i) => i.action?.class === classe) ?? procurar(menu, (i) => i.related?.includes(classe));
}

function filtrar(itens: ItemDeMenu[], q: string): ItemDeMenu[] {
  return itens.flatMap((i) => {
    if (!i.items) return semAcento(i.label).includes(q) ? [i] : [];
    const dentro = filtrar(i.items, q);
    return dentro.length ? [{ ...i, items: dentro }] : [];
  });
}

interface Galho { itens: ItemDeMenu[]; nivel: number; chave: string; caminho: ItemDeMenu[]; buscando: boolean; abrirEmAba?: (item: ItemDeMenu) => void;
  abertos: Record<string, boolean>; mudar: (chave: string, aberto: boolean) => void }

function Item({ item, galho }: { item: ItemDeMenu; galho: Galho }) {
  const { nivel, caminho, abertos, mudar, buscando, abrirEmAba } = galho;
  const chave = `${galho.chave}/${item.label}`;
  const rosto = <><TIcon icone={item.icon} />{item.label}</>;
  if (item.items) {
    // o primeiro nível começa aberto; os de dentro, só no caminho da tela atual
    const aberto = buscando || (abertos[chave] ?? (nivel === 0 || caminho.includes(item)));
    return (
      <>
        <button type="button" aria-expanded={aberto} onClick={() => mudar(chave, !aberto)}>{rosto}<TIcon icone="fas:chevron-down" className="seta" /></button>
        <Submenu aberto={aberto}><Itens {...galho} itens={item.items} nivel={nivel + 1} chave={chave} /></Submenu>
      </>
    );
  }
  if (item.url) return <a href={urlSegura(item.url)} target="_blank" rel="noopener noreferrer">{rosto}<TIcon icone="fas:arrow-up-right-from-square" className="fora" /></a>;
  if (!item.action) return null;
  return (
    <>
      <LinkDeAcao acao={item.action} aria-current={caminho.at(-1) === item ? 'page' : undefined}>{rosto}</LinkDeAcao>
      {abrirEmAba && <button type="button" className="abrir-em-aba" aria-label={_t('Abrir ^1 em aba', item.label)} title={_t('Abrir em aba')} onClick={() => abrirEmAba(item)}><TIcon icone="fas:folder-plus" /></button>}
    </>
  );
}

const Itens = (galho: Galho) => galho.itens.map((i) => <li key={i.label}><Item item={i} galho={galho} /></li>);

function Submenu({ aberto, children }: { aberto: boolean; children: ReactNode }) {
  return <ul {...useRecolher<HTMLUListElement>(aberto)}>{children}</ul>;
}

export function Menu({ casca, classe, modo, acoes, abrirEmAba, aoEscolher }: {
  casca: Casca; classe: string; modo?: ReactNode; acoes?: ReactNode; abrirEmAba?: (item: ItemDeMenu) => void; aoEscolher?: () => void;
}) {
  const { executar } = useMotor();
  const [busca, setBusca] = useState('');
  const [abertos, setAbertos] = useState<Record<string, boolean>>({});
  const caminho = caminhoNoMenu(casca.menu, classe) ?? [];
  const mestre = !!casca.layout?.master_menu;
  // o módulo escolhido vale até a tela mudar para outro módulo
  const [escolhido, setEscolhido] = useState<{ modulo: ItemDeMenu | undefined; classe: string } | null>(null);
  const modulo = (escolhido?.classe === classe ? escolhido.modulo : caminho[0]) ?? casca.menu.find((i) => i.items);
  const q = semAcento(busca.trim());
  const itens = q ? filtrar(casca.menu, q) : casca.menu;
  const galho = { chave: '', caminho, buscando: !!q, abertos, abrirEmAba, mudar: (chave: string, aberto: boolean) => setAbertos({ ...abertos, [chave]: aberto }) };
  const emModulo = mestre && !q;

  const corpo = (
    <div className="lateral-corpo">
      <div className="marca">{!mestre && <Marca />}{casca.app.name}</div>
      <div className="menu-titulo"><p>{emModulo && modulo ? modulo.label : 'MENU'}</p>{modo}</div>
      <label className="menu-busca">
        <TIcon icone="fas:magnifying-glass" />
        <input type="search" placeholder={_t('Buscar no menu')} aria-label={_t('Buscar no menu')} value={busca} onChange={(e) => setBusca(e.target.value)} />
      </label>
      <nav aria-label={_t('Principal')} onClick={(e) => { if ((e.target as HTMLElement).closest('a')) aoEscolher?.(); }}>
        {emModulo
          ? <ul className="menu-grupo do-modulo"><Itens {...galho} itens={modulo?.items ?? []} nivel={1} chave={`/${modulo?.label}`} /></ul>
          : itens.map((i) => <div className="menu-grupo" key={i.label}><Item item={i} galho={{ ...galho, itens, nivel: 0 }} /></div>)}
        {!itens.length && !!q && <p className="menu-nota">{_t('Nada com esse nome.')}</p>}
      </nav>
      {casca.menu_note && <p className="menu-nota">{casca.menu_note}</p>}
    </div>
  );
  if (!mestre) return corpo;
  return (
    <>
      <div className="faixa">
        <span className="faixa-marca"><Marca /></span>
        <nav aria-label={_t('Módulos')}>
          {casca.menu.map((i) => {
            const rosto = <TIcon icone={i.icon ?? 'far:circle'} />;
            if (i.url) return <a key={i.label} href={urlSegura(i.url)} target="_blank" rel="noopener noreferrer" aria-label={i.label} title={i.label}>{rosto}</a>;
            return (
              <button key={i.label} type="button" aria-label={i.label} title={i.label} aria-pressed={i.items ? i === modulo : caminho[0] === i}
                onClick={() => { if (i.items) { setEscolhido({ modulo: i, classe }); setBusca(''); } else { void executar(i.action); aoEscolher?.(); } }}>{rosto}</button>
            );
          })}
        </nav>
        {acoes && <div className="faixa-acoes">{acoes}</div>}
      </div>
      {corpo}
    </>
  );
}
