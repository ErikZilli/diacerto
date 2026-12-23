// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
// Quadro de etapas. Muda na hora e avisa o servidor, que devolve reload quando recusa.
import { useId, useLayoutEffect, useRef, useState, type RefObject } from 'react';
import { GRAVA, type Acao, type Filho, type No } from '../../engine/contrato.ts';
import { useMotor } from '../../engine/Motor.tsx';
import { corSegura } from '../../util/estilo.ts';
import { moverPara, pegar, puxarRolagem, receber } from '../base/arrastar.ts';
import { Flutuante } from '../base/Flutuante.tsx';
import { TIcon } from '../base/TIcon.tsx';
import { Filhos } from '../Desenho.tsx';
import { medida } from '../form/TField.tsx';
import { ItensDeMenu, type ItemDeAcao } from './TDropDown.tsx';
import { _t } from '../../util/idioma.ts';

interface Cartao { id: string | number; title?: string; color?: string; children?: Filho[]; actions?: (Acao | null)[] }
interface Etapa { id: string | number; title: string; color?: string; items?: Cartao[]; actions?: ItemDeAcao[]; shortcuts?: ItemDeAcao[] }
interface Props {
  stages?: Etapa[]; item_actions?: { label: string; icon?: string; use_button?: boolean; class?: string }[]; item_drop_action?: Acao | null; stage_drop_action?: Acao | null;
  stage_height?: string | number; top_scrollbar?: boolean; drag_scroll?: boolean;
}

export function TKanban({ no }: { no: No }) {
  const { executar } = useMotor();
  const p = (no.props ?? {}) as Props;
  const grupo = useId();
  const [CARTAO, ETAPA] = [`${grupo}c`, `${grupo}e`];
  const [etapas, setEtapas] = useState(() => (p.stages ?? []).map((e) => ({ ...e, id: String(e.id), items: (e.items ?? []).map((c) => ({ ...c, id: String(c.id) })) })));
  const quadro = useRef<HTMLDivElement>(null);

  const avisar = (acao: Acao, id: string, stage_id: string, order: string[]) => void executar({ ...acao, ...GRAVA, params: { ...acao.params, id, key: id, stage_id, order } });
  /** `para` é a posição na etapa de destino; sem ela, vai para o fim. */
  const moverCartao = (id: string, etapaId: string, para?: number) => {
    const origem = etapas.find((e) => e.items.some((c) => c.id === id));
    const destino = etapas.find((e) => e.id === etapaId);
    if (!origem || !destino || !p.item_drop_action) return;
    const de = origem.items.findIndex((c) => c.id === id);
    const mesma = origem === destino;
    const novos = mesma ? moverPara(origem.items, de, para ?? origem.items.length - 1) : destino.items.toSpliced(para ?? destino.items.length, 0, origem.items[de]!);
    if (mesma && novos.every((c, i) => c === origem.items[i])) return;
    setEtapas(etapas.map((e) => (e === destino ? { ...e, items: novos } : e === origem ? { ...e, items: e.items.toSpliced(de, 1) } : e)));
    avisar(p.item_drop_action, id, etapaId, novos.map((c) => c.id));
  };
  const moverEtapa = (id: string, para: number) => {
    const de = etapas.findIndex((e) => e.id === id);
    if (de < 0 || de === para || !p.stage_drop_action) return;
    const novas = moverPara(etapas, de, para);
    setEtapas(novas);
    avisar(p.stage_drop_action, id, id, novas.map((e) => e.id));
  };

  const acoesDoCartao = (c: Cartao) => p.item_actions?.map((a, i) => {
    const acao = c.actions?.[i];
    return acao && (
      <button key={i} type="button" className={`${a.use_button ? 'botao' : 'botao-icone'} ${a.class ?? ''}`} aria-label={a.label} title={a.label} disabled={acao.disabled} onClick={() => void executar(acao)}>
        <TIcon icone={a.icon} />{a.use_button && a.label}
      </button>
    );
  });

  return (
    <div id={no.id} className="kanban-caixa">
      {p.top_scrollbar && <BarraDeCima quadro={quadro} />}
      <div ref={quadro} className={`kanban ${p.drag_scroll ? 'puxavel' : ''}`} onPointerDown={p.drag_scroll ? puxarRolagem : undefined}>
        {etapas.map((e, n) => {
          const menu: ItemDeAcao[] = [...(e.actions ?? []), ...(p.stage_drop_action ? [
            ...(n > 0 ? [{ label: _t('Mover para a esquerda'), icon: 'fas:arrow-left', escolher: () => moverEtapa(e.id, n - 1) }] : []),
            ...(n < etapas.length - 1 ? [{ label: _t('Mover para a direita'), icon: 'fas:arrow-right', escolher: () => moverEtapa(e.id, n + 1) }] : []),
          ] : [])];
          return (
            <section key={e.id} aria-label={e.title} style={{ backgroundColor: corSegura(e.color) }}
              {...receber([CARTAO, ETAPA], (de, id) => (de === CARTAO ? moverCartao(id, e.id) : moverEtapa(id, n)))}>
              <header className={p.stage_drop_action ? 'pegavel' : undefined} {...(p.stage_drop_action && pegar(ETAPA, e.id))}>
                <h3>{e.title}</h3><small>{e.items.length}</small>
                {!!menu.length && <Flutuante className="botao-interno" direita rotulo={_t('Ações de ^1', e.title)} fecharAoEscolher botao={<TIcon icone="fas:ellipsis" />}><ItensDeMenu itens={menu} /></Flutuante>}
              </header>
              <ul style={{ height: medida(p.stage_height) }}>
                {e.items.map((c, i) => {
                  const destinos: ItemDeAcao[] = [
                    ...(i > 0 ? [{ label: _t('Subir'), icon: 'fas:arrow-up', escolher: () => moverCartao(c.id, e.id, i - 1) }] : []),
                    ...(i < e.items.length - 1 ? [{ label: _t('Descer'), icon: 'fas:arrow-down', escolher: () => moverCartao(c.id, e.id, i + 1) }] : []),
                    ...etapas.filter((x) => x !== e).map((x) => ({ label: x.title, icon: 'fas:arrow-right', escolher: () => moverCartao(c.id, x.id) })),
                  ];
                  const botoes = acoesDoCartao(c);
                  return (
                    <li key={c.id} className={p.item_drop_action ? 'pegavel' : undefined} style={{ borderTop: corSegura(c.color) && `3px solid ${corSegura(c.color)}` }}
                      {...(p.item_drop_action && { ...pegar(CARTAO, c.id), ...receber([CARTAO], (_, id) => moverCartao(id, e.id, i)) })}>
                      {c.title && <strong>{c.title}</strong>}
                      <Filhos nos={c.children} />
                      {(botoes?.some(Boolean) || p.item_drop_action) && (
                        <footer>
                          {botoes}
                          {p.item_drop_action && <Flutuante className="botao-interno" direita rotulo={_t('Mover ^1', c.title ?? c.id)} dica={_t('Mover')} fecharAoEscolher botao={<TIcon icone="fas:arrows-up-down-left-right gray" />}><ItensDeMenu itens={destinos} /></Flutuante>}
                        </footer>
                      )}
                    </li>
                  );
                })}
              </ul>
              {!!e.shortcuts?.length && <footer>{e.shortcuts.map((a, i) => <button key={i} type="button" className="botao-texto" disabled={a.action?.disabled} onClick={() => void executar(a.action)}><TIcon icone={a.icon} />{a.label}</button>)}</footer>}
            </section>
          );
        })}
      </div>
    </div>
  );
}

/** Segunda barra de rolagem em cima do quadro, presa à de baixo. */
function BarraDeCima({ quadro }: { quadro: RefObject<HTMLDivElement | null> }) {
  const barra = useRef<HTMLDivElement>(null);
  const [largura, setLargura] = useState(0);
  useLayoutEffect(() => {
    const [q, b] = [quadro.current, barra.current];
    if (!q || !b) return;
    setLargura(q.scrollWidth);
    const baixo = () => { b.scrollLeft = q.scrollLeft; };
    const cima = () => { q.scrollLeft = b.scrollLeft; };
    q.addEventListener('scroll', baixo);
    b.addEventListener('scroll', cima);
    return () => { q.removeEventListener('scroll', baixo); b.removeEventListener('scroll', cima); };
  }, [quadro]);
  return <div ref={barra} className="barra-de-cima"><i style={{ width: largura }} /></div>;
}
